# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""`moody-sound inline`: a page with the kit and the track in it moves by the same numbers with no network, and only its own part is made anew."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

pytest.importorskip("numpy", reason="the commands measure with NumPy")

import numpy as np

import twin
from moody_sound import cli, mapping, media
from moody_sound import control as ct
from moody_sound.commands import inline

PAGE = """<!doctype html>
<html><head><title>Tide</title></head>
<body><main id="ball">hello</main>
<script>/* the page's own */</script>
</body></html>
"""
MAPPING = {"from": "level", "low": 0.2, "high": 0.8, "attack": 0.02, "release": 0.2, "to": [1, 1.5]}


@pytest.fixture(scope="module")
def web(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The kit as it is built for a page."""
    return twin.built(tmp_path_factory.mktemp("web"))


@pytest.fixture
def made(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A folder with a page, a track, and a kit of two small scripts."""
    kit = tmp_path / "kit"
    kit.mkdir()
    (kit / "soundmap.js").write_text("globalThis.SoundMap = '</script>';", encoding="utf-8")
    (kit / "soundmap-maps.js").write_text("SoundMap.maps = {};", encoding="utf-8")
    monkeypatch.setenv("MOODY_SOUND_WEB", str(kit))
    at = np.arange(241) / 60
    part = ct.Part({"level": 0.5 + 0.5 * np.sin(at * 4), "bass": at / 8}, {"onset": [(1.0, 1.0)], "kick": [(1.0, 1.0)], "snare": [], "hat": []})
    spectrum = ct.Spectrum(np.random.default_rng(0).random((241, 32)), 40, 16000)
    ct.write(ct.Control("</script><b>Tide", 4.0, 60.0, part, spectrum=spectrum, cues=[(2.0, "whale <!--")], stems={"voice": part}), tmp_path / "x.control.json")
    (tmp_path / "page.html").write_text(PAGE, encoding="utf-8")
    return tmp_path


def put(folder: Path, *words: str) -> str:
    """Runs the command on the page and gives the page."""
    assert cli.main(["inline", str(folder / "page.html"), *words]) == 0
    return (folder / "page.html").read_text(encoding="utf-8")


def test_run_twice_it_is_as_run_once_and_taken_out_it_is_the_page_again(made: Path) -> None:
    track = ("--control", str(made / "x.control.json"), "--audio", "score")
    once = put(made, *track)
    assert put(made, *track) == once
    assert once.count('id="soundmap-control"') == once.count('id="soundmap-audio"') == 1
    assert 'src="moody-media://score"' in once
    assert once.index("soundmap-control") < once.index("the page's own")
    assert put(made, "--remove") == PAGE


def test_nothing_in_the_track_or_the_kit_ends_its_script_early(made: Path) -> None:
    page = put(made, "--control", str(made / "x.control.json"))
    assert page.lower().count("</script>") == 3
    assert "<b>Tide" not in page and "whale <!--" not in page


def test_a_page_with_no_head_gets_it_after_its_doctype(made: Path) -> None:
    (made / "page.html").write_text("<!DOCTYPE html>\n<p>hi</p>", encoding="utf-8")
    page = put(made, "--control", str(made / "x.control.json"), "--audio", "a.mp3")
    assert page.startswith("<!DOCTYPE html>\n<!-- moody-sound")
    assert 'src="a.mp3"' in page
    assert page.endswith("<p>hi</p>")


def test_with_no_track_the_kit_goes_in_alone_and_its_own_tags_are_set_aside(made: Path, capsys: pytest.CaptureFixture[str]) -> None:
    tags = '<script src="soundmap.js"></script>\n<script defer src=\'./web/soundmap-maps.js\'></script>\n<script src="other.js"></script>'
    source = PAGE.replace("<script>", tags + "\n<script>")
    (made / "page.html").write_text(source, encoding="utf-8")
    page = put(made)
    assert "soundmap-control" not in page and "SoundMap.maps = {}" in page
    shown = re.sub(r"<!--.*?-->", "", page, flags=re.DOTALL)
    assert "soundmap.js" not in shown and "soundmap-maps.js" not in shown and 'src="other.js"' in shown
    assert put(made) == page
    assert put(made, "--remove") == source
    assert cli.main(["inline", str(made / "page.html"), "--rate", "30"]) == 1
    assert "give it with --control" in capsys.readouterr().err


def test_a_slower_track_without_its_spectrum_is_smaller_and_reads_the_same(made: Path) -> None:
    full = ct.read(made / "x.control.json")
    half = inline.slower(full, 30)
    assert len(half.mix.channels["level"]) == 121
    assert half.mix.channels["level"] == pytest.approx(full.mix.channels["level"][::2])
    large = len(put(made, "--control", str(made / "x.control.json")))
    small = put(made, "--control", str(made / "x.control.json"), "--rate", "30", "--no-spectrum", "--channels", "level")
    assert len(small) < large / 3
    assert '"spectrum"' not in small and '"bass"' not in small


def test_a_page_over_a_megabyte_is_written_and_said_to_be_too_large(made: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (made / "page.html").write_text(PAGE.replace("hello", "x" * 1_000_000), encoding="utf-8")
    assert cli.main(["inline", str(made / "page.html"), "--control", str(made / "x.control.json")]) == 1
    said = capsys.readouterr()
    assert "too large to publish; try --rate 30, --no-spectrum" in said.out + said.err


def test_the_page_moves_by_the_same_numbers_with_no_network(made: Path, web: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MOODY_SOUND_WEB", str(web))
    page = put(made, "--control", str(made / "x.control.json"), "--map", '{"swell": {"from": "voice.bass", "to": [0, 2]}}', "--looks")
    assert len(page) < inline.LIMIT
    seconds = [0.0, 0.513, 1.02, 1.9, 2.77, 3.4]
    asked = []
    with twin.chrome() as shown:
        shown.context.set_offline(True)
        shown.on("request", lambda request: asked.append(request.url))
        shown.goto((made / "page.html").as_uri())
        values = shown.evaluate(
            """async ([mapping, seconds]) => {
              const sm = await SoundMap.open();
              const out = [];
              let now = 0;
              sm.onFrame(() => { now = sm.value(mapping); });
              for (const second of seconds) { sm.draw(second); out.push(now); }
              return out;
            }""",
            [MAPPING, seconds],
        )
    assert asked == [(made / "page.html").as_uri()]
    assert values == pytest.approx(mapping.value(MAPPING, ct.read(made / "x.control.json"), seconds), abs=1e-3)


def test_a_page_with_its_sound_inside_plays_it_from_a_file_and_moves_by_it(made: Path, web: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setenv("MOODY_SOUND_WEB", str(web))
    at = np.arange(4 * 8000) / 8000
    media.write_sound(made / "tide.wav", 0.3 * np.sin(2 * np.pi * 220 * at)[None], 8000)
    page = put(made, "--control", str(made / "x.control.json"), "--audio", str(made / "tide.wav"), "--embed")
    assert "the sound" in capsys.readouterr().out
    assert 'src="data:audio/wav;base64,' in page
    (made / "tide.wav").unlink()
    asked = []
    with twin.chrome() as shown:
        shown.on("request", lambda request: asked.append(request.url))
        shown.goto((made / "page.html").as_uri())
        second, moved = shown.evaluate(
            """async () => {
              const sm = await SoundMap.open();
              const seen = new Set();
              sm.onFrame(() => seen.add(sm.value({ from: 'level' })));
              await sm.play();
              await new Promise((done) => setTimeout(done, 900));
              return [document.getElementById('soundmap-audio').currentTime, seen.size];
            }"""
        )
    assert second > 0.3 and moved > 5
    assert not [url for url in asked if not url.startswith(("data:", "blob:", (made / "page.html").as_uri()))]


def test_what_cannot_be_put_inside_is_refused_and_a_large_page_is_told_it_only_plays_here(made: Path, capsys: pytest.CaptureFixture[str]) -> None:
    page = str(made / "page.html")
    (made / "tide.aiff").write_bytes(b"FORM")
    (made / "tide.mp3").write_bytes(bytes(900_000))
    assert cli.main(["inline", page, "--embed"]) == 1
    assert cli.main(["inline", page, "--embed", "--audio", str(made / "tide.aiff")]) == 1
    assert "ffmpeg -i tide.aiff" in capsys.readouterr().err
    assert (made / "page.html").read_text(encoding="utf-8") == PAGE
    assert cli.main(["inline", page, "--embed", "--audio", str(made / "tide.mp3")]) == 0
    assert "too large to publish" in capsys.readouterr().out
