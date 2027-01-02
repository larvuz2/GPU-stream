# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What the plug-ins render without a screen, on a machine that has them (`install.sh`): levels, repeats, moves, and refusals.

No machine of CI has the plug-ins, so these run at the end of the workspace's image build (`install.sh test`), which
they fail.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

pytest.importorskip("numpy", reason="the commands measure with NumPy")
pytest.importorskip("pedalboard", reason="the plug-ins are hosted by Pedalboard")

import cardinal_art
import numpy as np

from moody_sound import cli, media
from moody_sound.cli import Wrong
from moody_sound.libraries import index, measure, moves, places, render, sources, survey

pytestmark = pytest.mark.skipif(not places.index().is_file(), reason="the sound libraries are not on this machine")
RATE = 48000


def low(sound: np.ndarray) -> float:
    """How much of a sound's power is under 400 Hz, from 0 to 1."""
    power = np.abs(np.fft.rfft(sound.mean(axis=0))) ** 2
    hertz = np.fft.rfftfreq(sound.shape[1], 1 / RATE)
    return float(power[hertz < 400].sum() / power.sum())


@pytest.mark.parametrize("name", ["Distant", "low strings", "hang", "cellos", "Etherpad", "chance bells", "War Horn"])
def test_an_instrument_of_each_library_is_heard(name: str) -> None:
    entry = index.instrument(name) if name != "War Horn" else index.search("brass", library="obxf")[0]
    assert measure.level(render.play(entry, survey.note(entry.key), 4).sound) > -60


@pytest.mark.parametrize("name", ["Distant", "low strings"])
def test_the_same_notes_give_the_same_sound_and_another_seed_another(name: str) -> None:
    takes = [render.play(name, survey.note(50), 3, seed=seed).sound for seed in (0, 0, 5)]
    assert np.array_equal(takes[0], takes[1])
    if name == "Distant":
        assert not np.array_equal(takes[0], takes[2])


def test_a_filter_that_moves_is_heard_to_open() -> None:
    shut, opening = ([moves.move("A Filter 1 Cutoff", path)] for path in ("0:150", "0:150 1:150 4:8000"))
    still, moved = (render.play("Distant", survey.note(48, 6), 6, lanes=lanes).sound for lanes in (shut, opening))
    assert np.allclose(still[:, : RATE // 2], moved[:, : RATE // 2], atol=1e-3)
    assert low(moved[:, 4 * RATE :]) < low(still[:, 4 * RATE :]) - 0.02


def test_a_parameter_that_is_not_there_is_refused_with_those_like_it() -> None:
    with pytest.raises(Wrong, match="Cutoff"):
        render.play("Surge XT", survey.note(60), 1, {"Cutof": 300})


def test_an_effect_keeps_a_sound_in_step_and_a_tail_rings_on() -> None:
    click = np.zeros((2, RATE), np.float32)
    click[:, 4800] = 0.9
    through = render.effect("Limiter Stereo", click).sound
    assert through.shape == click.shape and abs(int(np.argmax(np.abs(through[0]))) - 4800) <= 2
    wet = render.effect("hall", click, {"Late Level": 60, "Decay": 4}, tail=3).sound
    assert wet.shape[1] == 4 * RATE and measure.level(wet[:, 2 * RATE :]) > -90


def test_play_writes_the_sound_its_preset_and_the_requests_for_soundcraft(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out, kept, asked = tmp_path / "a.wav", tmp_path / "a.vstpreset", tmp_path / "a.jsonl"
    assert cli.main(["play", "Distant", "D3,A3 4 mp", "--out", str(out), "--preset", str(kept), "--soundcraft", str(asked)]) == 0, capsys.readouterr().err
    again = render.play(str(kept), survey.note(50), 3)
    assert measure.level(again.sound) > -60 and measure.level(media.read_sound(out)) > -60
    commands = [json.loads(line)["params"]["command"] for line in asked.read_text().splitlines()]
    assert commands == ["track.new", "track.load_preset", "midi.new_clip", "midi.note_add", "midi.note_add"]


def test_no_picture_of_cardinal_is_here_that_may_not_be_handed_on() -> None:
    said = cardinal_art.rows((places.root() / "licenses" / "cardinal" / "LICENSES.md").read_text(encoding="utf-8"))
    assert sum(1 for _, name, _ in said if cardinal_art.CLOSED.match(name)) >= 20, "the list is read"
    resources = places.plugins() / "CardinalSynth.vst3/Contents/Resources"
    files = [path for path in resources.rglob("*") if path.is_file()]
    closed = [path for path in files if cardinal_art.CLOSED.match(cardinal_art.license_of(path.relative_to(resources).as_posix(), said))]
    assert closed and all(path.read_bytes() == cardinal_art.BLANK for path in closed), "only drawings of nothing are left of them"
    assert cardinal_art.unwanted(resources, said) == []
    assert not list(places.plugins().rglob("CardinalFX*"))


@pytest.mark.parametrize("name", sorted(index.RACK))
def test_each_of_our_patches_for_cardinal_is_heard(name: str) -> None:
    assert measure.level(render.play(name, survey.note(48, 8), 10).sound) > -45


def test_the_credit_of_the_piano_and_the_drums_is_printed_and_kept_beside_what_they_play(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    for name, notes, asks in (("grand piano", "C4 1", "Salamander Grand Piano V3 by Alexander Holm"), ("drum kit", "C2 1", "MuldjordKit by Lars Muldjord"), ("cellos", "C3 1", "")):
        entry = next(made for made in index.everything() if made.library == "recorded" and Path(made.file).stem == name.replace(" ", "-"))
        out = tmp_path / f"{Path(entry.file).stem}.wav"
        assert cli.main(["play", entry.name, notes, "--out", str(out)]) == 0
        said = capsys.readouterr().out
        assert asks in said if asks else "credit:" not in said
        assert bool(asks) == (f"`{out.name}`" in (tmp_path / "credits.md").read_text())
    assert [row["file"] for row in json.loads((tmp_path / "credits.json").read_text())] == ["grand-piano.wav", "drum-kit.wav"]


def test_where_the_source_of_every_plug_in_is_stands_beside_them() -> None:
    written = (places.root() / "SOURCES.md").read_text(encoding="utf-8")
    for made in sources.SOURCES:
        here = any((places.plugins() / file).exists() or (sources.CLAP / file).exists() for file in made.files)
        assert (f"## {made.title}\n" in written) == here
        assert not here or (places.root() / "licenses" / made.licenses).is_dir()
    assert sources.text() == written


def test_the_index_has_every_library_and_few_patches_that_stay_silent() -> None:
    there = {made.library for made in index.everything()}
    assert {"surge", "cardinal", "moody", "recorded", "freepats", "obxf", "dexed", "dragonfly", "tape", "lsp"} <= there
    assert len(json.loads(places.index().read_text())["silent"]) < 40


def test_the_patches_of_a_synths_own_bank_each_sound_as_themselves() -> None:
    names = [made for made in index.everything() if made.library == "dexed"][:4]
    assert len({round(measure.level(render.play(made, survey.note(50), 3).sound), 1) for made in names}) > 2


def test_an_effects_preset_holds_what_was_set() -> None:
    sound = np.random.default_rng(1).normal(0, 0.05, (2, 48000)).astype(np.float32)
    made = [render.effect("limiter", sound, {"Output gain": f"{gain} dB"}, keep=True).state for gain in (0, -6)]
    assert made[0] != made[1]


def test_a_parameters_number_in_soundcraft_is_shown_with_its_range_there(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["plugin", "hall", "--params", "Late Level", "--ids"]) == 0
    assert "in SoundCraft 4: 0 to 100" in capsys.readouterr().out


def test_a_controller_set_at_the_start_is_there_for_the_first_note_every_time() -> None:
    made = {round(measure.peak(render.play("gong swells", survey.note(36), 2, {"cc1": value}).sound), 1) for value in (0, 127) for _ in range(4)}
    assert len(made) == 2


def test_a_reverb_that_rings_past_a_reset_is_moved_while_it_plays() -> None:
    sound = np.random.default_rng(0).normal(0, 0.05, (2, 96000)).astype(np.float32)
    made = render.effect("Dragonfly Hall Reverb", sound, {"Dry Level": 0}, [moves.move("Late Level", "0:0 2:80", None, 2.0)]).sound
    assert measure.peak(made[:, 72000:]) > measure.peak(made[:, :12000]) + 12
