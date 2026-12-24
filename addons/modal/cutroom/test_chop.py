# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Tests of `cutroom chop`: what it reads in a record, what it cuts from one, and what it refuses.

They run offline on records made here, whose tempo, downbeat, and notes are
known to the sample: a kick and a snare in turn over a hat, with a chord that
changes each bar. NumPy, Pedalboard, Pillow, Requests, and FFmpeg are needed; a
machine without one skips, saying which. Run with `pytest addons/modal/cutroom`.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

np = pytest.importorskip("numpy", reason="the measuring is written in NumPy")
AudioFile = pytest.importorskip("pedalboard.io", reason="chop reads and writes sound with Pedalboard").AudioFile
pytest.importorskip("PIL", reason="the pads' picture is drawn with Pillow")
pytest.importorskip("requests", reason="chop shares how cutroom sounds opens a file, which imports it")
pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs FFmpeg")

import chop  # noqa: E402
import score as score_command  # noqa: E402
from scorekit import library, notation  # noqa: E402

RATE = chop.RATE


def save(path: Path, sound: np.ndarray) -> None:
    """Writes a mono or stereo sound as a 48 kHz WAV."""
    sound = np.atleast_2d(np.asarray(sound, np.float32))
    with AudioFile(str(path), "w", RATE, sound.shape[0], bit_depth=24) as file:
        file.write(sound)


def load(path: Path) -> np.ndarray:
    with AudioFile(str(path)) as file:
        assert file.samplerate == RATE
        return file.read(file.frames)


def record(bpm: float, bars: int = 8, lead: float = 0.5) -> np.ndarray:
    """A record at a tempo, its first downbeat `lead` seconds in: kick on one and three, snare on two and four, A then D."""
    beat = 60 / bpm
    out = np.zeros(int((lead + bars * 4 * beat + 0.5) * RATE), np.float32)
    decay = np.arange(int(0.18 * RATE)) / RATE
    noise = np.random.default_rng(1).standard_normal(len(decay))
    kick = 0.7 * np.sin(2 * np.pi * 60 * decay) * np.exp(-decay * 22)
    rattle = np.convolve(noise, np.ones(6) / 6, "same")
    snare = (0.4 * rattle + 0.2 * np.sin(2 * np.pi * 190 * decay)) * np.exp(-decay * 30)
    hat = 0.12 * np.diff(noise, prepend=0) * np.exp(-decay * 90)
    for k in range(bars * 4):
        for offset, sound in ((0.0, kick if k % 2 == 0 else snare), (0.0, hat), (0.5, hat)):
            at = int((lead + (k + offset) * beat) * RATE)
            out[at : at + len(sound)] += sound[: len(out) - at]
    for bar in range(bars):
        notes = (220.0, 277.18, 329.63) if bar % 2 == 0 else (293.66, 369.99, 440.0)
        time = np.arange(int(4 * beat * RATE)) / RATE
        chord = sum(np.sin(2 * np.pi * f * time) for f in notes) * 0.05 * np.minimum(1, np.minimum(time / 0.01, (time[-1] - time) / 0.01))
        at = int((lead + bar * 4 * beat) * RATE)
        out[at : at + len(chord)] += chord[: len(out) - at]
    return out


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A project folder the command runs in."""
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.mark.parametrize("bpm", [72, 90, 124])
def test_the_tempo_and_the_grid_of_a_record_of_known_tempo_are_read(project: Path, bpm: int, capsys: pytest.CaptureFixture[str]) -> None:
    save(project / "r.wav", record(bpm))
    chop.main(["read", "r.wav"])
    said, facts = capsys.readouterr().out.strip().split("\n")
    facts = json.loads(facts)
    assert facts["tempo"]["bpm"] == pytest.approx(bpm, rel=0.005)
    assert said.startswith("r.wav: ")
    beat = 60 / bpm
    off = [(time - 0.5) / beat for time in facts["beats"]]
    assert max(abs(value - round(value)) for value in off) * beat < 0.03
    assert (facts["downbeat"]["seconds"] - 0.5) / (4 * beat) == pytest.approx(round((facts["downbeat"]["seconds"] - 0.5) / (4 * beat)), abs=0.02)


def test_a_given_tempo_and_key_are_taken_over_what_is_heard(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    save(project / "r.wav", record(90))
    chop.main(["read", "r.wav", "--bpm", "45", "--key", "F# minor"])
    facts = json.loads(capsys.readouterr().out.strip().split("\n")[1])
    assert facts["tempo"] == {"bpm": 45.0, "trust": "given", "or": 90.0}
    assert facts["key"] == {"name": "F# minor", "trust": "given"}


def test_pads_cut_on_the_grid_meet_no_click_and_are_listed_with_their_places(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    save(project / "r.wav", record(90))
    chop.main(["slice", "r.wav", "--from", "3.17", "--bars", "2", "--bpm", "90", "--out", "cut"])
    made = json.loads((project / "cut/pads.json").read_text())
    assert made["source"] == "r.wav" and len(made["pads"]) == 16 and made["choke"] is True
    assert (project / "cut/pads.png").stat().st_size > 1000
    starts = [pad["start"] for pad in made["pads"]]
    assert starts == sorted(starts)
    assert max(abs((start - 0.5) / (60 / 90 / 2) - round((start - 0.5) / (60 / 90 / 2))) for start in starts) * (60 / 90 / 2) < 0.03
    for pad in made["pads"]:
        sound = load(project / "cut" / pad["file"])
        assert np.abs(sound[:, 0]).max() < 0.02 and np.abs(sound[:, -1]).max() < 0.02


def test_single_hits_are_told_apart(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    save(project / "r.wav", record(90))
    chop.main(["hits", "r.wav", "--out", "kit"])
    made = json.loads((project / "kit/pads.json").read_text())
    names = {pad["name"]: pad for pad in made["pads"]}
    assert made["choke"] is False and {"kick", "snare"} <= set(names)
    low = lambda name: float((np.abs(np.fft.rfft(load(project / "kit" / names[name]["file"])[0], 48000))[:150] ** 2).sum())  # noqa: E731
    assert low("kick") > 4 * low("snare")


def test_a_loop_is_exactly_its_bars_long_and_runs_round(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    save(project / "r.wav", record(90))
    chop.main(["loop", "r.wav", "--bars", "2", "--bpm", "86", "--from", "0.5", "--source-bpm", "90", "--out", "l.wav"])
    sound = load(project / "l.wav")
    assert sound.shape[1] == round(2 * 4 * 60 / 86 * RATE)
    steps = np.abs(np.diff(sound, axis=1)).max(axis=0)
    assert abs(sound[0, 0] - sound[0, -1]) <= np.percentile(steps, 99.9)


def test_the_credits_of_a_score_name_the_record_a_loop_was_cut_from(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    save(project / "r.wav", record(90))
    chop.main(["loop", "r.wav", "--bars", "2", "--bpm", "90", "--from", "0.5", "--source-bpm", "90", "--out", "l.wav"])
    score = {"title": "T", "tempo": 90, "tracks": [{"name": "Intro", "audio": "l.wav", "at": "1"}]}
    (project / "t.json").write_text(json.dumps(score))
    said = score_command.credits(notation.read(project / "t.json", library.Library()))
    assert "Cut from" in said and "`r.wav`" in said


def test_a_voice_is_stretched_to_the_beat_and_its_first_word_lands_on_the_bar(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    voice = np.zeros(12 * RATE, np.float32)
    time = np.arange(int(0.6 * RATE)) / RATE
    word = 0.3 * np.sin(2 * np.pi * 180 * time) * np.minimum(1, np.minimum(time / 0.01, (time[-1] - time) / 0.01))
    for start in (0.73, 2.9, 5.2):
        voice[int(start * RATE) :][: len(word)] += word
    save(project / "v.wav", voice)
    chop.main(["voice", "v.wav", "--source-bpm", "84", "--bpm", "86", "--at", "3", "--out", "lined.wav"])
    said = capsys.readouterr().out
    assert "stretched +2.4%" in said
    lined = load(project / "lined.wav")[0]
    bar = 4 * 60 / 86
    heard = np.flatnonzero(np.abs(lined) > 0.02)
    assert heard[0] / RATE == pytest.approx(2 * bar, abs=0.04)
    onsets = [heard[0]] + [b for a, b in zip(heard, heard[1:]) if b - a > RATE // 2]
    step = bar / 16
    assert max(abs(at / RATE / step - round(at / RATE / step)) * step for at in onsets) < 0.04


def test_dust_narrows_the_top_and_is_the_same_each_time(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    save(project / "r.wav", record(90))
    for name in ("a", "b"):
        chop.main(["loop", "r.wav", "--bars", "1", "--bpm", "90", "--from", "0.5", "--source-bpm", "90", "--dust", "1", "--out", f"{name}.wav"])
    chop.main(["loop", "r.wav", "--bars", "1", "--bpm", "90", "--from", "0.5", "--source-bpm", "90", "--out", "clean.wav"])
    a, b, clean = (load(project / f"{name}.wav") for name in ("a", "b", "clean"))
    assert np.array_equal(a, b)
    top = lambda sound: float((np.abs(np.fft.rfft(sound[0]))[len(sound[0]) // 4 :] ** 2).sum())  # noqa: E731
    assert top(a) < 0.5 * top(clean)


@pytest.mark.parametrize(
    "argv",
    [
        ["read", "/etc/hostname"],
        ["read", "../outside.wav"],
        ["read", "/dev/zero"],
        ["slice", "r.wav", "--from", "0.5", "--bars", "1", "--out", "../away"],
        ["loop", "r.wav", "--bars", "1", "--bpm", "90", "--out", "/tmp/away.wav"],
    ],
)
def test_nothing_outside_the_project_folder_is_read_or_written(project: Path, argv: list[str]) -> None:
    save(project / "r.wav", record(90, bars=2))
    with pytest.raises(SystemExit, match="^cutroom chop: .*(outside the project folder|not a file)"):
        chop.main(argv)
    assert not (project.parent / "away").exists()


def test_a_broken_file_ends_in_a_sentence(project: Path) -> None:
    (project / "broken.wav").write_bytes(b"RIFF\x00\x00\x00\x00WAVEnonsense")
    (project / "list.m3u8").write_text("#EXTM3U\n#EXTINF:1,\n/etc/hostname\n")
    for name in ("broken.wav", "list.m3u8"):
        with pytest.raises(SystemExit, match="^cutroom chop: .*no sound FFmpeg can read"):
            chop.main(["read", name])
