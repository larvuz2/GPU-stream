# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""`moody-sound map`: what it measures, what it takes as written, and what it says and draws."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("numpy", reason="the commands measure with NumPy")
pytest.importorskip("PIL", reason="the sheet is drawn with Pillow")

import numpy as np

import twin
from moody_sound import cli, media, score, sheet, story
from moody_sound import control as ct
from moody_sound import mapping as mp
from moody_sound.analyze import analyze
from moody_sound.commands import map as command


@pytest.fixture(scope="module")
def song(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Fifteen quiet seconds, then fifteen of drums at 128 beats a minute, as a file."""
    drums, rate = twin.render(twin.recipes()["drums-128"])
    time = np.arange(rate * 15) / rate
    quiet = np.repeat(0.01 * np.sin(2 * np.pi * 220 * time)[None], drums.shape[0], axis=0)
    path = tmp_path_factory.mktemp("song") / "song.wav"
    media.write_sound(path, np.concatenate([quiet, drums], axis=1), rate)
    return path


def asked(capsys: pytest.CaptureFixture[str], *words: object) -> str:
    """Runs the command and gives what it printed."""
    status = cli.main(["map", *map(str, words)])
    said = capsys.readouterr()
    assert status == 0, said.err
    return said.out


def test_a_song_is_measured_told_and_drawn(song: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    from PIL import Image

    said = asked(capsys, song, "--cues", "15 drop, 0:20 whale", "--out", tmp_path / "x.json", "--sheet", tmp_path / "x.png")
    made = ct.read(tmp_path / "x.json")
    assert made.tempo is not None and made.tempo.bpm == pytest.approx(128, abs=0.05)
    assert made.cues == [(15.0, "drop"), (20.0, "whale")]
    assert "0:15.0 to" in said
    assert "cues: 15.00 s drop, 20.00 s whale" in said
    picture = np.asarray(Image.open(tmp_path / "x.png").convert("RGB"))
    assert picture.shape[1] == sheet.WIDTH
    assert (picture == sheet.SERIES).all(axis=2).sum() > 20_000


def test_a_piece_is_cut_where_it_changes_for_good(song: Path) -> None:
    sound, rate = media.native_sound(song)
    made = command.analyze(sound, rate)
    parts = story.sections(made)
    assert any(abs(part.start - 15) <= 0.5 for part in parts)
    assert parts[0].start == 0 and parts[-1].end == pytest.approx(made.seconds)


@pytest.mark.parametrize("out", [(16.0, 18.0), (17.0, 19.0)])
def test_a_short_break_is_cut_where_it_starts_and_ends_on_a_bar_or_in_one(out: tuple[float, float]) -> None:
    rate, time = 48000, np.arange(48000 * 30) / 48000
    beat = np.sin(2 * np.pi * 60 * time) * np.exp(-(time % 0.5) * 12) * 0.7
    beat[(time < 8) | ((time >= out[0]) & (time < out[1]))] = 0
    made = analyze((beat + 0.05 * np.sin(2 * np.pi * 440 * time))[None], rate, title="break", bands=0, tempo=ct.Tempo(120, 0, 4, 1.0))
    starts = [part.start for part in story.sections(made)]
    assert starts == pytest.approx([0, 8, *out], abs=0.3)


def test_each_channel_says_its_quiet_and_its_loud_and_a_still_one_says_so(song: Path, capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    said = asked(capsys, song, "--out", tmp_path / "x.json")
    made = ct.read(tmp_path / "x.json")
    for name, low, high in re.findall(r"^  (\w+) +low ([\d.]+) high ([\d.]+)$", said, flags=re.MULTILINE):
        row = made.mix.channels[name]
        assert row.min() - 0.005 <= float(low) < float(high) <= row.max() + 0.005
        assert (row >= float(high) - 0.005).mean() > 0
    assert re.search(r"^  bass +low", said, flags=re.MULTILINE)
    assert story.reach(np.full(600, 0.5)) is None and story.reach(np.zeros(600)) is None


def test_a_hit_that_is_none_is_taken_out_and_one_that_was_missed_is_put_in(song: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    track = tmp_path / "x.control.json"
    asked(capsys, song, "--out", track)
    whole = ct.read(track)
    gone, _ = whole.mix.events["snare"][3]
    asked(capsys, track, "--drop", f"snare@{gone + 0.02:.3f}", "--add", "kick@2.5:0.8, hat@3.25")
    made = ct.read(track)
    assert [hit for hit in whole.mix.events["snare"] if hit not in made.mix.events["snare"]] == [whole.mix.events["snare"][3]]
    assert made.mix.events["kick"][0] == (2.5, 0.8) and made.mix.events["hat"][0] == (3.25, 1.0)
    assert np.array_equal(made.mix.channels["level"], whole.mix.channels["level"]) and made.tempo == whole.tempo
    for words, said in (
        (("--drop", "snare@1"), f"the nearest is at {made.mix.events['snare'][0][0]:.3f} s"),
        (("--add", "clap@1"), "onset, kick, snare, hat"),
        (("--add", "drums.kick@1"), "no stem drums"),
        (("--add", "kick@99"), "past the end"),
    ):
        assert cli.main(["map", str(track), *words]) == 1
        assert said in capsys.readouterr().err


def test_stems_are_measured_apart_and_a_returned_reverb_is_left_out(song: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    sound, rate = media.native_sound(song)
    for name in ("drums", "bass", "hall-return"):
        media.write_sound(tmp_path / "stems" / f"{name}.wav", sound * (0.1 if name == "bass" else 1), rate)
    asked(capsys, song, "--stems", tmp_path / "stems", "--out", tmp_path / "x.json")
    made = ct.read(tmp_path / "x.json")
    assert set(made.stems) == {"drums", "bass"}
    loud, soft = (mp.value({"from": f"{name}.level"}, made, 20.0)[0] for name in ("drums", "bass"))
    assert (loud - soft) * 60 == pytest.approx(20, abs=0.1)


@pytest.mark.parametrize(
    ("words", "said"),
    [
        (["--tempo", "fast"], "--tempo is beats a minute"),
        (["--cues", "late whale"], "is not a time and a name"),
        (["--stems", "nowhere"], "--stems takes a folder or name=file"),
        (["--rate", "0"], "--rate is 1 to 1000"),
    ],
)
def test_a_wrong_option_is_refused_with_the_way_to_write_it(song: Path, words: list[str], said: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["map", str(song), *words]) == 1
    assert said in capsys.readouterr().err


def test_a_drum_kit_with_a_hard_beater_and_full_hats_has_each_stroke_as_its_own() -> None:
    rate, rng = 48000, np.random.default_rng(4)
    time = np.arange(round(rate * 0.3)) / rate
    noise = rng.standard_normal(len(time))
    bright = np.diff(noise, prepend=0)
    strokes = {
        "kick": 0.8 * np.sin(2 * np.pi * 60 * time) * np.exp(-time * 14) + (0.12 * np.sin(2 * np.pi * 330 * time) + 0.1 * noise) * np.exp(-time * 90),
        "snare": 0.5 * np.sin(2 * np.pi * 330 * time) * np.exp(-time * 22) + 0.12 * noise * np.exp(-time * 16),
        "hat": 0.1 * bright * np.exp(-time * 40) + 0.015 * np.sin(2 * np.pi * 330 * time) * np.exp(-time * 40),
    }
    played = {"kick": np.arange(0.5, 10, 1.0), "snare": np.arange(1.0, 10, 1.0), "hat": np.arange(0.75, 10, 0.5)}
    sound = np.zeros(rate * 11)
    for kind, seconds in played.items():
        for at in (seconds * rate).round().astype(int).tolist():
            sound[at : at + len(time)] += strokes[kind]
    made = analyze(sound[None], rate, title="kit", bands=0).mix.events
    assert [at for at, _ in made["snare"]] == pytest.approx(played["snare"].tolist(), abs=0.02)
    assert [at for at, _ in made["kick"]] == pytest.approx(played["kick"].tolist(), abs=0.02)
    found = np.array([at for at, _ in made["hat"]])
    assert all(np.abs(found - at).min() < 0.02 for at in played["hat"])


def test_a_tempo_given_is_kept_with_its_first_bar_and_meter() -> None:
    assert command.tempo_of("96.5@1.24/3") == ct.Tempo(96.5, 1.24, 3, 1.0)


@pytest.fixture
def scored(tmp_path: Path):
    """Plays a score of two drums with the Cut Room's own command and gives the folder it wrote."""
    for needed in ("pedalboard", "requests"):
        pytest.importorskip(needed, reason=f"the Cut Room's score command needs {needed}")
    scripts = score.scripts()
    assert scripts is not None
    time = np.arange(media.RATE) / media.RATE
    bank = tmp_path / "bank"
    media.write_sound(bank / "kit/kick.flac", (0.6 * np.cos(2 * np.pi * 60 * time) + 0.3 * np.cos(2 * np.pi * 900 * time) * np.exp(-time * 200)) * np.exp(-time * 12))
    zones = [{"file": "kit/kick.flac", "pitch": 36, "onset": 0, "tracking": 0}]
    (bank / "kit.json").write_text(json.dumps({"zones": zones, "keys": {"36": [[1, 127, 0, 0.0]]}}))
    kit = {"file": "kit.json", "about": "a drum", "family": "drums", "source": "free", "low": 36, "high": 36, "held": False, "hits": {"kick": 36}, "dynamics": 40.0, "release": 0.1}
    source = {"title": "Free", "author": "Ada", "license": "CC0-1.0", "page": "https://example.com"}
    (bank / "index.json").write_text(json.dumps({"sources": {"free": source}, "instruments": {"drum kit": kit}}))

    def play(**fields: object) -> Path:
        notes = [[f"{bar}.{beat}", "kick", 1] for bar in range(1, 5) for beat in (1, 2, 3)]
        track = {"name": "Drums", "instrument": "drum kit", "feel": "tight", "notes": notes}
        piece = {"title": "Tide", "loudness": -20, "tail": 1, "bars": 4, "tracks": [track], "cues": [["3", "whale"]], **fields}
        (tmp_path / "piece.json").write_text(json.dumps(piece))
        command_line = [sys.executable, str(scripts / "score.py"), "piece.json", "out"]
        done = subprocess.run(command_line, cwd=tmp_path, env={**os.environ, "SCOREKIT_INSTRUMENTS": str(bank)}, capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
        return tmp_path / "out"

    return play


def test_a_played_score_gives_its_tempo_cues_and_stems_as_written(scored, capsys: pytest.CaptureFixture[str]) -> None:
    folder = scored(tempo=90, meter="3/4")
    said = asked(capsys, folder)
    made = ct.read(folder / "mix.control.json")
    assert made.tempo == ct.Tempo(90, 0, 3, 1.0)
    assert made.cues == [(4.0, "whale")]
    assert list(made.stems) == ["drums"]
    assert "given, exact" in said
    hits = [at for at, _ in made.stems["drums"].events["kick"]]
    assert np.abs(np.array(hits) - np.arange(12) * 60 / 90).max() < 0.005


def test_a_score_that_slows_has_its_beats_where_it_plays_them(scored, capsys: pytest.CaptureFixture[str]) -> None:
    folder = scored(tempo=[[1, 120], [3, 60, "ramp"]], meter="3/4")
    asked(capsys, folder)
    made = ct.read(folder / "mix.control.json")
    hits = np.array([at for at, _ in made.stems["drums"].events["kick"]])
    assert np.abs(hits - np.array(made.beats[: len(hits)])).max() < 0.005
    phase = mp.value({"from": "beat"}, made, hits + 0.01)
    assert phase.max() < 0.04


@pytest.mark.parametrize("name", ["pad", "bass"])
@pytest.mark.parametrize("after", [0.0, 1.0], ids=["at the end of the file", "before a silence"])
def test_a_sound_that_simply_stops_is_no_hit(name: str, after: float) -> None:
    at = np.arange(round(3.02 * media.RATE)) / media.RATE
    made = {"pad": 0.3 * np.sin(2 * np.pi * 110 * at) + 0.15 * np.sin(2 * np.pi * 331 * at), "bass": 0.5 * np.sin(2 * np.pi * 55 * at + 1)}[name]
    sound = np.concatenate([made * np.minimum(1, at / 0.5), np.zeros(round(after * media.RATE))])
    events = analyze(np.stack([sound, sound]), media.RATE, bands=0).mix.events
    assert not [(kind, hit) for kind, hits in events.items() for hit in hits if hit[0] > 1]
