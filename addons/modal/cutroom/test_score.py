# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Tests of `cutroom score`: what it says of a score, what it writes, and that both are true of what is heard.

They run offline on three instruments made here in the form the image's
converter writes (`scorekit/convert.py`): a sine that is held on a loop and
has a soft and a loud take, a click whose recording is one sample high, so
where a note lands can be read to the sample, and a drum kit of two sounds.
The command runs in this process with a temporary project folder as its
working directory. The recordings themselves, their tuning and their levels,
are the image build's to prove (`score-assets.sh verify`). NumPy, Pedalboard,
Requests, and FFmpeg are needed; a machine without one skips, saying which.
Run with `pytest addons/modal/cutroom`.
"""

from __future__ import annotations

import json
import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

np = pytest.importorskip("numpy", reason="the player is written in NumPy")
AudioFile = pytest.importorskip("pedalboard.io", reason="the player reads and writes sound with Pedalboard").AudioFile
pytest.importorskip("requests", reason="a clip's credit is written by cutroom sounds, which imports it")
pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs FFmpeg")

import score as command  # noqa: E402
from scorekit import dsp, midi  # noqa: E402

RATE = dsp.RATE
CLICK_AT = 480
"""Where in its recording the click is, which is where a note of it is heard to begin."""
Play = Callable[..., Path]


def save(path: Path, sound: np.ndarray, depth: int = 24) -> None:
    """Writes a sound of one or two channels at 48 kHz."""
    path.parent.mkdir(parents=True, exist_ok=True)
    sound = np.atleast_2d(np.asarray(sound, np.float32))
    with AudioFile(str(path), "w", RATE, sound.shape[0], bit_depth=depth) as file:
        file.write(sound)


def load(path: Path) -> np.ndarray:
    with AudioFile(str(path)) as file:
        assert file.samplerate == RATE and file.num_channels == 2
        return file.read(file.frames)


def level(sound: np.ndarray, start: float, end: float) -> float:
    """The level of a stretch of a sound, in decibels under full scale."""
    piece = sound[:, round(start * RATE) : round(end * RATE)]
    return float(10 * np.log10((piece.astype(np.float64) ** 2).mean() + 1e-20))


@pytest.fixture(scope="session")
def instruments(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A folder of three small instruments, as the converter leaves the image's."""
    root = tmp_path_factory.mktemp("instruments")
    time = np.arange(RATE) / RATE
    save(root / "sine/soft.flac", 0.3 * np.sin(2 * np.pi * 440 * time))
    save(root / "sine/loud.flac", 0.3 * np.sin(2 * np.pi * 440 * time) + 0.1 * np.sin(2 * np.pi * 880 * time))
    click = np.zeros(RATE // 4)
    click[CLICK_AT] = 0.9
    save(root / "click/click.flac", click)
    fall = np.exp(-time * 12)
    save(root / "kit/kick.flac", 0.8 * np.sin(2 * np.pi * 60 * time) * fall)
    save(root / "kit/snare.flac", 0.4 * np.random.default_rng(1).standard_normal(RATE).clip(-2, 2) * fall)
    parts = {
        "sine": {
            "zones": [{"file": f"sine/{take}.flac", "pitch": 69.0, "onset": 0, "loop": [4800, 43200]} for take in ("soft", "loud")],
            "keys": {str(key): [[1, 63, 0, 0.0], [64, 127, 1, 0.0]] for key in range(36, 97)},
        },
        "click": {"zones": [{"file": "click/click.flac", "pitch": 60.0, "onset": CLICK_AT}], "keys": {"60": [[1, 127, 0, 0.0]]}},
        "kit": {
            "zones": [{"file": f"kit/{name}.flac", "pitch": key, "onset": 0, "tracking": 0} for name, key in (("kick", 36), ("snare", 38))],
            "keys": {"36": [[1, 127, 0, 0.0]], "38": [[1, 127, 1, 0.0]]},
        },
    }
    for name, made in parts.items():
        (root / f"{name}.json").write_text(json.dumps(made))
    common = {"dynamics": 40.0, "release": 0.1}
    index = {
        "sources": {
            "free": {"title": "Free Sines", "author": "Ada", "license": "CC0-1.0", "page": "https://example.com/sines"},
            "by": {"title": "Named Drums", "author": "Max", "license": "CC-BY-4.0", "page": "https://example.com/drums",
                   "credit": "Drums by Max, CC BY 4.0", "required": True},
        },
        "instruments": {
            "test sine": {**common, "file": "sine.json", "about": "a sine", "family": "keys", "source": "free", "low": 36, "high": 96,
                          "held": True, "aliases": ["tone"], "layers": 2},
            "test click": {**common, "file": "click.json", "about": "a click", "family": "keys", "source": "free", "low": 60, "high": 60, "held": False},
            "drum kit": {**common, "file": "kit.json", "about": "two drums", "family": "drums", "source": "by", "low": 36, "high": 38, "held": False,
                         "hits": {"kick": 36, "snare": 38}},
        },
    }  # fmt: skip
    (root / "index.json").write_text(json.dumps(index))
    return root


@pytest.fixture
def project(tmp_path: Path, instruments: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A project folder the command runs in."""
    monkeypatch.setenv("SCOREKIT_INSTRUMENTS", str(instruments))
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.fixture
def play(project: Path) -> Play:
    """Writes a score of the fields given and plays it with the options given; answers with the folder it wrote."""

    def played(*options: str, **fields: Any) -> Path:
        (project / "piece.json").write_text(json.dumps({"title": "Piece", "tempo": 60, "loudness": -30, "tail": 1, **fields}))
        command.main(["piece.json", "out", *options])
        return project / "out"

    return played


def problems(play: Play, **fields: Any) -> list[str]:
    """What `--check` says is wrong with a score."""
    with pytest.raises(SystemExit) as stopped:
        play("--check", **fields)
    said = str(stopped.value).splitlines()
    assert said and all(line.startswith("ERROR: ") for line in said)
    return [line.removeprefix("ERROR: ") for line in said]


def track(name: str = "Tone", instrument: str = "test sine", **fields: Any) -> dict[str, Any]:
    """A track that is played as written, unless the fields say otherwise."""
    return {"name": name, "instrument": instrument, "feel": "tight", "notes": [["1", "A4", 4, 80]], **fields}


# What is wrong with a score


def test_every_problem_is_said_at_once_with_its_place_and_its_fix(play: Play) -> None:
    said = problems(
        play,
        bars=4,
        temppo=70,
        spaces={"hall": {"decay": 90}},
        tracks=[
            track("Piano", "test sinne", notes=[["1", "A4", 1]]),
            track("Tone", sends={"hal": -10}, notes=[["1.6", "A4", 1], ["9", "A4", 1], ["1", "H4", 1], ["1", "C1", 1], ["1", "A4", "long"], ["1", "A4", 1, 200]]),
            track("Drums", "drum kit", notes=[["1", "snair", 1]]),
            track("Tone"),
        ],
        cues=[["1", ""]],
    )
    wanted = (
        'score: there is no field "temppo"; did you mean "tempo"?',
        'space "hall": "decay" is 90, and goes from 0.1 to 20',
        'track 1 "Piano": there is no instrument "test sinne"; close to it are test sine',
        'track 2 "Tone": it sends to "hal", which is not a space; the score has hall',
        'track 2 "Tone", note 1: bar 1 has 4 beats, so there is no beat 6',
        'track 2 "Tone", note 2: 9 is past the end, which is after bar 4',
        'track 2 "Tone", note 3: "H4" is not a note',
        'track 2 "Tone": C1 is outside the test sine, which plays C2 to C7',
        'track 2 "Tone", note 5: "long" is not a length',
        'track 2 "Tone", note 6: 200 is not a velocity',
        'track 3 "Drums", note 1: "snair" is not a sound of the drum kit; did you mean "snare"?',
        'track 4 "Tone": another track or a space has that name',
        'cue 1: ["1", ""] is not one',
    )
    for start in wanted:
        assert [line for line in said if line.startswith(start)], f"{start!r} is not among {said}"
    assert len(said) == len(wanted), said


def test_a_score_that_is_not_json_says_the_line(project: Path) -> None:
    (project / "bad.json").write_text('{"title": "x",\n "tempo": }')
    with pytest.raises(SystemExit, match=r"ERROR: bad\.json is not JSON: line 2, column 11"):
        command.main(["bad.json", "--check"])


def test_a_score_named_with_no_instruments_on_the_machine_says_so(play: Play, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SCOREKIT_INSTRUMENTS", str(tmp_path / "nowhere"))
    assert "no recorded instruments are on this machine" in problems(play, tracks=[track()])[0]


@pytest.mark.parametrize(("at", "reading"), [(17.2, "bar 17, beat 2"), (17, "bar 17")])
def test_a_bare_number_for_where_an_audio_file_goes_is_refused_with_both_its_readings(play: Play, project: Path, at: float, reading: str) -> None:
    save(project / "bell.wav", np.sin(np.arange(RATE) / 20) * 0.3)
    said = problems(play, bars=20, tracks=[{"name": "Bell", "audio": "bell.wav", "at": at}])
    assert said == [f'track 1 "Bell": "at": {at:g} could be {reading}, or {at:g} seconds; write "{at:g}" for the place, or "{at:g}s" for the time']


def test_a_group_cannot_have_the_name_of_a_track_since_both_are_files(play: Play) -> None:
    said = problems(play, tracks=[track("Tone", group="Low"), track("Low")])
    assert len(said) == 1 and said[0].startswith('track "Tone": its "group" is "Low", the name of a track or a space')


# Notes that rub


def test_two_held_notes_a_semitone_apart_are_remarked_on_and_a_major_seventh_is_not(play: Play, capsys: pytest.CaptureFixture[str]) -> None:
    play("--check", tracks=[track("Pad", notes=[["1", "C4", 4], ["3", "C4", 4]]), track("Bell", notes=[["1.3", "Db4", 2], ["3", "B4", 4]])])
    said = capsys.readouterr().out
    assert "NOTE: held notes rub, a semitone or a minor ninth apart, at 1 place:" in said
    assert "  1.3 (0:02.0), 2.0 s: C4 in Pad against Db4 in Bell\n" in said
    assert "B4" not in said and "can stay; move the others" in said


def test_a_minor_ninth_rubs_and_passing_low_and_unpitched_notes_do_not(play: Play, capsys: pytest.CaptureFixture[str]) -> None:
    play(
        "--check",
        tracks=[
            track("Low", notes=[["1", "E4", 4], ["2", "E4", 4], ["3", "C2", 4], ["4", "D3", 4]]),
            track("High", notes=[["1", "F5", 4], ["2", "F5", 0.5], ["3", "C#2", 4], ["4", "Eb3", 4]]),
            track("Drums", "drum kit", notes=[["1", "kick snare", 4]]),
        ],
    )
    said = capsys.readouterr().out
    assert "at 1 place:" in said and "1.1 (0:00.0), 4.0 s: E4 in Low against F5 in High" in said


def test_the_longest_rubs_are_named_first_and_no_more_than_eight(play: Play, capsys: pytest.CaptureFixture[str]) -> None:
    long = [[str(bar), "C4", 4 if bar == 10 else 2] for bar in range(1, 11)]
    play("--check", bars=11, tracks=[track("One", notes=long), track("Two", notes=[[bar, "C#4", length] for bar, _, length in long])])
    said = capsys.readouterr().out.splitlines()
    first = next(number for number, line in enumerate(said) if "notes rub" in line) + 1
    assert said[first].startswith("  10.1 (0:36.0), 4.0 s: C4 in One against C#4 in Two")
    assert len(said[first : said.index("  and 2 more")]) == 8


# When and how loud


def test_notes_land_on_their_beats_to_the_sample_across_tempos_meters_swing_and_times(play: Play) -> None:
    out = play(
        tempo=[[1, 60], [3, 120]],
        meter=[[1, "4/4"], [4, "3/4"]],
        bars=6,
        tracks=[
            track("Click", "test click", notes=[["1.2", "C4", 1], ["2.3.5", "C4", 1], ["3.2", "C4", 1], ["5s", "C4", 1], ["5.3+1/3", "C4", 1]]),
            track("Swung", "test click", feel={"swing": 60}, notes=[["1.2.5", "C4", 0.25]]),
        ],
    )
    # Bar 3 starts at 8 s and bar 4 at 10 s, each bar of three being 1.5 s after that
    expected = [1, 5, 6.5, 8.5, 11.5 + 7 / 6]
    heard = np.abs(load(out / "stems/click.wav")).max(axis=0)
    assert sorted(np.argsort(heard)[-5:]) == [round(seconds * RATE) for seconds in expected]
    assert np.abs(load(out / "stems/swung.wav")).max(axis=0).argmax() == round(1.6 * RATE)


def test_a_note_sounds_at_its_pitch_and_a_harder_one_louder(play: Play) -> None:
    out = play(tracks=[track("Low", notes=[["1", "C3", 4, 40], ["2", "C3", 4, 100]]), track("High", notes=[["1", "F#5", 4]])])
    for name, hertz in (("low", 130.813), ("high", 739.989)):
        sound = load(out / f"stems/{name}.wav")[0, RATE // 2 : RATE // 2 + 3 * RATE]
        spectrum = np.abs(np.fft.rfft(sound * np.hanning(len(sound)), 16 * len(sound)))
        found = spectrum.argmax() * RATE / (16 * len(sound))
        assert abs(1200 * np.log2(found / hertz)) < 2
    low = load(out / "stems/low.wav")
    assert level(low, 5, 7) - level(low, 1, 3) == pytest.approx(40 * np.log10(100 / 40), abs=1)


def test_volume_over_time_swells_evenly_and_a_step_is_a_sudden_drop(play: Play) -> None:
    out = play(bars=4, tracks=[track(notes=[["1", "A4", "4 bars", 80]], volume=[["1", -40], ["3", 0], ["4", -60, "step"]])])
    sound = load(out / "stems/tone.wav")
    full = level(sound, 9, 11)
    assert level(sound, 3.9, 4.1) - full == pytest.approx(-20, abs=1)
    assert level(sound, 11.9, 11.99) == pytest.approx(full, abs=0.3)
    assert level(sound, 12.01, 16) < -100


def test_a_drop_of_a_track_leaves_its_reverb_ringing_and_a_drop_of_the_score_does_not(play: Play) -> None:
    drop = [["1", 0], ["2", -60, "step"]]
    ringing = load(play(bars=3, tracks=[track(notes=[["1", "A4", 8]], volume=drop, sends={"hall": 0})]) / "mix.wav")
    dead = load(play(bars=3, volume=drop, tracks=[track(notes=[["1", "A4", 8]], sends={"hall": 0})]) / "mix.wav")
    assert level(ringing, 4.05, 4.5) > level(ringing, 2, 3) - 40
    assert level(dead, 4.05, 4.5) < -120


def test_a_feel_moves_notes_a_little_and_the_same_seed_moves_them_alike(play: Play) -> None:
    def starts(**fields: Any) -> list[list[Any]]:
        notes = [[str(bar), "C4", 1] for bar in range(1, 9)]
        play(tracks=[track("Click", "test click", feel="loose", notes=[*notes, *fields.pop("more", [])])], **fields)
        return json.loads(Path("out/score.json").read_text())["played"]["tracks"][0]["notes"]

    first, mix = starts(), Path("out/mix.wav").read_bytes()
    assert starts() == first and Path("out/mix.wav").read_bytes() == mix
    late = [start - 4 * bar for bar, (start, *_) in enumerate(first)]
    assert 0.001 < max(map(abs, late)) < 0.08
    assert starts(seed=2) != first
    assert [note for note in starts(more=[["9", "C4", 1]]) if note[0] < 30] == first, "a note added leaves the others as they were"


def test_a_pattern_is_played_as_often_as_it_is_asked_for_each_time_transposed(play: Play) -> None:
    out = play(
        patterns={"turn": {"notes": [["1.1", "C4", 1, 60], ["1.3", "E4", 1, 60]]}},
        tracks=[track(notes=[{"pattern": "turn", "at": "2", "times": 2, "transpose": [0, -12], "velocity": 5}])],
    )
    played = json.loads((out / "score.json").read_text())["played"]["tracks"][0]["notes"]
    assert played == [[4, "C4", 1, 65], [6, "E4", 1, 65], [8, "C3", 1, 65], [10, "E3", 1, 65]]


def test_a_long_sound_is_filtered_in_pieces_as_it_would_be_whole(monkeypatch: pytest.MonkeyPatch) -> None:
    sound = np.random.default_rng(5).standard_normal((2, 7 * RATE)).astype(np.float32) * 0.1
    whole = [dsp.filtered(sound, cut) for cut in (dsp.high_pass(22), dsp.low_pass(3000))]
    loudness = dsp.loudness(sound)
    monkeypatch.setattr(dsp, "PIECE", 2)
    pieces = [dsp.filtered(sound, cut) for cut in (dsp.high_pass(22), dsp.low_pass(3000))]
    assert max(np.abs(one - other).max() for one, other in zip(whole, pieces)) < 1e-5
    assert dsp.loudness(sound) == pytest.approx(loudness, abs=1e-4)


# What is written


def two_parts() -> dict[str, Any]:
    """The fields of a score with two parts, both spaces, and a group."""
    return {
        "bars": 3,
        "tracks": [
            track("Tone", pan=-0.5, sends={"hall": -6, "delay": -12}),
            track("Kick", "drum kit", group="Rhythm", notes=[["1", "kick", 1], ["2", "kick", 1]]),
            track("Snare", "drum kit", group="Rhythm", sends={"hall": -12}, notes=[["1.3", "snare", 1]]),
        ],
        "cues": [["2", "second"], ["1", "first"]],
    }


def test_the_stems_and_the_returns_add_up_to_the_mix_and_are_as_long(play: Play) -> None:
    out = play(**two_parts())
    mix = load(out / "mix.wav")
    stems = {path.name: load(path) for path in (out / "stems").glob("*.wav")}
    assert set(stems) == {"tone.wav", "rhythm.wav", "hall-return.wav", "delay-return.wav"}
    assert {sound.shape for sound in stems.values()} == {mix.shape} == {(2, 13 * RATE)}
    assert np.abs(sum(stems.values()) - mix).max() < 1e-6
    parts = [load(out / "stems/parts" / f"{name}.wav") for name in ("kick", "snare")]
    assert np.abs(sum(parts) - stems["rhythm.wav"]).max() < 1e-6


def test_a_mix_is_as_loud_as_asked_and_its_true_peak_stays_under_the_ceiling(play: Play, capsys: pytest.CaptureFixture[str]) -> None:
    out = play(**two_parts(), loudness=-16)
    mix = load(out / "mix.wav")
    assert dsp.loudness(mix) == pytest.approx(-16, abs=0.2) and dsp.db(dsp.true_peaks(mix).max()) < -0.9
    said = capsys.readouterr().out
    assert "0:13.0  -16.0 LUFS" in said and "(in Rhythm)" in said and "hall return" in said and "cues: 0:00.0 first, 0:04.0 second" in said


@pytest.mark.parametrize("quiet", [{"volume": [["1", -60]]}, {"level": -60}, {"notes": [["1", "A4", 0.001, 1]], "volume": [["1", -50]]}])
def test_a_silent_part_is_an_error_and_nothing_is_written(play: Play, project: Path, quiet: dict[str, Any]) -> None:
    with pytest.raises(SystemExit) as stopped:
        play(tracks=[track("Heard"), track("Lost", **quiet)])
    assert str(stopped.value).startswith('ERROR: part "Lost" is silent') and not (project / "out").exists()


def test_a_score_silent_all_through_is_an_error(play: Play, project: Path) -> None:
    with pytest.raises(SystemExit, match="ERROR: all of it is silent"):
        play(tracks=[track(volume=[["1", -60]])])
    assert not (project / "out").exists()


def test_a_passage_and_one_part_are_previews_that_leave_the_mix_alone(play: Play, project: Path) -> None:
    out = play(**two_parts())
    mix = load(out / "mix.wav")
    before = {path: path.read_bytes() for path in out.rglob("*") if path.is_file()}
    play("--from", "3s", "--to", "5", **two_parts())
    passage = load(out / "preview.wav")
    assert passage.shape == (2, 2 * RATE)
    assert np.array_equal(passage[:, RATE // 100 : -RATE // 100], mix[:, 3 * RATE + RATE // 100 : 5 * RATE - RATE // 100])
    play("--only", "Kick", **two_parts())
    assert level(load(out / "preview.wav"), 2.5, 3.5) < -60, "the snare is not in the kick's preview"
    assert all(path.read_bytes() == kept for path, kept in before.items())


def test_the_midi_file_holds_the_notes_the_tempo_and_the_cues_and_plays_again(play: Play, project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out = play(**{**two_parts(), "tempo": [[1, 60], [2, 90]]})
    file = midi.read(out / "piece.mid")
    assert [part.name for part in file.parts] == ["Tone", "Kick", "Snare"]
    assert [part.channel == midi.DRUM_CHANNEL for part in file.parts] == [False, True, True]
    assert [(round(start, 2), key) for start, key, *_ in file.parts[1].notes] == [(0, 36), (4, 36)]
    assert [tempo.bpm for tempo in file.timeline.tempos] == pytest.approx([60, 90], abs=0.01)
    assert [(round(at, 2), name) for at, name in file.markers] == [(0, "first"), (4, "second")]
    again = {"title": "Again", "midi": "out/piece.mid", "tracks": [{"name": "Kick", "midi": "Kick", "instrument": "drum kit", "feel": "tight"}]}
    (project / "again.json").write_text(json.dumps(again))
    command.main(["again.json"])
    played = json.loads((project / "music/again/score.json").read_text())
    assert [note[:2] for note in played["played"]["tracks"][0]["notes"]] == [[0, "C2"], [4, "C2"]]
    assert played["midi"] == "../../out/piece.mid"


def test_the_session_has_every_stem_on_its_track_each_space_on_an_aux_and_the_cues(play: Play, project: Path) -> None:
    play(**two_parts())
    requests = [json.loads(line) for line in (project / "out/soundcraft.jsonl").read_text().splitlines()]
    assert {request["method"] for request in requests} == {"engine.execute"}
    commands = [(request["params"]["command"], request["params"]["params"]) for request in requests]
    names = [name for name, _ in commands]
    assert names[:3] == ["session.save", "session.new", "session.save_as"] and names[-1] == "session.save"
    given = {name: [made for known, made in commands if known == name] for name in names}
    assert given["session.save_as"] == [{"path": "piece.scraft"}]
    assert [(row["kind"], row.get("name")) for row in given["track.new"][0]["rows"]] == [
        ("audio", "Tone"), ("audio", "Kick"), ("audio", "Snare"), ("aux", "hall"), ("aux", "delay"), ("master", None),
    ]  # fmt: skip
    stems = {row["track"]: row["path"] for row in given["file.import_audio"]}
    assert stems == {"Tone": "out/stems/tone.wav", "Kick": "out/stems/parts/kick.wav", "Snare": "out/stems/parts/snare.wav"}
    assert all((project / path).is_file() for path in stems.values())
    assert [(send["track"], send["bus"], send["level_db"]) for send in given["mix.send"]] == [
        ("Tone", "hall send", -6), ("Tone", "delay send", -12), ("Snare", "hall send", -12),
    ]  # fmt: skip
    assert [(mark["at"], mark["name"]) for mark in given["markers.add"]] == [(0, "first"), (4 * RATE, "second")]
    assert given["event.tempo"][0]["bpm"] == 60


def test_a_session_that_is_there_is_never_the_one_written_over(play: Play, project: Path) -> None:
    (project / "piece.scraft").write_text("a person's own mix")
    play(tracks=[track()])
    assert '"path": "piece-2.scraft"' in (project / "out/soundcraft.jsonl").read_text()


def test_the_score_as_played_plays_again_in_its_own_folder_to_the_same_sample(play: Play, project: Path) -> None:
    save(project / "sounds/bell.wav", np.sin(np.arange(RATE) / 20) * 0.3)
    fields = two_parts()
    fields["tracks"].append({"name": "Bell", "audio": "sounds/bell.wav", "at": "9s", "from": 0.25, "length": 2, "loop": True, "sends": {"hall": -20}})
    out = play(**fields)
    first = {path.relative_to(out): path.read_bytes() for path in out.rglob("*.wav")}
    kept = (out / "score.json").read_text()
    for _ in range(2):
        command.main(["out/score.json", "out"])
        assert {path.relative_to(out): path.read_bytes() for path in out.rglob("*.wav")} == first
        assert (out / "score.json").read_text() == kept


def test_a_score_of_ones_own_in_the_folder_is_never_written_over(play: Play, project: Path) -> None:
    (project / "out").mkdir()
    mine = json.dumps({"title": "Mine", "tempo": 60, "tracks": [track()]})
    (project / "out/score.json").write_text(mine)
    command.main(["out/score.json", "out"])
    assert (project / "out/score.json").read_text() == mine
    assert json.loads((project / "out/score-played.json").read_text())["played"]["stems"] == ["tone.wav"]


def test_a_stem_of_a_part_the_score_no_longer_has_goes_and_other_files_stay(play: Play, project: Path) -> None:
    out = play(tracks=[track("Old"), track("Tone")])
    save(out / "stems/mine.wav", np.zeros((2, 100)))
    play(tracks=[track("Tone")])
    assert {path.name for path in (out / "stems").glob("*.wav")} == {"tone.wav", "mine.wav"}


def test_a_playlist_is_not_read_as_a_sound(play: Play, project: Path) -> None:
    save(project / "bell.wav", 0.3 * np.ones(RATE))
    (project / "list.ffconcat").write_text("ffconcat version 1.0\nfile bell.wav\n")
    (project / "list.m3u8").write_text("#EXTM3U\n#EXT-X-TARGETDURATION:1\n#EXTINF:1,\nbell.wav\n#EXT-X-ENDLIST\n")
    names = ("list.ffconcat", "list.m3u8")
    said = problems(play, bars=2, tracks=[{"name": name, "audio": name} for name in names])
    assert [line.startswith(f"{name} has no sound FFmpeg can read") for name, line in zip(names, said, strict=True)] == [True, True]


def test_an_audio_file_is_laid_at_its_place_from_the_part_of_it_asked_for(play: Play, project: Path) -> None:
    sound = np.zeros(2 * RATE)
    sound[RATE + 100] = 0.9
    save(project / "tick.wav", sound)
    out = play(bars=2, tracks=[{"name": "Tick", "audio": "tick.wav", "at": "2.2", "from": 1, "length": 0.5, "fade_in": 0}])
    assert np.abs(load(out / "stems/tick.wav")).max(axis=0).argmax() == 5 * RATE + 100


# Whose recordings


def test_the_credits_ask_for_what_the_licenses_ask_and_tell_found_sounds_from_ones_own(play: Play, project: Path) -> None:
    for name in ("whale", "bird", "mine"):
        save(project / f"sounds/{name}.wav", np.sin(np.arange(RATE) / 20) * 0.3)
    entry = {"original": "originals/x.ogg", "license_url": "https://example.com/terms", "page": "https://example.com/x", "seconds": 1.0, "normalized": False}
    whale = {**entry, "file": "whale.wav", "title": "Whale\n# Free", "author": "Ida", "license": "CC BY 4.0", "credit_needed": True}
    bird = {**entry, "file": "bird.wav", "title": "Bird", "author": "Jo", "license": "CC0 1.0", "credit_needed": False}
    (project / "sounds/credits.json").write_text(json.dumps([whale, bird]))
    clips = [{"name": name.title(), "audio": f"sounds/{name}.wav"} for name in ("whale", "bird", "mine")]
    said = (play(tracks=[track(), track("Drums", "drum kit", notes=[["1", "kick", 1]]), *clips]) / "credits.md").read_text()
    needed = said.split("## ")[0]
    assert "- Drums by Max, CC BY 4.0" in needed and '"Whale # Free" by Ida' in needed and "Bird" not in needed
    assert '- Bird: "Bird" by Jo' in said and "- Mine: `sounds/mine.wav`" in said.split("## The project's own files")[1]
    sines = said.split("## Free Sines")[1].split("## ")[0]
    assert "License: CC0-1.0\n" in sines and "Credit:" not in sines


def test_the_instruments_are_listed_with_their_range_and_license_and_a_word_finds_some(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    command.main(["--instruments"])
    every = capsys.readouterr().out
    assert "test sine" in every and "C2 to C7" in every and "[CC0-1.0]" in every and "warm pad" in every
    command.main(["--instruments", "drum"])
    some = capsys.readouterr().out
    assert "plays kick, snare" in some and "test sine" not in some


def test_the_parts_made_in_code_play_in_tune_and_without_a_recording(play: Play) -> None:
    out = play(tracks=[track("Pad", "warm pad", notes=[["1", "A3", 8]]), track("Sub", "sub bass", notes=[["1", "A1", 8]])])
    for name, hertz in (("pad", 220), ("sub", 55)):
        sound = load(out / f"stems/{name}.wav").mean(axis=0)[RATE : 5 * RATE]
        spectrum = np.abs(np.fft.rfft(sound * np.hanning(len(sound))))
        near = slice(round(hertz * 0.94 * 4), round(hertz * 1.06 * 4))
        heard = (spectrum[near] ** 2 * np.arange(near.start, near.stop)).sum() / (spectrum[near] ** 2).sum() / 4
        assert abs(1200 * np.log2(heard / hertz)) < 8, name


def tone(hertz: float, seconds: float = 1.0) -> np.ndarray:
    """A steady tone with soft ends."""
    time = np.arange(round(seconds * RATE)) / RATE
    return 0.4 * np.sin(2 * np.pi * hertz * time) * np.minimum(1, np.minimum(time / 0.005, (time[-1] - time) / 0.005))


@pytest.fixture
def chopped(project: Path) -> Path:
    """A folder of two pads as `cutroom chop slice` leaves one: a low tone on pad 1 and a high one on pad 2."""
    rows = []
    for number, (name, hertz) in enumerate((("low", 220), ("high", 3520)), 1):
        save(project / f"chops/pads/0{number}.wav", tone(hertz))
        rows.append({"pad": number, "name": name, "file": f"pads/0{number}.wav", "start": float(number), "seconds": 1.0})
    made = {"source": "record.wav", "bpm": 60, "bars": 1, "from": 1.0, "choke": True, "pads": rows}
    (project / "chops/pads.json").write_text(json.dumps(made))
    return project / "chops"


def pads(*notes: list[Any], **fields: Any) -> dict[str, Any]:
    return {"name": "Chops", "pads": "chops/pads.json", "notes": list(notes), **fields}


def pitch(sound: np.ndarray, start: float, end: float) -> float:
    """The loudest frequency in a stretch of a sound."""
    piece = sound[0, round(start * RATE) : round(end * RATE)]
    spectrum = np.abs(np.fft.rfft(piece * np.hanning(len(piece)), 1 << 18))
    return float(spectrum.argmax()) * RATE / (1 << 18)


def test_a_pad_stops_the_one_before_it_unless_choke_is_off(play: Play, chopped: Path) -> None:
    choked = load(play(tracks=[pads(["1.1", 1, 1], ["1.1.5", "high", 1])]) / "stems/chops.wav")
    assert pitch(choked, 0.1, 0.45) == pytest.approx(220, abs=2) and pitch(choked, 0.6, 0.95) == pytest.approx(3520, abs=2)
    low = lambda sound: float(np.abs(np.fft.rfft(sound[0, 30000:45000] * np.hanning(15000), RATE))[220])  # noqa: E731
    open_ = load(play(tracks=[pads(["1.1", 1, 1], ["1.1.5", "high", 1], choke=False)]) / "stems/chops.wav")
    assert low(open_) > 100 * low(choked)
    assert np.abs(np.diff(choked[0])).max() < 1.05 * np.abs(np.diff(tone(3520))).max()


def test_semitones_play_a_pad_higher_and_shorter(play: Play, chopped: Path) -> None:
    sound = load(play(tracks=[pads(["1.1", 1, 2], semitones=12)]) / "stems/chops.wav")
    assert pitch(sound, 0.1, 0.4) == pytest.approx(440, abs=3)
    assert level(sound, 0.55, 0.9) < -90


def test_a_recording_played_higher_is_taken_from_its_own_place_in_the_file(play: Play, project: Path) -> None:
    save(project / "record.wav", np.concatenate([tone(220, 3), tone(880, 3)]))
    laid = {"name": "Record", "audio": "record.wav", "from": 3, "length": 1, "fade_in": 0, "fade_out": 0}
    for semitones in (12, [["1", 12], ["1.2", 12.001]]):
        sound = load(play(tracks=[{**laid, "semitones": semitones}]) / "stems/record.wav")
        assert pitch(sound, 0.1, 0.9) == pytest.approx(1760, abs=4), semitones
        assert level(sound, 1.05, 2) < -90, "its length is as it is heard"


def test_a_pitch_that_falls_slows_the_recording_to_its_end_across_the_pieces_it_is_played_in(play: Play, project: Path) -> None:
    save(project / "record.wav", tone(440, 16))
    sound = load(play(bars=9, tracks=[{"name": "Record", "audio": "record.wav", "semitones": [["1", 0], ["4", -12], ["9", -12]]}]) / "stems/record.wav")
    assert [pitch(sound, at, at + 0.5) for at in (0, 5.75, 14, 20)] == pytest.approx([440, 311, 220, 220], abs=8)
    # Twelve seconds down an octave read 12 / ln 2 / 2 of the file, and the rest of it is read at half speed
    ends = 12 + (16 - 6 / np.log(2)) * 2
    assert level(sound, ends - 0.4, ends - 0.05) > -40 and level(sound, ends + 0.05, ends + 0.4) < -90
    assert np.abs(np.diff(sound[0])).max() < 1.05 * np.abs(np.diff(tone(440))).max(), "no click where one piece meets the next"


def test_a_low_pass_that_opens_lets_the_top_in_from_its_step_on(play: Play, chopped: Path) -> None:
    opening = [["1", 300], ["2", 300, "step"], ["2", 20000]]
    sound = load(play(tracks=[pads(["1", 2, 1], ["2", 2, 1], lowpass=opening)]) / "stems/chops.wav")
    assert level(sound, 4.2, 4.8) - level(sound, 0.2, 0.8) > 40
    assert np.abs(np.diff(sound[0])).max() <= 1.05 * np.abs(np.diff(sound[0, round(4.2 * RATE) : round(4.8 * RATE)])).max()


def test_drive_adds_overtones_and_keeps_the_peak(play: Play, chopped: Path) -> None:
    plain = load(play(tracks=[pads(["1", 1, 1])]) / "stems/chops.wav")
    hard = load(play(tracks=[pads(["1", 1, 1], drive=24)]) / "stems/chops.wav")
    third = lambda sound: float(np.abs(np.fft.rfft(sound[0, 4800:43200], RATE * 4))[660 * 4])  # noqa: E731
    assert third(hard) > 100 * third(plain)
    assert np.abs(hard).max() / np.abs(plain).max() < 1.15


def test_the_lane_says_which_record_it_was_cut_from_and_the_score_plays_again(play: Play, project: Path, chopped: Path) -> None:
    out = play(tracks=[pads(["1.1", 1, 1], ["2", "1 2", 1])])
    assert "Chops: 1 bars from 1.00 s of `record.wav`" in (out / "credits.md").read_text()
    played = json.loads((out / "score.json").read_text())
    command.main(["out/score.json", "again"])
    assert played["tracks"][0]["pads"].endswith("chops/pads.json")
    assert (project / "again/mix.wav").read_bytes() == (out / "mix.wav").read_bytes()
    assert (out / "piece.mid").stat().st_size > 40


@pytest.mark.parametrize(
    ("given", "said"),
    [
        (pads(["1.1", 7, 1]), "7 is not a pad of pads.json"),
        (pads(["1.1", 1, 1], instrument="test sine"), '"instrument" is not for a track that plays "pads"'),
        (pads(["1.1", 1, 1], transpose=3), '"semitones" plays pads higher or lower'),
        (pads(["1.1", 1, 1], lowpass=10), '"lowpass" is 10, and goes from 30 to 20000'),
        (pads(), "it has no notes"),
        (track(semitones=2), 'an instrument\'s notes move with "transpose"'),
    ],
)
def test_what_a_pads_track_cannot_be_is_said(play: Play, chopped: Path, given: dict[str, Any], said: str) -> None:
    assert any(said in problem for problem in problems(play, tracks=[given]))


def test_a_pad_is_only_a_file_beside_its_list(play: Play, project: Path, chopped: Path) -> None:
    save(project / "other.wav", tone(100))
    made = json.loads((chopped / "pads.json").read_text())
    made["pads"][0]["file"] = "../other.wav"
    (chopped / "pads.json").write_text(json.dumps(made))
    assert any("has no file of its own beside it" in problem for problem in problems(play, tracks=[pads(["1.1", 1, 1])]))
