# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The produced film sounds without a plug-in: the recipes, how they are read and found, what is done to a sound, and what is measured of it.

What the recipes sound like made is `test_cinema_made.py`'s, which needs a
machine with the libraries.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import re
import tomllib
import zipfile
from collections import Counter
from pathlib import Path

import pytest

pytest.importorskip("numpy", reason="the commands measure with NumPy")

import numpy as np

from moody_sound import cli
from moody_sound.cinema import book, credits, effects, lay, make, quality, sheet, signal, sources, spaces, words
from moody_sound.cli import Wrong
from moody_sound.commands import cinema
from moody_sound.libraries import credits as kept

RATE = 48000
MOODY = Path(__file__).resolve().parents[3] / "moody"
ROOM = MOODY / "web" / "src" / "engines" / "scoreroom" / "sounds"


def tone(hertz: float, seconds: float, level: float = 0.2) -> np.ndarray:
    """A sine on both sides."""
    wave = (level * np.sin(2 * np.pi * hertz * np.arange(round(seconds * RATE)) / RATE)).astype(np.float32)
    return np.stack([wave, wave])


def recipe(**said: object) -> book.Sound:
    """A recipe of tones alone, which is made without any library."""
    base = book.sound("hit-colossus")
    layers = (
        book.Layer("front", "noise", "pink", level=words.path("0.49:-60 0.5:0 0.7:-60"), fx=(words.call("high 300"),)),
        book.Layer("body", "tone", "0:220 2:180", level=words.path("0.49:-60 0.5:0 1.5:-60")),
    )
    return dataclasses.replace(base, **{"id": "test", "layers": layers, "settings": (), "bus": (), "lands": "attack", "at": 0.5, "seconds": 2.0, "arc": None, "root": "D", "lufs": -20.0, **said})


# The recipes


def test_there_are_over_a_hundred_sounds_in_nineteen_families_and_none_of_a_name_the_score_room_has() -> None:
    sounds = book.sounds()
    assert len(sounds) == 106
    assert len(book.families()) == 19
    assert min(Counter(made.family.id for made in sounds.values()).values()) >= 4
    taken = {entry["id"] for path in ROOM.glob("*.json") if path.stem in ("hits", "motion", "beat", "beds", "color", "small") for entry in json.loads(path.read_text(encoding="utf-8"))}
    assert len(taken) > 90
    assert taken == book.elsewhere()
    assert not taken & set(sounds)
    assert len({made.name for made in sounds.values()}) == 106


@pytest.mark.parametrize("made", book.sounds().values(), ids=lambda made: made.id)
def test_a_recipe_says_all_an_agent_chooses_by_and_is_made_of_layers_that_can_be_made(made: book.Sound) -> None:
    for said in (made.line, made.when, made.instead, made.see):
        assert said.endswith((".", "?", "!")) and len(said) > 20
    assert len(made.mood) >= 2 and len(made.words) >= 3
    assert made.lands in book.LANDS
    assert 3 <= len(made.settings) <= 5
    assert len(made.layers) >= 3
    assert len({layer.name for layer in made.layers}) == len(made.layers)
    for layer in made.layers:
        for call in layer.make:
            assert call.name in effects.MAKES
        for call in layer.fx:
            assert call.name in effects.EFFECTS
        for room, _ in layer.space:
            assert room in spaces.spaces()
        if layer.source in ("play", "patch"):
            assert words.notes(layer.notes, 0, made.beats if made.bpm else 0)
        if layer.source == "patch":
            assert layer.what in book.patches()
    for setting in made.settings:
        for where in setting.moves:
            part = where.partition(".")[0]
            assert part in ("*", "bus", "decay") or setting.name in ("weight", "air", "front", "tone", "grit") or any(layer.name.startswith(part) for layer in made.layers)


@pytest.mark.parametrize("made", book.sounds().values(), ids=lambda made: made.id)
def test_what_was_measured_of_a_sound_passes_every_rule_and_is_of_the_recipe_that_is_there(made: book.Sound) -> None:
    measured = made.measured()
    assert measured, "moody-sound cinema measure --out measured.json has to be run again"
    assert quality.faults(measured, made.lands, made.loop, {**made.family.bounds, **made.bounds}) == []
    unit = 60 / made.bpm if made.bpm else 1
    if made.loop:
        assert measured["seconds"] == pytest.approx(made.seconds * unit, abs=0.01)
    else:
        assert measured["lands"] == pytest.approx(made.at, abs=0.61 if made.lands == "peak" else 0.13)


def test_a_neighbor_that_is_named_is_there() -> None:
    known = set(book.sounds()) | {entry["id"] for path in ROOM.glob("*.json") for entry in json.loads(path.read_text(encoding="utf-8")) if isinstance(entry, dict) and "id" in entry}
    for made in book.sounds().values():
        for named in re.findall(r"\b[a-z]+(?:-[a-z0-9]+)+\b", made.instead):
            head = named.split("-")[0]
            if head in {one.split("-")[0] for one in known}:
                assert named in known, f"{made.id} names {named}"


def test_every_source_may_be_used_in_a_film_that_is_sold_and_what_it_asks_is_told() -> None:
    for made in book.sounds().values():
        for source in credits.of(made):
            assert source.license in ("ours", "CC0-1.0", "MIT", "CC-BY-3.0", "CC-BY-4.0"), made.id
            assert bool(source.credit) == source.license.startswith("CC-BY")
    assert credits.needed([book.sound("braam-monolith")]) == []
    assert len(credits.needed([book.sound("piano-anchor"), book.sound("piano-clockwork")])) == 1


def test_what_a_sound_asks_for_is_kept_beside_its_file_until_another_is_written_there(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out = tmp_path / "note.wav"
    cinema._credit([book.sound("piano-anchor"), book.sound("drums-siege")], out)
    said = capsys.readouterr().out
    held = kept.of_sound(out)
    assert len(held) == 1 and "Alexander Holm" in held[0]["author"] and "Lars Muldjord" in held[0]["author"]
    assert all(line in kept.line(held[0]) and line in said for line in credits.needed([book.sound("piano-anchor"), book.sound("drums-siege")]))
    cinema._credit([book.sound("hit-gates")], out)
    assert kept.of_sound(out) == [] and "without naming anybody" in capsys.readouterr().out


def test_a_sound_of_the_score_room_is_told_as_one(capsys: pytest.CaptureFixture[str]) -> None:
    assert "impact-glass (Score Room)" in book.sound("hit-shatter").instead
    with pytest.raises(Wrong, match="impact-metal is a sound of the Score Room.*near it here: .*metal-"):
        book.sound("impact-metal")


def test_a_palette_names_sounds_there_are_and_is_found_by_its_film() -> None:
    for said in book.palettes().values():
        assert set(said["sounds"]) <= set(book.sounds())
        assert 4 <= len(said["sounds"]) <= 10
    assert book.palette("a sci-fi trailer")[0] == "scifi-trailer"
    assert book.palette("haunted house film")[0] == "horror-trailer"
    assert book.palette("perfume")[0] == "luxury"
    assert book.palette("zxqv") is None


@pytest.mark.parametrize(
    ("scene", "expected"),
    [
        ("a door opens into space", "door-airlock drone-hangar drone-orbit hit-gates metal-stairwell reverse-gasp scifi-iris"),
        ("the hull groans as the submarine sinks", "metal-leviathan drone-hangar"),
        ("she walks alone down a dark hospital corridor", "horror-below drone-hangar"),
        ("the army marches over the hill at dawn", "orchestra-march drums-vanguard"),
        ("he reads the last letter from his dead wife", "reverse-letter orchestra-elegy piano-underwater"),
        ("the monster is right behind her", "horror-behind horror-throat"),
        ("a car races past the camera at night", "whoosh-freight"),
        ("the company logo appears on white", "logo-daybreak logo-still-water"),
        ("the robot arm turns and its eyes light up", "door-servo scifi-ignition"),
        ("snow falls on a silent forest", "texture-first-snow drone-permafrost"),
        ("the king enters the throne room", "orchestra-throne"),
        ("the building explodes in slow motion", "sub-gravity hit-shatter"),
        ("a child's toy moves by itself", "horror-nursery"),
        ("the hacker breaks into the server", "scifi-archive pulse-lattice"),
        ("time is running out, the bomb ticks", "pulse-needle pulse-vein"),
        ("a heavy prison gate slams shut", "hit-gates door-portcullis metal-stairwell"),
        ("the astronaut drifts away from the station", "drone-orbit drone-nebula"),
        ("they kiss in the rain", "orchestra-wave orchestra-hearth pad-amber"),
        ("the earthquake begins", "sub-quake"),
        ("a wide shot of the mountains, we fly over them", "pad-hinterland braam-horizon"),
        ("the stone door of the tomb grinds open", "door-crypt"),
        ("the thieves open the bank vault", "door-vault"),
    ],
)
def test_a_scene_finds_the_sounds_a_director_would_want(scene: str, expected: str) -> None:
    found = [made.id for made in book.suited(scene)]
    assert set(expected.split()) <= set(found), found


def test_the_sounds_for_a_scene_are_of_several_families() -> None:
    assert max(Counter(made.family.id for made in book.suited("the company logo appears on white")).values()) == 3
    assert book.search("zxqv") == []
    with pytest.raises(Wrong, match="near it: .*braam-monolith"):
        book.sound("braam-monolit-huge-brass")


def test_the_picture_of_a_sound_has_the_range_it_was_measured_to_have() -> None:
    first, *rows = book.picture(book.sound("drone-abyss"))
    assert first == {"moves": book.sound("drone-abyss").see}
    mapping = rows[0]["mapping"]
    assert 0 <= mapping["low"] < mapping["high"] <= 1
    assert mapping["from"] == "low"


# How a recipe is read


def test_a_drawn_part_has_a_note_for_each_letter_and_holds_it_for_each_hyphen() -> None:
    played = words.notes("D2 | X..o x--- |*2", 0, 4)
    assert [note.at for note in played] == [0, 0.75, 1, 2, 2.75, 3]
    assert played[2].seconds == pytest.approx(0.96)
    assert played[0].velocity > played[1].velocity
    assert words.notes("3 D2 | X... |", 0, 4)[0].at == 8
    with pytest.raises(ValueError, match="no drawn part"):
        words.notes("D2 | X..? |", 0, 4)


def test_two_paths_in_one_effect_are_told_apart_by_a_name() -> None:
    call = words.call("throb 12 0:4 3:8 shape=1.5")
    assert call.name == "throb"
    with pytest.raises(ValueError):
        words.call("throb 0:4 3:8 0:1 2:3")


def test_a_recipe_that_is_written_wrongly_says_which_one_and_why() -> None:
    family = book.families()["hit"]
    with pytest.raises(ValueError, match="hit-x"):
        book.read('[hit-x]\nname = "X"\nmood = []\nwords = []\nsettings = {}\nlayers = [{ as = "front" }]\n', family)


def test_notes_come_out_where_they_are_written_when_the_clip_is_slowed_or_bent() -> None:
    clock = words.Clock(1.0)
    layer = book.Layer("body", "play", "x", notes="0s D3 1 f; 2s D3 1 f", make=(words.call("speed -12"),))
    starts = [start for start, *_ in sources._performed(layer, clock, 0, 0.0, np.random.default_rng(0), 4)]
    assert starts == [0, 1]
    still = dataclasses.replace(layer, make=(words.call("speed -12"), words.call("stretch seconds=9")))
    assert [start for start, *_ in sources._performed(still, clock, 0, 0.0, np.random.default_rng(0), 4)] == [0, 2]


# Making


def test_a_sound_lands_where_its_recipe_says_and_keeps_its_loudness_and_its_ceiling() -> None:
    done = make.make(recipe())
    assert done.lands == pytest.approx(0.5, abs=0.01)
    measured = quality.measure(done.sound, done.lands, "attack", False)
    assert measured["true_peak"] <= make.CEILING + 0.1
    assert measured["lufs"] == pytest.approx(-20, abs=0.3) or measured["true_peak"] == pytest.approx(make.CEILING, abs=0.1)
    assert set(done.stems) == {"front", "body"}


def test_the_same_seed_gives_the_same_sound_and_another_gives_another() -> None:
    one, again, other = (make.make(recipe(), make.Asked(seed=seed)).sound for seed in (3, 3, 4))
    assert np.array_equal(one, again)
    assert not np.array_equal(one[:, : other.shape[1]], other[:, : one.shape[1]])


def test_a_key_moves_what_has_a_pitch() -> None:
    def pitch(key: str) -> float:
        sound = make.make(recipe(layers=(book.Layer("body", "tone", 220),)), make.Asked(key=key)).sound[0, RATE // 2 : RATE]
        return float(np.argmax(np.abs(np.fft.rfft(sound * np.hanning(len(sound)))))) * RATE / len(sound)

    assert pitch("D") == pytest.approx(220, abs=3)
    assert pitch("F") == pytest.approx(220 * 2 ** (3 / 12), abs=3)
    plain, asked = (make.make(recipe(root=""), make.Asked(key=key)) for key in ("", "F"))
    assert np.array_equal(plain.sound, asked.sound) and asked.key == ""


def test_what_cannot_be_asked_for_is_refused_with_what_can() -> None:
    sound = book.sound("hit-colossus")
    with pytest.raises(Wrong, match="tone"):
        make._Knobs(sound, {"loudness": 1})
    with pytest.raises(Wrong, match="to 1"):
        make._Knobs(sound, {"tone": 3})
    with pytest.raises(Wrong, match="takes no tempo"):
        make.make(recipe(), make.Asked(tempo=120))
    with pytest.raises(Wrong, match="lands 0.50 s in"):
        make.make(recipe(), make.Asked(seconds=0.6))


def test_the_lows_are_one_and_a_loop_goes_round_without_a_step() -> None:
    drawn = np.random.default_rng(1).standard_normal((2, 6 * RATE)).astype(np.float32) * 0.1
    assert quality.widths(drawn)["sub"] > 0.4
    narrowed = quality.widths(make.centered(drawn))
    assert narrowed["sub"] < 0.01 and narrowed["low"] < 0.35 and narrowed["high"] > 0.4
    wave = tone(110.3, 10)
    loop = make.looped(wave, RATE, 6 * RATE, RATE, False)
    joined = np.concatenate([loop[:, -2400:], loop[:, :2400]], axis=1)
    assert np.abs(np.diff(joined)).max() < 1.5 * np.abs(np.diff(wave)).max()


# Laying


def test_a_sound_is_placed_by_its_landing_and_cut_softly_at_the_films_end() -> None:
    sound = tone(200, 2)
    film = lay.placed(sound, 0.5, 3.0, 4.0, False)
    assert film.shape == (2, 4 * RATE)
    assert not film[:, : int(2.49 * RATE)].any() and film[:, int(2.51 * RATE) : int(3.9 * RATE)].any()
    assert abs(float(film[0, -1])) < 1e-3
    with pytest.raises(Wrong, match="film is 4 s long"):
        lay.placed(sound, 0.0, 5.0, 4.0, False)


def test_a_bed_goes_round_until_it_is_told_to_stop() -> None:
    film = lay.placed(tone(200, 1), 0.0, 1.0, 10.0, True, 6.0)
    assert film[:, 4 * RATE : 4 * RATE + 4800].any()
    assert not film[:, : RATE - 1].any() and not film[:, 6 * RATE :].any()


def test_a_rise_that_does_not_fit_before_its_cut_is_made_shorter() -> None:
    riser = recipe(lands="end", at=1.8, layers=(book.Layer("body", "tone", "0:200 1.8:900", level=words.path("0:-40 1.8:0 1.9:-60")),))
    assert lay.made_for(riser, make.Asked(), 1.0).lands == pytest.approx(1.0, abs=0.02)
    assert lay.made_for(riser, make.Asked(), 4.0).lands == pytest.approx(1.8, abs=0.02)


def test_a_list_of_cues_is_read_with_the_films_key_and_a_wrong_row_is_named() -> None:
    cues = lay.read([{"id": "braam-monolith", "land": 2}, {"id": "hit-shatter", "land": 4, "gain": -3, "set": {"tone": 0.5}}], "F")
    assert cues[0].asked.key == "F" and cues[1].asked.key == ""
    assert cues[1].gain == -3 and cues[1].asked.settings == {"tone": 0.5}
    with pytest.raises(Wrong, match="cue 1: it takes id and land"):
        lay.read([{"id": "braam-monolith", "at": 2}])


def test_before_a_hit_that_asks_for_it_there_is_silence_and_only_a_bed_that_goes_on_comes_back() -> None:
    hit = lay.Cue("hit-colossus", 3.0, silence=0.5)

    def heard(cue: lay.Cue) -> tuple[bool, bool, bool]:
        piece = lay.hushed(tone(200, 5), cue, [hit])
        return tuple(bool(np.abs(piece[:, round(first * RATE) : round(last * RATE)]).max() > 0.01) for first, last in ((1, 2.4), (2.55, 2.98), (3, 4)))

    assert heard(hit) == (True, False, True)
    assert heard(lay.Cue("riser-ascent", 3.0)) == (True, False, False)
    assert heard(lay.Cue("braam-monolith", 1.0)) == (True, False, False)
    assert heard(lay.Cue("drone-abyss", 0.0)) == (True, False, True)
    assert heard(lay.Cue("drone-abyss", 0.0, until=3.0)) == (True, False, False)
    steps = np.abs(np.diff(lay.hushed(tone(200, 5), lay.Cue("drone-abyss", 0.0), [hit])))
    assert steps.max() < 1.3 * np.abs(np.diff(tone(200, 5))).max()
    with pytest.raises(Wrong, match="riser-ascent does not"):
        lay.read([{"id": "riser-ascent", "land": 5, "silence": 0.5}])


@pytest.fixture
def toned(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every sound made as a tone, which needs no library."""
    monkeypatch.setattr(make, "make", lambda sound, asked=None: make.Made(tone(200, 4, 0.05), 0.0, {"body": tone(200, 4, 0.05)}, "", 0.0))


@pytest.mark.parametrize(
    ("rows", "said"),
    [
        ([{"id": "drone-abyss", "land": 0}, {"id": "hit-colossus", "land": 9, "silence": 0.5}], "hit-colossus hits at 9 s, and the film is 6 s long"),
        ([{"id": "hit-colossus", "land": 1, "seed": -1}], "cue 1, hit-colossus: a seed is 0 or more"),
        ([{"id": "hit-colossus", "land": float("nan")}], "cue 1, hit-colossus: land, gain, until, and silence are plain numbers"),
        ([{"id": "pulse-needle", "land": 0, "tempo": -3}], "cue 1, pulse-needle: a tempo is 20 to 300"),
    ],
)
def test_a_list_that_cannot_be_laid_is_refused(toned: None, rows: list[dict[str, object]], said: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "cues.json").write_text(json.dumps(rows), encoding="utf-8")
    assert cli.main(["cinema", "lay", str(tmp_path / "cues.json"), "--total", "6", "--out", str(tmp_path / "x.wav")]) != 0
    assert said in capsys.readouterr().err


def test_a_take_of_a_negative_number_is_refused(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["cinema", "make", "hit-hush", "--seed", "-1", "--out", "x.wav"]) != 0
    assert "a seed is 0 or more" in capsys.readouterr().err


@pytest.mark.parametrize(("by", "asking", "free"), [("cue", {"piano-anchor", "piano-anchor-2"}, {"hit-gates"}), ("family", {"piano"}, {"hit"})])
def test_each_stem_keeps_the_credit_of_what_is_in_it(toned: None, by: str, asking: set[str], free: set[str], tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    rows = [{"id": "piano-anchor", "land": 0}, {"id": "hit-gates", "land": 1}, {"id": "piano-anchor", "land": 2}]
    (tmp_path / "cues.json").write_text(json.dumps(rows), encoding="utf-8")
    assert cli.main(["cinema", "lay", str(tmp_path / "cues.json"), "--total", "6", "--out", str(tmp_path / "x.wav"), "--stems", by]) == 0
    assert {path.stem for path in (tmp_path / "x").glob("*.wav")} == asking | free
    assert all("Alexander Holm" in kept.line(kept.of_sound(tmp_path / "x" / f"{name}.wav")[0]) for name in asking)
    assert not any(kept.of_sound(tmp_path / "x" / f"{name}.wav") for name in free)
    assert kept.of_sound(tmp_path / "x.wav") and capsys.readouterr().out.count("Alexander Holm") == 1


def bed(level: float, **said: object) -> tuple[lay.Cue, np.ndarray]:
    return lay.Cue("drone-abyss", 0.0, **said), tone(200, 12) * np.float32(signal.gain(level))


def test_a_hit_opens_the_film_by_turning_down_what_was_before_it_and_no_more_than_it_has_to() -> None:
    hit = lay.Cue("hit-colossus", 6.0, opens=9.0)

    def opened(before: float, after: float) -> tuple[float | None, lay.Piece, lay.Piece]:
        (early, low), (_, high) = bed(before, until=6.0), bed(after)
        first = lay.Piece(early, 0, low[:, : 6 * RATE].copy(), True)
        later = lay.Piece(lay.Cue("pad-first-light", 6.0), 6 * RATE, high[:, : 6 * RATE].copy(), True)
        struck = lay.Piece(hit, 6 * RATE, tone(80, 1), False)
        return lay.opened([first, struck, later], hit), first, later

    down, first, later = opened(0, 0)
    assert down == pytest.approx(9, abs=0.3)
    assert np.abs(first.sound[:, RATE : 2 * RATE]).max() == pytest.approx(signal.gain(-down) * np.abs(later.sound[:, RATE : 2 * RATE]).max(), rel=0.05)
    assert opened(-6, 0)[0] == pytest.approx(3, abs=0.3)
    assert opened(-12, 0)[0] == 0
    assert opened(20, 0)[0] == lay.OPENS
    with pytest.raises(Wrong, match="riser-ascent does not"):
        lay.read([{"id": "riser-ascent", "land": 5, "opens": 6}])


def test_a_bed_that_goes_on_behind_the_hit_is_at_its_own_level_there() -> None:
    cue, sound = bed(0)
    piece = lay.Piece(cue, 0, sound, True)
    down = lay.opened([piece], lay.Cue("hit-colossus", 6.0, opens=6.0))
    assert down == pytest.approx(6, abs=0.3)
    before, after = (float(np.abs(piece.sound[:, at * RATE : (at + 1) * RATE]).max()) for at in (2, 8))
    assert after / before == pytest.approx(signal.gain(down), rel=0.02)


def test_each_cue_has_a_part_of_its_own_and_a_family_one_of_its_sounds() -> None:
    pieces = [lay.Piece(lay.Cue(name, 0.0), 0, tone(200, 1), False) for name in ("drone-abyss", "drone-orbit", "drone-abyss")]
    assert [name for name, _ in lay._parts(pieces, RATE, np.float32(1), False)] == ["drone-abyss", "drone-orbit", "drone-abyss-2"]
    assert [name for name, _ in lay._parts(pieces, RATE, np.float32(1), True)] == ["drone"]


# Measuring


def test_a_second_stroke_is_told_and_an_echo_that_fades_is_none() -> None:
    rings = tone(200, 4) * np.exp(-np.arange(4 * RATE) / (0.3 * RATE)).astype(np.float32)
    twice = rings.copy()
    twice[:, 2 * RATE :] += 0.7 * rings[:, : 2 * RATE]
    assert quality.again(rings, 0.0) == []
    assert quality.again(twice, 0.0) == [2.0]


@pytest.mark.parametrize(
    ("sound", "kind", "loop", "fault"),
    [
        (np.stack([tone(200, 2)[0], -tone(200, 2)[0]]) + 0.2 * tone(900, 2), "start", False, "mono_loss"),
        (np.stack([tone(40, 2)[0], -tone(40, 2)[0]]) + 0.2 * tone(900, 2), "start", False, "sub_correlation"),
        (tone(300, 8), "start", True, "movement"),
        (tone(300, 8), "start", True, "partials"),
        (tone(300, 2) + 0.01, "start", False, "dc"),
        (tone(300, 2), "start", False, "end_level"),
        (tone(300, 2, 1.0), "start", False, "true_peak"),
        (tone(55, 2), "start", False, "mid_share"),
        (tone(300, 2), "attack", False, "crest"),
        (tone(8000, 2), "start", False, "brittle"),
    ],
)
def test_a_fault_is_named(sound: np.ndarray, kind: str, loop: bool, fault: str) -> None:
    measured = quality.measure(sound, 0.0, kind, loop)
    assert any(one.startswith(f"{fault} ") for one in quality.faults(measured, kind, loop))


def test_a_click_in_a_quiet_sound_is_found_and_a_struck_drum_is_none() -> None:
    clicked = tone(200, 2)
    clicked[:, RATE] += 0.4
    assert quality.measure(clicked, 0, "start", False)["clicks"] >= 1
    struck = np.random.default_rng(2).standard_normal((2, RATE)).astype(np.float32) * np.exp(-np.arange(RATE) / 4000).astype(np.float32) * 0.3
    assert quality.measure(struck, 0, "attack", False)["clicks"] == 0


def test_every_rule_says_why() -> None:
    for rule in quality.RULES:
        assert rule.why.endswith(".") and len(rule.why) > 30


def test_a_sheet_shows_the_sounds_side_by_side() -> None:
    drawn = sheet.draw([sheet.Shown("one", tone(300, 1), 0.5), sheet.Shown("two", tone(3000, 1))], 2)
    assert drawn.size == (sheet.GAP + 2 * (sheet.WIDE + sheet.GAP), sheet.GAP + sheet.HEAD + sheet.WAVE + sheet.TALL + sheet.GAP)
    assert len(set(drawn.getdata())) > 20


# The command


def test_the_command_lists_shows_and_suggests(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["cinema", "list"]) == 0
    assert capsys.readouterr().out.count("\n") > 124
    assert cli.main(["cinema", "list", "--for", "a door opens into space"]) == 0
    assert "instead" in capsys.readouterr().out
    assert cli.main(["cinema", "show", "piano-anchor"]) == 0
    shown = capsys.readouterr().out
    assert "--set tone" in shown and "Alexander Holm" in shown and '"from":' in shown
    assert cli.main(["cinema", "show", "piano-anchor", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["settings"]["tone"]["min"] == -1
    assert cli.main(["cinema", "palette", "sci-fi", "trailer"]) == 0
    assert "scifi-ignition" in capsys.readouterr().out
    assert cli.main(["cinema", "show", "nothing"]) == 1


def test_any_file_is_checked_for_faults(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    from moody_sound import media

    media.write_sound(tmp_path / "x.wav", tone(300, 2))
    assert cli.main(["cinema", "check", str(tmp_path / "x.wav"), str(tmp_path / "x.wav")]) == 0
    assert capsys.readouterr().out.count("end_level") >= 4


@pytest.mark.parametrize("does", ["check", "sheet"])
@pytest.mark.parametrize(
    ("samples", "said"),
    [(np.full((2, 1), 0.2, np.float32), "is 0.000 s long"), (np.full((2, RATE), np.nan, np.float32), "is broken")],
)
def test_a_file_that_cannot_be_measured_is_refused(does: str, samples: np.ndarray, said: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    from moody_sound import media

    media.write_sound(tmp_path / "x.wav", samples)
    out = ["--out", str(tmp_path / "x.png")] if does == "sheet" else []
    assert cli.main(["cinema", does, str(tmp_path / "x.wav"), *out]) != 0
    assert f"x.wav {said}" in capsys.readouterr().err


def test_a_landing_outside_a_file_and_a_loop_of_a_moment_are_refused(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    from moody_sound import media

    media.write_sound(tmp_path / "x.wav", tone(300, 0.2))
    for asked, said in ((["--land", "5"], "nothing lands in it"), (["--land", "nan"], "nothing lands in it"), (["--loop"], "goes round")):
        assert cli.main(["cinema", "check", str(tmp_path / "x.wav"), *asked]) != 0
        assert said in capsys.readouterr().err


# The Score Room's bank


def test_the_bank_of_the_score_room_is_what_was_made_from_its_list_and_may_be_given_to_anybody() -> None:
    """`moody/scoreroom/bank/build.py` was run after the last change of a recipe that is in it."""
    bank = tomllib.loads((MOODY / "scoreroom" / "bank" / "bank.toml").read_text(encoding="utf-8"))
    entries = json.loads((ROOM / "bank.json").read_text(encoding="utf-8"))
    assert [(entry["id"], entry["family"]) for entry in entries] == [(name, family) for family, names in bank["families"].items() for name in names]
    archive = MOODY / "web" / "engines" / "archives" / f"scoreroom-bank-{bank['version']}.zip"
    app = next(app for app in json.loads((MOODY / "catalog.json").read_text(encoding="utf-8"))["apps"] if app["id"] == "scoreroom")
    assert app["bank"] == {"version": bank["version"], "sha256": hashlib.sha256(archive.read_bytes()).hexdigest()}
    with zipfile.ZipFile(archive) as held:
        sizes = {info.filename: info.file_size for info in held.infolist()}
        notices = held.read("NOTICES.txt").decode()
    assert sizes.pop("NOTICES.txt") and sizes == {entry["recording"]["file"]: entry["recording"]["bytes"] for entry in entries}
    assert sum(sizes.values()) < 10_000_000
    for entry in entries:
        made = book.sound(entry["id"])
        of = credits.of(made)
        assert all(source.license in ("ours", "CC0-1.0", "MIT", "CC-BY-3.0", "CC-BY-4.0") and source.title in notices for source in of)
        assert entry["recording"]["credit"] == [source.credit for source in of if source.credit]
        assert (entry["name"], entry["line"], entry["see"], entry["loop"]) == (made.name, made.line, made.see, made.loop)
        assert abs(entry["measured"]["lufs"] - made.measured()["lufs"]) < 0.5 and abs(entry["measured"]["landSec"] - made.measured()["lands"]) < 0.005, f"{made.id} is not the one its recipe makes"
