# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The produced film sounds made on a machine with the libraries (`install.sh`): that they come out as they were measured, land, turn, and are laid on a film.

No machine of CI has the plug-ins, so these run at the end of the workspace's image build (`install.sh test`), which
they fail.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

pytest.importorskip("numpy", reason="the commands measure with NumPy")
pytest.importorskip("pedalboard", reason="the plug-ins are hosted by Pedalboard")

import numpy as np

from moody_sound import cli, media
from moody_sound.cinema import book, credits, make, quality
from moody_sound.libraries import index, places

pytestmark = pytest.mark.skipif(not places.index().is_file(), reason="the sound libraries are not on this machine")
RATE = 48000


@pytest.mark.parametrize("name", ["braam-monolith", "hit-hush", "whoosh-blink", "piano-anchor", "logo-still-water"])
def test_a_sound_comes_out_as_it_was_measured(name: str) -> None:
    sound = book.sound(name)
    done = make.make(sound)
    measured = quality.measure(done.sound, done.lands, sound.lands, sound.loop)
    assert quality.faults(measured, sound.lands, sound.loop, {**sound.family.bounds, **sound.bounds}) == []
    kept = sound.measured()
    assert measured["lufs"] == pytest.approx(kept["lufs"], abs=1)
    assert measured["lands"] == pytest.approx(kept["lands"], abs=0.02)
    assert measured["center"] == pytest.approx(kept["center"], rel=0.15)


def test_the_same_take_is_the_same_and_another_is_another() -> None:
    sound = book.sound("whoosh-blink")
    one, again, other = (make.make(sound, make.Asked(seed=seed)).sound for seed in (0, 0, 5))
    assert np.array_equal(one, again)
    both = min(one.shape[1], other.shape[1])
    assert not np.allclose(one[:, :both], other[:, :both], atol=1e-3)


@pytest.mark.parametrize("name", ["braam-monolith", "drone-abyss", "scifi-iris", "orchestra-elegy"])
def test_a_setting_moves_a_sound_the_way_it_says(name: str) -> None:
    sound = book.sound(name)

    def center(**turned: float) -> float:
        done = make.make(sound, make.Asked(settings=turned))
        return quality.measure(done.sound, done.lands, sound.lands, sound.loop)["center"]

    assert center(tone=1) > 1.05 * center(tone=-1)


def test_every_source_has_the_license_its_library_has() -> None:
    owned = {"vsco2": "vsco", "vcsl": "vcsl", "salamander": "salamander"}
    for sound in book.sounds().values():
        for layer in sound.layers:
            if layer.source != "play" or str(layer.what).startswith("gm "):
                continue
            library = owned.get(index.instrument(str(layer.what)).library)
            if library is not None:
                assert credits.of_layer(layer).id == library, f"{sound.id}: {layer.what}"


def test_a_sound_lands_on_the_second_of_a_film_with_its_stems_and_its_control_track(tmp_path: Path) -> None:
    out = tmp_path / "hit.wav"
    assert cli.main(["cinema", "make", "hit-hush", "--out", str(out), "--land", "3", "--total", "8", "--stems", "--control"]) == 0
    film = media.read_sound(out)
    assert film.shape[1] == 8 * RATE
    assert np.abs(film[:, : int(2.0 * RATE)]).max() < 0.05 < np.abs(film[:, 3 * RATE : int(3.2 * RATE)]).max()
    track = json.loads((tmp_path / "hit.control.json").read_text(encoding="utf-8"))
    assert track["format"] == "moody.control/1"
    assert any(abs(cue["at"] - 3) < 0.05 for cue in track["cues"])
    assert len(list(tmp_path.glob("hit/*.wav"))) >= 3


def test_half_a_second_before_a_hit_is_silent_where_it_asks_for_it(tmp_path: Path) -> None:
    (tmp_path / "cues.json").write_text(json.dumps([{"id": "braam-monolith", "land": 1}, {"id": "logo-still-water", "land": 4, "silence": 0.5}]), encoding="utf-8")
    assert cli.main(["cinema", "lay", str(tmp_path / "cues.json"), "--total", "7", "--out", str(tmp_path / "film.wav"), "--control"]) == 0
    film = np.abs(media.read_sound(tmp_path / "film.wav"))
    assert film[:, int(3.55 * RATE) : int(3.98 * RATE)].max() < 1e-4 < 0.01 < film[:, int(3.3 * RATE) : int(3.5 * RATE)].max()
    assert film[:, 4 * RATE : int(4.2 * RATE)].max() > 0.02
    assert [cue["name"] for cue in json.loads((tmp_path / "film.control.json").read_text(encoding="utf-8"))["cues"]] == ["braam-monolith", "silence", "logo-still-water"]


def test_a_list_of_cues_becomes_one_track(tmp_path: Path) -> None:
    (tmp_path / "cues.json").write_text(json.dumps([{"id": "whoosh-blink", "land": 2}, {"id": "hit-hush", "land": 4, "gain": -3}]), encoding="utf-8")
    assert cli.main(["cinema", "lay", str(tmp_path / "cues.json"), "--total", "7", "--key", "F", "--out", str(tmp_path / "film.wav")]) == 0
    measured = quality.measure(media.read_sound(tmp_path / "film.wav"), 4, "start", False)
    assert measured["seconds"] == pytest.approx(7, abs=0.01)
    assert measured["true_peak"] <= -0.9


def test_a_door_opens_into_a_wider_sound_and_each_cue_has_a_stem(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    cues = [{"id": "drone-hangar", "land": 0, "until": 3.5}, {"id": "hit-gates", "land": 3, "opens": 6}, {"id": "pad-vapor", "land": 3, "until": 9}]
    (tmp_path / "cues.json").write_text(json.dumps(cues), encoding="utf-8")
    assert cli.main(["cinema", "lay", str(tmp_path / "cues.json"), "--total", "9", "--key", "D", "--out", str(tmp_path / "film.wav"), "--stems"]) == 0
    film = media.read_sound(tmp_path / "film.wav")
    assert {path.stem for path in (tmp_path / "film").glob("*.wav")} == {"drone-hangar", "hit-gates", "pad-vapor"}
    assert np.abs(sum(media.read_sound(path) for path in (tmp_path / "film").glob("*.wav")) - film).max() < 0.05, "the stems add up to the film but for its limiter"
    before, after = (20 * np.log10(np.sqrt(np.square(film[:, int(at * RATE) : int((at + 1.5) * RATE)]).mean())) for at in (1.2, 5.5))
    assert after - before > 4, "what follows the hit stands over what was before it"
    capsys.readouterr()
    assert cli.main(["cinema", "check", str(tmp_path / "film.wav"), str(tmp_path / "film" / "hit-gates.wav")]) in (0, 1)
    assert capsys.readouterr().out.count(", lufs ") == 2
