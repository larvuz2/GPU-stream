# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The sound libraries without a plug-in: stretching, grains, moves, notes, presets, the search, and our instruments' text.

What the plug-ins themselves render is `test_libraries_played.py`'s, which
needs a machine that has them.
"""

from __future__ import annotations

import base64
import importlib
import json
import re
import struct
from importlib.util import find_spec
from pathlib import Path

import pytest

pytest.importorskip("numpy", reason="the commands measure with NumPy")

import cardinal_art
import numpy as np

from moody_sound import cli, media, score
from moody_sound.cli import Wrong
from moody_sound.commands import play
from moody_sound.libraries import catalog, credits, grain, host, index, measure, moves, notes, places, prepare, presets, render, sources, stretch

HERE = Path(__file__).resolve().parent
INSTRUMENTS = HERE / "instruments"
RATE = 48000


def tone(hertz: float, seconds: float, level: float = 0.2) -> np.ndarray:
    """A sine, in mono."""
    return (level * np.sin(2 * np.pi * hertz * np.arange(round(seconds * RATE)) / RATE)).astype(np.float32)[None]


def pitch(sound: np.ndarray) -> float:
    """The strongest frequency of a sound."""
    mono = sound.mean(axis=0)
    return float(np.argmax(np.abs(np.fft.rfft(mono * np.hanning(len(mono))))) * RATE / len(mono))


# Stretching


def test_a_stretched_sound_is_as_many_times_as_long_at_the_same_pitch_and_within_a_decibel_and_a_half() -> None:
    sound = np.repeat(tone(440, 1.0), 2, axis=0)
    long = stretch.stretch(sound, 10, 0.25)
    assert long.shape == (2, 10 * RATE)
    assert pitch(long) == pytest.approx(440, abs=4)
    middle = long[:, RATE : 9 * RATE]
    assert measure.level(middle) == pytest.approx(measure.level(sound), abs=1.5)
    assert pitch(stretch.stretch(sound, 4, 0.25, pitch=12)) == pytest.approx(880, abs=8)


def test_the_same_seed_gives_the_same_stretch_and_another_gives_another() -> None:
    sound = tone(300, 0.5)
    assert np.array_equal(stretch.stretch(sound, 4, seed=3), stretch.stretch(sound, 4, seed=3))
    assert not np.array_equal(stretch.stretch(sound, 4, seed=3), stretch.stretch(sound, 4, seed=4))


def test_a_freeze_holds_the_moment_it_names() -> None:
    sound = np.concatenate([tone(300, 1.0), tone(900, 1.0)], axis=1)
    assert pitch(stretch.stretch(sound, freeze=0.5, seconds=4)) == pytest.approx(300, abs=5)
    assert pitch(stretch.stretch(sound, freeze=1.5, seconds=4)) == pytest.approx(900, abs=5)


def test_a_looped_stretch_goes_round_without_a_step() -> None:
    loop = stretch.stretch(tone(220, 2.0), 4, 0.25, loop=True)
    steps = np.abs(np.diff(np.concatenate([loop, loop], axis=1), axis=1))
    seam = loop.shape[1] - 1
    assert steps[:, seam].max() <= steps[:, : seam - 10].max()
    quiet = measure.level(np.concatenate([loop[:, -2400:], loop[:, :2400]], axis=1))
    assert quiet > measure.level(loop) - 6, "the level does not dip where it joins"


def test_a_stretch_whose_speed_moves_spends_its_time_where_it_is_told() -> None:
    sound = np.concatenate([tone(300, 1.0), tone(900, 1.0)], axis=1)
    slowing = stretch.stretch(sound, moves.Move("times", [0, 1, 1.01, 9], [1, 1, 8, 8]), 0.1)
    assert slowing.shape[1] / RATE == pytest.approx(9, abs=0.5), "a second as it was, and a second eight times as long"


def test_a_stretch_without_sound_or_without_end_is_refused() -> None:
    with pytest.raises(ValueError, match="no sound"):
        stretch.stretch(np.zeros((2, 0)))
    with pytest.raises(ValueError, match="longer than 30 minutes"):
        stretch.stretch(tone(200, 30.0), 100)


@pytest.mark.parametrize("times", [0, -3, float("nan"), float("inf"), moves.move("times", "0:2 1:-1")])
def test_a_stretch_to_no_length_is_refused_in_words(times: moves.Value) -> None:
    with pytest.raises(ValueError, match="over 0"):
        stretch.stretch(tone(200, 1.0), times)


# Grains


def test_a_cloud_keeps_its_loudness_as_its_density_changes() -> None:
    sound = np.random.default_rng(0).normal(0, 0.1, (2, 2 * RATE)).astype(np.float32)
    thick, thicker = (measure.level(grain.grain(sound, density=density, seconds=4)) for density in (100, 800))
    assert thick == pytest.approx(thicker, abs=2)


def test_a_cloud_follows_density_pitch_and_level_over_time() -> None:
    made = grain.grain(tone(400, 2.0), grain=0.1, density=moves.Move("density", [0, 2, 2.01, 4], [0, 0, 100, 100]), pitch=12, seconds=4)
    assert measure.level(made[:, : int(1.9 * RATE)]) == -120
    assert pitch(made[:, 2 * RATE :]) == pytest.approx(800, abs=12)
    quiet = grain.grain(tone(400, 2.0), density=100, level=moves.Move("level", [0, 4], [0, -40]), seconds=4)
    assert measure.level(quiet[:, :RATE]) > measure.level(quiet[:, -RATE:]) + 20


def test_a_cloud_stays_where_it_is_put_and_is_as_wide_as_it_is_told() -> None:
    sound = np.concatenate([tone(300, 1.0), tone(900, 1.0)], axis=1)
    there = grain.grain(sound, position=1.5, spray=0.1, density=60, seconds=3, spread=0)
    assert pitch(there) == pytest.approx(900, abs=10)
    assert np.allclose(there[0], there[1], atol=1e-6), "no spread is the middle"
    wide = grain.grain(sound, position=1.5, density=60, seconds=3, spread=1)
    assert measure.level(wide[0] - wide[1]) > -40


# Moves


def test_points_are_read_with_their_units_and_held_past_their_ends() -> None:
    made = moves.move("Cutoff", "0:200hz 3:4khz 8s:400")
    assert made.at(np.array([0, 1.5, 3, 8, 20])).tolist() == [200, 2100, 4000, 400, 400]
    assert moves.move("M1", "0:@0.2 3:@0.9").raw and not made.raw


@pytest.mark.parametrize(("said", "why"), [("fast", "write points as"), ("0:1 2:@0.5", "all in its units"), ("{bad", "not JSON"), ('{"from": "level", "to": [0, 1]}', "needs a control track")])
def test_a_path_that_cannot_be_read_says_why(said: str, why: str) -> None:
    with pytest.raises(Wrong, match=why):
        moves.move("Cutoff", said)


def test_a_mapping_of_time_needs_no_control_track() -> None:
    made = moves.move("cc1", {"from": "time", "low": 0, "high": 4, "to": [0, 100]}, seconds=4)
    assert made.at(np.array([0.0, 2.0, 4.0])) == pytest.approx([0, 50, 100], abs=1)


# Controllers


def test_controllers_the_wheel_and_pressure_become_their_midi_messages() -> None:
    assert render.wheel("cc1", 90) == bytes([0xB0, 1, 90])
    assert render.wheel("bend", 0) == bytes([0xE0, 0, 64])
    assert render.wheel("pressure", 300) == bytes([0xD0, 127])
    with pytest.raises(Wrong, match="cc0 to cc127"):
        render.wheel("cc200", 1)
    sent = render.wheels({}, [moves.Move("cc1", [0, 1], [0, 127])], 1.0)
    assert sent[0] == (bytes([0xB0, 1, 0]), 0.0) and len({message for message, _ in sent}) == len(sent), "no value is sent twice"


# Notes

needs_scores = pytest.mark.skipif(
    score.scripts() is None or find_spec("pedalboard") is None, reason="notes are read by the score player's reader, which needs its scripts and Pedalboard"
)


def test_rows_follow_each_other_and_take_bars_beats_and_seconds() -> None:
    assert notes.rows("D3,A3 2 bars p; 3.1 E4 4; 12.5s C2 1/3 100") == [["0.000000s", "D3,A3", "2 bars", "p"], ["3.1", "E4", "4"], ["12.5s", "C2", "1/3", 100]]
    assert notes.rows("C4 2; E4", tempo=120)[1][0] == "1.000000s"


@pytest.mark.parametrize("text", ["", "3", "C4 4 5 6", "C4 2 bars 4 4 mp"])
def test_rows_that_cannot_be_read_are_refused(text: str) -> None:
    with pytest.raises(Wrong):
        notes.rows(text)


@needs_scores
def test_written_notes_become_midi_at_their_seconds() -> None:
    part = notes.written("C4 2 127; E4 2", tempo=120)
    down = [(message[1], at) for message, at in part.events if message[0] == 0x90]
    assert [key for key, _ in down] == [60, 64]
    assert [at for _, at in down] == pytest.approx([0, 1], abs=0.01)
    assert part.seconds == pytest.approx(2, abs=0.1)


@needs_scores
def test_a_note_outside_the_instrument_is_refused() -> None:
    small = index.Entry("hang", "freepats", "instrument", "", low=57, high=74)
    with pytest.raises(Wrong):
        notes.written("C1 4", entry=small)


# Presets


def test_a_preset_gives_back_what_was_put_into_it_and_becomes_soundcrafts_text() -> None:
    made = presets.preset(presets.SURGE, b"sub3 state")
    assert presets.parts(made) == (presets.SURGE, b"sub3 state", b"")
    plugin, text = presets.soundcraft(made)
    assert plugin == f"vst3:{presets.SURGE}"
    assert base64.b64decode(text) == b"SCV3" + struct.pack("<I", 10) + b"sub3 state" + struct.pack("<I", 0)
    with pytest.raises(ValueError, match="not a VST3 preset"):
        presets.parts(b"nothing of the kind")


def test_a_surge_patch_is_the_state_behind_its_header(tmp_path: Path) -> None:
    state = b"sub3" + bytes(40)
    path = tmp_path / "a.fxp"
    path.write_bytes(b"CcnK" + bytes(4) + b"FPCh" + bytes(4) + b"cjs3" + bytes(36) + struct.pack(">i", len(state)) + state)
    assert presets.parts(presets.of_file(path)) == (presets.SURGE, state, b"")
    path.write_bytes(b"no patch")
    with pytest.raises(ValueError, match="not a patch file"):
        presets.of_file(path)


def test_sfizzs_state_names_the_file_by_its_whole_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "mine.sfz").write_text("<region> sample=*sine")
    class_id, state, _ = presets.parts(presets.of_file(Path("mine.sfz")))
    assert class_id == presets.SFIZZ and str((tmp_path / "mine.sfz").resolve()).encode() in state
    plugin, text = presets.soundcraft(presets.of_file(Path("mine.sfz")))
    assert plugin == "clap:tools.sfz.sfizz" and base64.b64decode(text) == state, "SoundCraft plays the CLAP plug-in, whose state has nothing around it"


# Measures


def test_a_note_is_described_as_it_is() -> None:
    fade = np.minimum(1, np.arange(4 * RATE) / (1.5 * RATE))
    slow = measure.words(measure.describe(np.repeat(tone(50, 4.0), 2, axis=0) * fade, 2.5))
    assert {"dark", "sub", "slow"} <= set(slow)
    decay = np.exp(-np.arange(4 * RATE) / (0.3 * RATE))
    quick = measure.words(measure.describe(np.repeat(tone(3000, 4.0), 2, axis=0) * decay, 2.5))
    assert {"bright", "fast", "dying"} <= set(quick) and not {"sub", "slow"} & set(quick)
    assert measure.describe(np.zeros((2, 4 * RATE)), 2.5) is None


# The index


@pytest.fixture
def shelf(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """An index of a few entries in the place of the machine's."""
    rows = [
        {"name": "Distant", "library": "surge", "kind": "instrument", "plugin": "Surge XT.vst3", "category": "pad", "words": ["dark", "slow", "sub"]},
        {"name": "Glint", "library": "surge", "kind": "instrument", "plugin": "Surge XT.vst3", "category": "bells", "words": ["bright", "fast", "pure"]},
        {"name": "low strings", "library": "moody", "kind": "instrument", "plugin": "sfizz.vst3", "category": "strings", "words": ["dark", "slow"]},
        {"name": "War Horn", "library": "obxf", "kind": "instrument", "plugin": "OB-Xf.vst3", "category": "brass", "about": "one low stab"},
        {"name": "Dragonfly Hall Reverb", "library": "dragonfly", "kind": "effect", "plugin": "DragonflyHallReverb.vst3"},
    ]
    (tmp_path / "index.json").write_text(json.dumps({"entries": rows, "silent": []}))
    monkeypatch.setenv("MOODY_SOUND_LIBRARIES", str(tmp_path))
    index.everything.cache_clear()
    yield
    index.everything.cache_clear()


@pytest.mark.usefixtures("shelf")
@pytest.mark.parametrize(
    ("words", "first"), [("dark slow pad with sub", "Distant"), ("glassy bell", "Glint"), ("cinematic low strings", "low strings"), ("braam", "War Horn"), ("a dark thing unheard of", "Distant")]
)
def test_a_search_in_an_agents_words_finds_the_sound_that_is_like_them(words: str, first: str) -> None:
    assert index.search(words)[0].name == first


@pytest.mark.usefixtures("shelf")
def test_a_search_keeps_to_a_library_and_a_category_and_never_lists_an_effect() -> None:
    assert [made.name for made in index.search("dark", library="moody")] == ["low strings"]
    assert [made.name for made in index.search(category="bells")] == ["Glint"]
    assert all(made.kind == "instrument" for made in index.search())
    assert index.plugin("hall", "effect").name == "Dragonfly Hall Reverb"


@pytest.mark.usefixtures("shelf")
def test_an_instrument_that_is_not_there_is_refused_with_the_way_to_find_one() -> None:
    with pytest.raises(Wrong, match="moody-sound instruments WORDS"):
        index.instrument("no such thing")


# The catalog


def test_every_plug_in_belongs_to_a_library_and_every_alias_to_a_plug_in() -> None:
    names = {library.name for library in catalog.LIBRARIES}
    assert {made.library for made in catalog.PLUGINS} <= names
    assert set(catalog.ALIASES.values()) <= {made.name for made in catalog.PLUGINS}


def test_every_library_says_its_license_and_gives_a_command_that_is_read() -> None:
    known = cli.found()
    for library in catalog.LIBRARIES:
        assert re.search(r"GPL|BSD|MIT|CC0|CC BY", library.license), library.name
        if library.command.startswith("moody-sound "):
            assert library.command.split()[1] in known


def test_the_freepats_of_the_catalog_are_those_of_the_lock() -> None:
    lock = (HERE / "sound.lock").read_text()
    assert set(re.findall(r"^freepats (\S+) ", lock, re.MULTILINE)) == set(catalog.FREEPATS)


# Our instruments


def written() -> list[Path]:
    """The SFZ files of ours, the pattern not among them."""
    return [path for path in sorted(INSTRUMENTS.glob("*.sfz")) if not path.name.startswith("_")]


def test_there_are_at_least_twelve_instruments_and_each_says_what_it_is() -> None:
    assert len(written()) >= 12
    for path in written():
        said = index._meta(path)
        assert {"name", "category", "range", "about"} <= set(said), path.name
        low, high = map(int, said["range"].split("-"))
        assert low <= int(said.get("key", 60)) <= high, path.name


def test_every_sample_an_instrument_plays_is_made_and_every_one_that_is_made_is_played() -> None:
    made = {recipe.name for recipe in prepare.recipes(INSTRUMENTS / "samples.txt")}
    played = {name for path in written() for name in re.findall(r"sample=samples/(\S+)\.flac", path.read_text())}
    sources = {recipe.source for recipe in prepare.recipes(INSTRUMENTS / "samples.txt")}
    assert played <= made
    assert made - played <= sources, "what is not played is at least made into another"


def test_every_recording_a_sample_is_made_of_is_pinned() -> None:
    pinned = set(re.findall(r"^[0-9a-f]{64}  (.+)$", (HERE / "sound.lock").read_text(), re.MULTILINE))
    known = prepare.recipes(INSTRUMENTS / "samples.txt")
    names = {recipe.name for recipe in known}
    assert {recipe.source for recipe in known if recipe.source not in names and not recipe.source.startswith("recorded/")} == pinned


def test_a_recipe_trims_reverses_and_levels() -> None:
    sound = np.concatenate([np.zeros((1, RATE // 2), np.float32), tone(440, 1.0, 0.05) * np.linspace(1, 0.1, RATE, dtype=np.float32)], axis=1)
    forward = prepare.made(prepare.Recipe("a", "copy", "b"), sound, RATE)
    assert forward.shape[1] == pytest.approx(RATE, abs=RATE * 0.01), "the silence before it is gone"
    backward = prepare.made(prepare.Recipe("a", "reverse", "b"), sound, RATE)
    assert measure.level(backward[:, -4800:]) > measure.level(backward[:, :4800]) + 10
    assert measure.peak(forward) <= prepare.CEILING + 0.01


def test_a_recipe_that_cannot_be_read_names_its_line(tmp_path: Path) -> None:
    path = tmp_path / "samples.txt"
    path.write_text("# a list\na | melt | b\n")
    with pytest.raises(ValueError, match="line 2"):
        prepare.recipes(path)


# The commands


@pytest.fixture
def ask(capsys: pytest.CaptureFixture[str]):
    """Runs the command line and gives its status, its output, and its errors."""

    def asked(*words: str) -> tuple[int, str, str]:
        status = cli.main(words)
        said = capsys.readouterr()
        return status, said.out, said.err

    return asked


def test_stretch_and_grain_write_what_they_made_and_say_its_level(ask, tmp_path: Path) -> None:
    source = tmp_path / "in.wav"
    media.write_sound(source, np.repeat(tone(330, 1.0), 2, axis=0))
    status, said, _ = ask("stretch", str(source), str(tmp_path / "long.wav"), "--times", "3")
    assert status == 0 and "3.00 s, RMS" in said
    status, said, _ = ask("grain", str(source), str(tmp_path / "dust.wav"), "--grain", "80ms", "--automate", "density=0:10 2:80", "--seconds", "2")
    assert status == 0 and media.read_sound(tmp_path / "dust.wav").shape[1] == 2 * RATE
    status, _, said = ask("grain", str(source), str(tmp_path / "dust.wav"), "--automate", "color=0:1 2:3")
    assert status != 0 and "color cannot be moved" in said


@pytest.mark.parametrize(("command", "option"), [("stretch", "--seconds"), ("stretch", "--window"), ("grain", "--seconds"), ("grain", "--grain")])
def test_a_length_of_nothing_is_refused_as_it_is_read(command: str, option: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        cli.main([command, "in.wav", str(tmp_path / "out.wav"), option, "-2"])
    assert "over 0" in capsys.readouterr().err


@pytest.mark.parametrize("broken", [float("nan"), float("inf")])
@pytest.mark.parametrize("command", ["play", "plugin", "stretch", "grain"])
def test_a_render_with_a_sample_that_is_no_number_is_not_written(ask, command: str, broken: float, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    sound = np.repeat(tone(330, 1.0), 2, axis=0)
    media.write_sound(tmp_path / "in.wav", sound)
    sound[1, RATE // 2 :] = broken
    entry = index.Entry(name="One", library="surge", kind="instrument", plugin="One.vst3")
    monkeypatch.setattr(index, "instrument", lambda name: entry)
    monkeypatch.setattr(notes, "written", lambda *_, **__: notes.Played([(b"\x90\x3c\x50", 0.0), (b"\x80\x3c\x00", 1.0)], 1.0))
    monkeypatch.setattr(render, "play", lambda *_, **__: render.Made(sound, {}))
    monkeypatch.setattr(render, "effect", lambda *_, **__: render.Made(sound, {}))
    monkeypatch.setattr(stretch, "stretch", lambda *_, **__: sound)
    monkeypatch.setattr(grain, "grain", lambda *_, **__: sound)
    out = tmp_path / "out.wav"
    words = {"play": ["One", "C4", "--out", str(out)], "plugin": ["One", str(tmp_path / "in.wav"), str(out)]}
    status, _, said = ask(command, *words.get(command, [str(tmp_path / "in.wav"), str(out)]))
    assert status != 0 and "from 0.50 s on" in said and "no number" in said
    assert not out.exists()


def test_what_is_written_beside_a_sound_gets_its_folder(ask, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    sound = np.repeat(tone(330, 1.0), 2, axis=0)
    media.write_sound(tmp_path / "in.wav", sound)
    entry = index.Entry(name="One", library="surge", kind="instrument", plugin="One.vst3")
    monkeypatch.setattr(index, "instrument", lambda name: entry)
    monkeypatch.setattr(index, "plugin", lambda *_: entry)
    monkeypatch.setattr(presets, "track", lambda *_: "{}")
    monkeypatch.setattr(notes, "written", lambda *_, **__: notes.Played([(b"\x90\x3c\x50", 0.0), (b"\x80\x3c\x00", 1.0)], 1.0))
    monkeypatch.setattr(render, "play", lambda *_, **__: render.Made(sound, {}, b"state"))
    monkeypatch.setattr(render, "effect", lambda *_, **__: render.Made(sound, {}, b"state"))
    status, _, said = ask("play", "One", "C4", "--out", str(tmp_path / "a" / "one.wav"), "--preset", str(tmp_path / "b" / "one.vstpreset"), "--soundcraft", str(tmp_path / "c" / "one.jsonl"))
    assert status == 0, said
    status, _, said = ask("plugin", "One", str(tmp_path / "in.wav"), str(tmp_path / "two.wav"), "--soundcraft", str(tmp_path / "d" / "two.track.json"))
    assert status == 0, said
    assert sorted(path.name for path in tmp_path.glob("[a-d]/*")) == ["one.jsonl", "one.track.json", "one.vstpreset", "one.wav", "two.track.json"]


def test_libraries_are_told_apart_in_words_and_an_unknown_one_is_refused(ask) -> None:
    status, said, _ = ask("libraries")
    assert status == 0 and all(f"{library.name}: " in said for library in catalog.LIBRARIES)
    status, said, _ = ask("libraries", "surge")
    assert status == 0 and "GPL-3" in said
    status, _, said = ask("libraries", "nothing of the kind")
    assert status != 0


def test_a_library_says_where_the_source_of_its_program_is_and_what_was_changed_in_it(ask) -> None:
    status, said, _ = ask("libraries", "grain")
    said = " ".join(said.split())
    assert status == 0 and "AGPL-3.0" in said and "tree/d33a47bbf0736b054c2e52cebb517fbbf975b639" in said
    assert f"{sources.REPOSITORY}/granade.patch" in said and f"{sources.REPOSITORY}/build.sh" in said


def test_the_source_of_every_plug_in_is_named_for_the_very_download_or_commit_that_is_installed() -> None:
    lock = {name: url for name, url in re.findall(r"^archive (\S+) \S+ (\S+)$", (HERE / "sound.lock").read_text(), re.MULTILINE)}
    built = {(url.removesuffix(".git"), commit) for commit, url in re.findall(r"^commit \S+ (\S+) (\S+)$", (HERE / "build.lock").read_text(), re.MULTILINE)}
    assert {made.release for made in sources.SOURCES if made.release} == set(lock.values())
    assert {(made.repository, made.commit) for made in sources.SOURCES if not made.release and not made.package} == built
    assert {made.licenses: made.release for made in sources.SOURCES if made.release} == lock, "each has its license in the folder it is named for"
    there = {file for made in sources.SOURCES for file in made.files} | {"DragonflyRoomReverb.vst3", "DragonflyPlateReverb.vst3", "DragonflyEarlyReflections.vst3"}
    assert {made.file for made in catalog.PLUGINS if made.name != "Shortcircuit XT"} <= there
    assert all(re.fullmatch(r"[0-9a-f]{40}", made.commit) for made in sources.SOURCES if not made.package)
    assert all((HERE / name).is_file() for name in re.findall(rf"{re.escape(sources.REPOSITORY)}/([\w.]+)", "\n".join([sources.text(), *(made.made() for made in sources.SOURCES)])))


# Cardinal's pictures

LISTED = """
## ARTWORK / PANEL LICENSES
| Name | License(s) | Additional notes |
|------|------------|------------------|
| Free/* | GPL-3.0-or-later | |
| Free/knob.svg | CC-BY-NC-4.0 | |
| Free/Old/* | CC-BY-NC-SA-3.0 | Unused in Cardinal |
| MindMeld/* | CC-BY-NC-ND-4.0 | |
| MindMeld/fonts/*.ttf | Apache-2.0 | |
| surgext/* | GPL-3.0-or-later | |
| surgext/xt/* | CC-BY-NC-SA-4.0 | |
| Asked/* | Custom | used with permission |
| Unsure/* | ??? | |
""" + "".join(f"| More{number}/* | MIT | |\n" for number in range(50))


def test_only_the_pictures_that_anyone_may_hand_on_are_left_of_cardinal(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    listed, resources = tmp_path / "LICENSES.md", tmp_path / "Resources"
    listed.write_text(LISTED)
    stay = ["Free/res/panel.svg", "MindMeldModular/res/fonts/a.ttf", "surgext/build/a.wt", "More1/res/a.svg", "Nobody/plugin.json"]
    blank = ["Free/res/knob.svg", "Free/res/Old/a.svg", "MindMeldModular/res/a.svg", "surgext/xt/a.svg", "Asked/res/a.svg", "Unsure/a.svg", "Nobody/a.svg"]
    go = ["MindMeldModular/presets/a.vcvm", "Nobody/a.png"]
    for name in (*stay, *blank, *go):
        (resources / name).parent.mkdir(parents=True, exist_ok=True)
        (resources / name).write_text("its own")
    (resources / "patches").mkdir()
    for name, plugins in {"kept": ["Free", "Cardinal", "Asked"], "meld": ["Free", "MindMeldModular"], "surge": ["SurgeXTRack"]}.items():
        (resources / "patches" / f"{name}.vcv").write_text(json.dumps({"modules": [{"plugin": plugin, "model": "a"} for plugin in plugins]}))
    assert cardinal_art.main(["check", str(resources), str(listed)]) == 1
    assert len(capsys.readouterr().out.splitlines()) == len(blank) + len(go) + 2
    assert cardinal_art.main(["clear", str(resources), str(listed)]) == 0
    assert cardinal_art.main(["check", str(resources), str(listed)]) == 0
    assert all((resources / name).read_text() == "its own" for name in stay)
    assert all((resources / name).read_bytes() == cardinal_art.BLANK for name in blank)
    assert not any((resources / name).exists() for name in go) and [path.stem for path in (resources / "patches").iterdir()] == ["kept"]


def test_a_text_that_is_not_cardinals_list_clears_nothing(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="not Cardinal's list"):
        cardinal_art.rows("| Free/* | MIT | |")


def test_our_patches_for_cardinal_use_modules_whose_pictures_are_free_and_hear_a_key() -> None:
    patches = {path.stem: json.loads(path.read_text()) for path in (INSTRUMENTS / "rack").glob("*.vcv")}
    assert set(patches) == set(index.RACK)
    for name, patch in patches.items():
        assert {module["plugin"] for module in patch["modules"]} <= {"Cardinal", "Fundamental", "Valley"}, name
        assert "HostMIDI" in {module["model"] for module in patch["modules"]}


# Credits


@pytest.fixture
def recordings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A machine with a piano that has to be credited and strings that do not."""
    folder = tmp_path / "instruments"
    for name in ("grand-piano", "violins"):
        (folder / name).mkdir(parents=True)
        (folder / name / "C4.flac").touch()
    asks = {"title": "A Piano", "author": "Somebody", "license": "CC-BY-3.0", "page": "https://example.org", "credit": "A Piano by Somebody, CC BY 3.0", "required": True}
    (folder / "index.json").write_text(json.dumps({
        "sources": {"piano": asks, "strings": {**asks, "credit": "", "required": False}},
        "instruments": {"grand piano": {"file": "grand-piano.json", "source": "piano"}, "violins": {"file": "violins.json", "source": "strings"}},
    }))  # fmt: skip
    monkeypatch.setattr(places, "RECORDED", folder)
    credits._recorded.cache_clear()
    yield folder
    credits._recorded.cache_clear()


def test_an_instrument_over_recordings_that_ask_for_a_credit_is_known_by_the_files_it_plays(recordings: Path, tmp_path: Path) -> None:
    sfz = tmp_path / "own.sfz"
    sfz.write_text("<control> default_path=instruments/\n<region> sample=violins/C4.flac key=60 // sample=grand-piano/C4.flac\n")
    assert credits.of(str(sfz)) == [] == credits.of("") == credits.of("/a/patch.fxp")
    sfz.write_text("<control> default_path=instruments\\\n<region> sample=grand-piano\\C4.flac key=60\n<region> sample=grand-piano/C4.flac lokey=61\n")
    assert [one["line"] for one in credits.of(str(sfz))] == ["A Piano by Somebody, CC BY 3.0"]
    (tmp_path / "kept.vstpreset").write_bytes(b"VST3\0\0" + str(sfz).encode() + b"\0\1")
    assert len(credits.of(str(tmp_path / "kept.vstpreset"))) == 1


def test_a_credit_is_printed_and_kept_beside_the_sound_until_another_sound_takes_its_place(recordings: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    sfz, out = tmp_path / "own.sfz", tmp_path / "film" / "a.wav"
    out.parent.mkdir()
    sfz.write_text("<region> sample=instruments/grand-piano/C4.flac")
    (out.parent / "credits.md").write_text("# Sounds\n\nours\n")
    for _ in range(2):
        credits.leave(out, credits.of(str(sfz)))
        assert "the finished piece has to show: A Piano by Somebody, CC BY 3.0" in capsys.readouterr().out
    page = (out.parent / "credits.md").read_text()
    assert page.count("A Piano by Somebody") == 1 and "ours" in page and "**credit needed**" in page
    assert [credits.line(one) for one in credits.of_sound(out)] == ["A Piano by Somebody, CC BY 3.0"]
    credits.leave(out, [])
    assert "Somebody" not in (out.parent / "credits.md").read_text() and json.loads((out.parent / "credits.json").read_text()) == []
    credits.leave(tmp_path / "b.wav", [])
    assert not (tmp_path / "credits.json").exists()


def test_a_score_that_lays_such_a_sound_in_credits_it(recordings: Path, tmp_path: Path) -> None:
    pytest.importorskip("pedalboard", reason="the score player plays with Pedalboard")
    score.scripts()
    player = importlib.import_module("score")
    sfz = tmp_path / "own.sfz"
    sfz.write_text("<region> sample=instruments/grand-piano/C4.flac")
    credits.leave(tmp_path / "a.wav", credits.of(str(sfz)))
    entry = player.found_sound(tmp_path / "a.wav")
    assert entry["credit_needed"] and "Somebody" in player.credit_line(entry)


def test_a_sound_made_of_one_that_asks_for_a_credit_asks_for_it_too(ask, recordings: Path, tmp_path: Path) -> None:
    source = tmp_path / "in.wav"
    media.write_sound(source, np.repeat(tone(330, 1.0), 2, axis=0))
    sfz = tmp_path / "own.sfz"
    sfz.write_text("<region> sample=instruments/grand-piano/C4.flac")
    credits.leave(source, credits.of(str(sfz)))
    for command, out in (("stretch", "long.wav"), ("grain", "dust.wav")):
        status, said, _ = ask(command, str(source), str(tmp_path / out))
        assert status == 0 and "A Piano by Somebody" in said and credits.of_sound(tmp_path / out)


def test_no_sample_of_ours_is_made_of_a_recording_that_asks_for_a_credit() -> None:
    made = {recipe.source.split("/")[1] for recipe in prepare.recipes(INSTRUMENTS / "samples.txt") if recipe.source.startswith("recorded/")}
    assert not made & {"grand-piano", "drum-kit"}


def test_a_builder_says_how_many_programs_run_at_a_time(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MOODY_SOUND_JOBS", "7")
    assert places.jobs() == 7


def test_a_track_preset_for_soundcraft_holds_the_plug_in_with_its_state_in_one_slot() -> None:
    made = presets.preset(presets.SURGE, b"sub3 state")
    plugin, state = presets.soundcraft(made)
    synth, effect = (json.loads(presets.track("Distant", made, instrument)) for instrument in (True, False))
    assert synth["format"] == effect["format"] == "soundcraft-track-preset"
    assert (synth["instrument"]["plugin"], synth["instrument"]["state"]) == (plugin, state) and not any(synth["mixer"]["inserts"])
    assert effect["instrument"] is None and effect["mixer"]["inserts"][0]["state"] == state and not any(effect["mixer"]["inserts"][1:])


def test_the_state_of_an_sfz_file_holds_the_controllers_the_file_starts(tmp_path: Path) -> None:
    path = tmp_path / "a.sfz"
    path.write_text("// set_cc7=1\n<control> set_cc1=127 set_hdcc20=0.5\n<region> sample=*sine\n")
    state = presets.parts(presets.sfizz(path))[1]
    assert struct.pack("<iIHfHf", -1, 2, 1, 1.0, 20, 0.5) in state


class Knob:
    """A parameter of `Anew`, which shows where it stands."""

    name, num_steps, is_discrete, is_boolean, label = "level", 2, False, False, ""

    def __init__(self, raw_value: float) -> None:
        self.raw_value = raw_value

    def get_text_for_raw_value(self, place: float) -> str:
        """Its place as a number."""
        return f"{place:.3f}"


class Anew:
    """An effect that is opened anew when it is started over, as Pedalboard does with one whose sound outlasts that."""

    def __init__(self) -> None:
        self._parameters = [Knob(1.0)]

    def reset(self) -> None:
        """Puts another parameter in the place of the one there was."""
        self._parameters = [Knob(self._parameters[0].raw_value)]

    def __call__(self, sound: np.ndarray, rate: int, buffer_size: int, reset: bool) -> np.ndarray:
        """The sound at the level."""
        if reset:
            self.reset()
        return sound * self._parameters[0].raw_value


def test_what_moves_in_an_effect_is_looked_up_after_the_effect_is_started_over() -> None:
    hosted = object.__new__(host.Hosted)
    hosted.plugin, hosted.rate, hosted.stem, hosted.scales = Anew(), 48000, "anew", {}
    hosted.scale("level")
    made = hosted.process(np.ones((2, 48000), np.float32), [{"parameter": "level", "times": [0, 1], "values": [0, 1], "raw": True}])
    assert made.shape == (2, 48000)
    assert made[0, 0] == 0 and made[0, 24000] == pytest.approx(0.5, abs=0.01) and made[0, -1] > 0.99


def test_no_note_for_soundcraft_starts_with_the_bounce() -> None:
    down, up = bytes([0x90, 60, 80]), bytes([0x80, 60, 0])
    part = notes.Played([(down, 0.0), (up, 1.0), (down, 1.0), (up, 2.0)], 2.0)
    asked = [line["params"] for line in play._requests("Distant", "a.track.json", part, 60)]
    rows = [row["params"] for row in asked if row["command"] == "midi.note_add"]
    assert [(row["start_ticks"], row["length_ticks"]) for row in rows] == [(10, 950), (960, 960)]


def test_a_length_in_seconds_is_its_beats_at_the_tempo() -> None:
    assert notes.rows("D3,A3 30s; E4 2", 60)[0][2] == "30.000000" and notes.rows("D3,A3 30s; E4 2", 60)[1][0] == "30.000000s"
    assert float(notes.rows("D3 2s", 90)[0][2]) == 3


def test_what_an_author_wrote_is_shown_without_its_escapes_and_control_characters() -> None:
    assert index._words("Bell &amp;#x0D; &amp;amp; Glass&#x10;") == "Bell & Glass"
