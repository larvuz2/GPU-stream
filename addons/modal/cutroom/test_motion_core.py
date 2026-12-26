# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Tests of the motion engine every style runs on: cues, timing, the checks, the camera, the frames, and the render.

The engine draws with NumPy, OpenCV, and Pillow; a machine without one skips
these tests, saying which is missing, and the render test skips without
FFmpeg. Fonts fall back to the system's where the motion fonts are not
installed, which changes how text looks but not what these tests hold. Each
test works in its own folder, made the project folder (`CUTROOM_HOME`), since
every path the tools read or write must lie inside it.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
import wave
from pathlib import Path
from typing import Callable

import pytest

np = pytest.importorskip("numpy", reason="the motion engine draws with NumPy")
pytest.importorskip("cv2", reason="the motion engine draws with OpenCV")
pytest.importorskip("PIL", reason="the motion engine draws with Pillow")
check = pytest.importorskip("check")
common = pytest.importorskip("common")
spec = pytest.importorskip("motionkit.spec")
timing = pytest.importorskip("motionkit.timing")
render = pytest.importorskip("motionkit.render")
sound = pytest.importorskip("motionkit.sound")
pictures = pytest.importorskip("motionkit.pictures")
core = pytest.importorskip("motionkit.core")
camera = pytest.importorskip("motionkit.camera")
shared = pytest.importorskip("motionkit.elements")
words = pytest.importorskip("motionkit.styles.words")

MOTION = Path(__file__).resolve().parent / "scripts" / "motion.py"
TEXT = "The harbor opened at dawn. By noon the harbor was full, and the town had a new name."
needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None, reason="the sound and the render go through FFmpeg")


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A project folder of the test's own, the one the tools may read and write in."""
    monkeypatch.setenv("CUTROOM_HOME", str(tmp_path))
    monkeypatch.chdir(tmp_path)
    return tmp_path


def scene_of(elements: list[dict], **fields) -> spec.Scene:
    """A words scene over a made-up timing of `TEXT`, not raising on its problems."""
    data = {"style": "words", "elements": elements, **fields}
    return spec.Scene(data, timing.fake_timing(TEXT), strict=False)


def write_scene(folder: Path, elements: list[dict], text: str = TEXT, **fields) -> Path:
    """A scene folder on disk: its scene file and a made-up timing."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "timing.json").write_text(json.dumps(timing.fake_timing(text)), encoding="utf-8")
    data = {"style": "words", "elements": elements, **fields}
    (folder / "scene.json").write_text(json.dumps(data), encoding="utf-8")
    return folder


def tone(path: Path, seconds: float, frequency: int = 220) -> Path:
    """A sine of `seconds` as a WAV, by FFmpeg."""
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=frequency={frequency}:duration={seconds:.3f}", str(path)], check=True)
    return path


def until(condition: Callable[[], bool], seconds: float) -> bool:
    """Whether `condition` holds within `seconds`, asked every tenth of a second."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if condition():
            return True
        time.sleep(0.1)
    return condition()


def workers_of(folder: Path) -> list[int]:
    """The render workers drawing the scene in `folder`, found by their command lines."""
    found = []
    for proc in Path("/proc").iterdir():
        try:
            args = (proc / "cmdline").read_bytes().split(b"\0") if proc.name.isdigit() else []
        except OSError:
            continue
        if b"motionkit.render" in args and str(folder.resolve()).encode() in args:
            found.append(int(proc.name))
    return found


def test_a_word_cue_lands_on_the_nth_time_it_is_said_offset_by_frames():
    scene = scene_of([])
    words = scene.timing.words
    second = [w for w in words if spec.norm(w["w"]) == "harbor"][1]
    frame = spec.frame_of(second["s"], scene.fps, scene.voice_start)
    assert scene.cue({"word": "harbor", "nth": 1}) == frame
    assert scene.cue({"word": "harbor", "nth": 1, "off": -3}) == frame - 3
    assert scene.cue({"word": "Harbor,"}) < frame, "the first harbor, whatever its case and punctuation"
    assert scene.cue({"word": "new name"}) == scene.cue({"word": "new"}), "several words match in a row from the first"
    assert scene.cue("end") == scene.frames - 1
    assert scene.cue({"time": 1.0}) == spec.frame_of(1.0, scene.fps, scene.voice_start)


def test_a_cue_on_a_word_never_said_names_the_nearest_word_and_where_it_is():
    scene = scene_of([{"id": "a", "kind": "phrase", "text": "Hi", "at": {"word": "harbour"}, "until": "end"}])
    (problem,) = scene.problems
    assert problem.startswith('elements[0] (id "a").at')
    assert "harbor" in problem


def test_alignment_keeps_script_spelling_and_says_what_was_misheard():
    script = timing.tokens("The harbor opened at dawn.")
    heard = [
        {"w": "the", "s": 0.1, "e": 0.2},
        {"w": "harper", "s": 0.25, "e": 0.6},
        {"w": "opened", "s": 0.65, "e": 1.0},
        {"w": "at", "s": 1.05, "e": 1.15},
        {"w": "dawn", "s": 1.2, "e": 1.6},
    ]
    words = timing.align(script, heard)
    assert [w["w"] for w in words] == script
    assert words[1]["s"] == pytest.approx(0.25) and words[1]["e"] == pytest.approx(0.6), "the misheard word takes the time it was heard at"
    (guess,) = timing.misheard({"words": words})
    assert "harbor" in guess and "harper" in guess


def test_alignment_spreads_unheard_words_between_their_neighbors():
    script = timing.tokens("one two three four")
    heard = [{"w": "one", "s": 0.0, "e": 0.3}, {"w": "four", "s": 1.5, "e": 1.8}]
    words = timing.align(script, heard)
    assert [w["w"] for w in words] == script
    assert 0.3 <= words[1]["s"] < words[2]["s"] < 1.5
    assert timing.misheard({"words": words}), "words placed by guesswork are listed for checking"


def test_a_heard_word_stretched_back_over_a_silence_starts_where_its_sound_does():
    words = [{"w": "This", "s": 0.0, "e": 0.46}, {"w": "is", "s": 0.46, "e": 0.7}, {"w": "So", "s": 9.2, "e": 9.68}]
    timing.onto_speech(words, [(0.3, 2.7), (4.2, 9.0), (9.27, 10.88)])
    assert words[0]["s"] == pytest.approx(0.3), "the first word waits for the voice"
    assert words[1]["s"] == pytest.approx(0.46), "a word already inside the speech keeps its start"
    assert words[2]["s"] == pytest.approx(9.27)


def test_validation_reports_every_problem_at_its_path():
    scene = scene_of(
        [
            {"id": "a", "kind": "phrase", "text": "Hi", "at": "start"},
            {"id": "a", "kind": "phrase", "text": "Hi", "at": "start", "until": "end"},
            {"id": "b", "kind": "zeppelin", "at": "start", "until": "end"},
            {"id": "c", "kind": "phrase", "at": {"word": "dawn"}, "until": {"word": "harbor"}},
            {"id": "d", "kind": "phrase", "text": "Hi", "at": "start", "until": "end", "color": "#ff0000"},
        ]
    )
    text = "\n".join(scene.problems)
    assert 'elements[0] (id "a").until: missing' in text
    assert 'the id "a" is used twice' in text
    assert "elements[2] (id \"b\").kind: unknown kind 'zeppelin'" in text
    assert 'elements[3] (id "c").text: missing' in text
    assert 'elements[3] (id "c").until' in text and "not after its at" in text
    assert 'elements[4] (id "d").color' in text
    with pytest.raises(spec.SpecError) as raised:
        spec.Scene({"style": "words", "elements": [{"id": "x", "kind": "phrase", "at": "start"}]}, timing.fake_timing(TEXT))
    assert len(raised.value.problems) == 2


def test_check_finds_an_element_with_no_end(project: Path):
    folder = write_scene(project / "motion" / "demo", [{"id": "p", "kind": "phrase", "text": "The harbor", "at": "start"}])
    problems = render.check(folder)
    assert any('elements[0] (id "p").until: missing' in p for p in problems)


def test_a_scene_naming_a_file_outside_the_project_is_refused(project: Path):
    outside = project.parent / f"{project.name}-outside.wav"
    for named in ("/etc/passwd", "../../../outside.wav", str(outside)):
        folder = write_scene(project / "motion" / "demo", [], voice=named, length=2)
        problems = render.check(folder)
        assert any(p.startswith("voice:") and "outside the project folder" in p for p in problems), named
        with pytest.raises(spec.SpecError, match="outside the project folder"):
            spec.load(folder)
    (project / "motion" / "demo" / "voice.wav").write_bytes(b"")
    folder = write_scene(project / "motion" / "demo", [], voice="voice.wav", length=2)
    assert spec.load(folder).path("voice.wav") == (folder / "voice.wav").resolve()


def test_a_link_out_of_the_project_and_writes_outside_it_are_refused(project: Path):
    (project / "away").symlink_to("/etc")
    with pytest.raises(spec.OutsideProject):
        spec.confined("away/passwd")
    with pytest.raises(spec.OutsideProject):
        render.contact_sheet([np.zeros((8, 8, 3), np.uint8)], ["f0"], "/tmp/outside.jpg")
    assert spec.confined("motion/demo/stills.jpg") == project.resolve() / "motion" / "demo" / "stills.jpg"


def test_a_link_planted_where_a_file_is_written_is_refused_not_written_through(project: Path):
    outside = project.parent / f"{project.name}-kept.txt"
    outside.write_text("kept", encoding="utf-8")

    def planted(path: Path) -> Path:
        """A link at `path` to the file outside the project."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.symlink_to(outside)
        return path

    def motion(*args: str) -> subprocess.CompletedProcess[str]:
        """The motion command, run in the project folder."""
        return subprocess.run([sys.executable, str(MOTION), *args], capture_output=True, text=True)

    planted(project / "motion" / "a" / "scene.json")
    assert motion("new", "words", "--name", "a", "--force").returncode != 0
    (project / "said.json").write_text(json.dumps(timing.fake_timing(TEXT)), encoding="utf-8")
    planted(project / "motion" / "b" / "timing.json")
    assert motion("new", "words", "--name", "b", "--from", "said.json").returncode != 0
    (project / "script.txt").write_text(TEXT, encoding="utf-8")
    planted(project / "motion" / "c" / "timing.json")
    assert motion("time", "motion/c", "--script", "script.txt").returncode != 0
    folder = write_scene(project / "motion" / "d", [], length=0.2)
    planted(folder / "d.mp4")
    with pytest.raises(spec.OutsideProject):
        render.render(folder, workers=1, log=lambda line: None)
    assert outside.read_text(encoding="utf-8") == "kept"


def test_a_sound_is_a_built_in_name_or_a_file_of_the_sounds_folder_never_a_path(project: Path):
    secret = project.parent / f"{project.name}-secret.wav"
    with wave.open(str(secret), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sound.SR)
        w.writeframes(b"\x10\x00" * sound.SR)
    folder = project / "motion" / "s"
    (folder / "sfx").mkdir(parents=True)
    (folder / "sfx" / "link.wav").symlink_to(secret)
    path = os.path.relpath(secret.with_suffix(""), folder / "sfx")
    sheet = {"kind": "sheet", "w": 120, "h": 120, "screen": [0.5, 0.5], "at": "start", "until": "end"}
    named = [path, "link", "ding", "slap"]
    write_scene(folder, [{**sheet, "id": f"s{i}", "sound": name} for i, name in enumerate(named)], sounds={"folder": "sfx"}, length=2)
    problems = render.check(folder)
    for i in range(3):
        assert any(p.startswith(f'elements[{i}] (id "s{i}").sound') for p in problems), named[i]
    assert not any(p.startswith('elements[3] (id "s3")') for p in problems), "a built-in name is a sound"
    kit = sound.Kit(spec.confined(folder / "sfx"))
    assert kit.own(path) is None and kit.own("link") is None, "neither a path nor a link out of the project is read"


@needs_ffmpeg
def test_a_voice_that_is_a_playlist_of_other_files_is_refused(project: Path):
    secret = tone(project.parent / f"{project.name}-secret.wav", 2.0)
    folder = write_scene(project / "motion" / "v", [], voice="voice.m3u8", length=2)
    (folder / "voice.m3u8").write_text(f"#EXTM3U\n#EXT-X-TARGETDURATION:2\n#EXTINF:2.0,\n{secret}\n#EXT-X-ENDLIST\n", encoding="utf-8")
    assert any(p.startswith("voice:") and "plain" in p for p in render.check(folder))
    with pytest.raises(RuntimeError):
        sound.mix(spec.load(folder), folder / "mix.wav")
    with pytest.raises(spec.SpecError, match="plain"):
        timing.make_timing(folder / "voice.m3u8", "Ships came in.", log=lambda line: None)


@needs_ffmpeg
def test_the_mix_is_as_long_as_the_video_and_takes_music_named_by_a_string(project: Path):
    mixes = []
    for name, music in (("bed", "song.wav"), ("dry", None)):
        folder = write_scene(project / "motion" / name, [], length=227 / 30, music=music)
        tone(folder / "voice.wav", 6.0)
        tone(folder / "song.wav", 3.0, 880)
        scene = spec.load(folder)
        with wave.open(str(sound.mix(scene, folder / "mix.wav"))) as w:
            assert abs(w.getnframes() - scene.frames / scene.fps * sound.SR) <= sound.SR / 1000, (name, w.getnframes())
            mixes.append(w.readframes(w.getnframes()))
    assert mixes[0] != mixes[1], "music named by a string is laid under the voice"


@needs_ffmpeg
def test_music_plays_on_after_the_voice_ends(project: Path):
    folder = write_scene(project / "motion" / "tail", [], length=8, music="song.wav")
    tone(folder / "voice.wav", 3.0)
    tone(folder / "song.wav", 3.0, 880)
    with wave.open(str(sound.mix(spec.load(folder), folder / "mix.wav"))) as w:
        samples = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768
    after = samples[2 * int(4.5 * sound.SR) : 2 * int(5.5 * sound.SR)]
    assert np.sqrt(np.mean(after**2)) > 0.001, "the music is heard between the voice's end and its own fade"


@needs_ffmpeg
def test_the_encoded_sound_peaks_under_minus_one_db_with_a_beat_under_the_voice(project: Path):
    folder = write_scene(project / "motion" / "beat", [], length=8, music={"file": "beat.wav", "gain": 1})
    beat = "0.9*sin(2*PI*55*t)*exp(-8*mod(t,0.5))+0.7*(random(0)*2-1)*exp(-40*mod(t+0.25,0.5))"
    for name, wave_of, seconds in (("voice", "0.02*sin(2*PI*220*t)", 6), ("beat", beat, 8)):
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"aevalsrc='{wave_of}':s=48000:d={seconds}", folder / f"{name}.wav"], check=True)
    mixed = sound.mix(spec.load(folder), folder / "mix.wav")
    plain = folder / "plain.m4a"
    subprocess.run(["ffmpeg", "-v", "error", "-i", mixed, "-c:a", "aac", "-b:a", "192k", plain], check=True)
    assert common.true_peak(plain) > -1.0, "the encoder adds to this mix's peaks"
    peak = common.true_peak(common.encode_sound(mixed, folder / "sound.m4a"))
    assert -3.0 < peak < -1.0, f"the encoded sound peaks at {peak} dBTP"


@needs_ffmpeg
def test_a_finished_video_over_minus_one_db_has_its_sound_made_again_and_nothing_else(tmp_path: Path):
    def video(name: str, hit: float) -> Path:
        out = tmp_path / name
        heard = f"aevalsrc='{hit}*(random(0)*2-1)*exp(-t/0.02)+0.3*sin(2*PI*220*t)*min(1\\,t*20)':s=48000:d=2"
        made = ["-f", "lavfi", "-i", "color=c=navy:s=64x64:r=30:d=2", "-f", "lavfi", "-i", heard, "-c:v", "libx264", "-c:a", "aac", "-b:a", "160k"]
        subprocess.run(["ffmpeg", "-v", "error", *made, out], check=True)
        return out

    def picture(path: Path) -> bytes:
        return subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-map", "0:v", "-c", "copy", "-f", "md5", "-"], capture_output=True, check=True).stdout

    hard, soft = video("hard.mp4", 0.84), video("soft.mp4", 0.2)
    assert common.true_peak(hard) > -1.0, "a clip that opens on a hard sound is encoded over the peak"
    drawn, untouched, loud = picture(hard), soft.read_bytes(), check.loudness(hard)
    common.hold_peak(hard, "160k")
    common.hold_peak(soft, "160k")
    assert common.true_peak(hard) < -1.0
    assert check.loudness(hard) > loud - 1, "one hard sound at the start does not make the whole video quieter"
    assert picture(hard) == drawn
    assert soft.read_bytes() == untouched
    assert sorted(path.name for path in tmp_path.iterdir()) == ["hard.mp4", "soft.mp4"]


def test_a_nested_cue_on_a_word_never_said_is_a_problem_not_a_crash(project: Path):
    folder = write_scene(
        project / "motion" / "n",
        [
            {"id": "c", "kind": "counter", "to": 40, "at": "start", "end": {"word": "nope"}, "until": "end"},
            {"id": "p", "kind": "phrase", "text": "The *harbor*", "punch": True, "words": [{"at": {"word": "nope"}}], "at": "start", "until": "end"},
        ],
    )
    problems = render.check(folder)
    assert any(p.startswith('elements[0] (id "c").end') for p in problems)
    assert any(p.startswith('elements[1] (id "p").words[0].at') for p in problems)


def test_a_kind_whose_hook_fails_is_reported_at_its_element(project: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setitem(words.STYLE.kinds, "boom", shared.kind(busy=lambda el, scene: [1 / 0])(lambda ctx, el: None))
    folder = write_scene(project / "motion" / "h", [{"id": "b", "kind": "boom", "at": "start", "until": "end"}])
    assert any(p.startswith('elements[0] (id "b")') and "busy" in p and "ZeroDivisionError" in p for p in render.check(folder))


def test_check_draws_every_element_and_names_one_that_fails_once(project: Path, monkeypatch: pytest.MonkeyPatch):
    folder = write_scene(
        project / "motion" / "d",
        [
            {"id": "f", "kind": "piece", "file": "missing.png", "at": "start", "until": "end"},
            {"id": "m", "kind": "piece", "prop": "zeppelin", "at": "start", "until": "end"},
            {"id": "t", "kind": "text", "text": "Ships", "at": "start", "until": "end"},
        ],
    )
    problems = render.check(folder)
    assert len([p for p in problems if "missing.png" in p]) == 1 and any(p.startswith('elements[0] (id "f")') and "missing.png" in p for p in problems)
    assert len([p for p in problems if "zeppelin" in p]) == 1 and any(p.startswith('elements[1] (id "m")') and "zeppelin" in p for p in problems)
    named = ['elements[0] (id "f").file: missing.png is not there', '"m": the prop zeppelin is not on the board']
    monkeypatch.setattr(words.STYLE, "problems", lambda scene: named)
    problems = render.check(folder)
    assert [p for p in problems if "missing.png" in p or "zeppelin" in p] == named, "an element the style names is not reported again"


TEXT_ELEMENT = {"id": "p", "kind": "text", "text": "Ships", "at": "start", "until": "end"}
MALFORMED = [
    ({"camera": [{"at": "start", "view": {"at": [540, 960], "zoom": 0}}]}, "camera[0].view"),
    ({"camera": [{"at": "start", "punch": 0}]}, "camera[0].punch"),
    ({"camera": [{"at": "start", "punch": "big"}]}, "camera[0].punch"),
    ({"camera": [{"at": "start", "shake": "lots"}]}, "camera[0].shake"),
    ({"camera": [{"at": "start", "dur": "slow", "view": {"at": [540, 960], "zoom": 1.2}}]}, "camera[0].dur"),
    ({"drift": "lots"}, "drift"),
    ({"beats": 5}, "beats"),
    ({"size": [None, 1920]}, "size"),
    ({"size": "8000x1920"}, "size"),
    ({"fps": 1000}, "fps"),
    ({"length": float("inf")}, "length"),
    ({"elements": [{**TEXT_ELEMENT, "layer": "top"}]}, 'elements[0] (id "p").layer'),
    ({"elements": [{**TEXT_ELEMENT, "punch": "big"}]}, 'elements[0] (id "p").punch'),
    ({"elements": [{**TEXT_ELEMENT, "at": {"word": "harbor", "off": float("inf")}}]}, 'elements[0] (id "p").at.off'),
    ({"elements": [{**TEXT_ELEMENT, "at": {"frame": float("inf")}}]}, 'elements[0] (id "p").at'),
]


@pytest.mark.parametrize("fields, field", MALFORMED, ids=[field for _, field in MALFORMED])
def test_a_malformed_number_is_a_problem_at_its_field(project: Path, fields: dict, field: str):
    rest = {k: v for k, v in fields.items() if k != "elements"}
    folder = write_scene(project / "motion" / "m", fields.get("elements", []), **rest)
    problems = render.check(folder)
    assert any(p.startswith(field) for p in problems), problems


def test_the_first_worker_to_fail_ends_the_wait_at_once():
    sleeper = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    failing = subprocess.Popen([sys.executable, "-c", "raise SystemExit(3)"])
    try:
        start = time.monotonic()
        with pytest.raises(render.RenderError):
            render.wait_for([sleeper, failing], lambda: None)
        assert time.monotonic() - start < 20
    finally:
        sleeper.kill()
        sleeper.wait()


def test_workers_are_bounded_by_the_cpus_and_the_memory_a_control_group_leaves(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    gib = 2**30
    group = tmp_path / "group"
    group.mkdir()
    (group / "cpu.max").write_text("200000 100000\n", encoding="utf-8")
    (group / "memory.max").write_text(f"{4 * gib}\n", encoding="utf-8")
    (group / "memory.current").write_text(f"{gib // 2}\n", encoding="utf-8")
    monkeypatch.setattr(render, "_cgroups", lambda controller: [(group, True)])
    assert render.usable_cpus() == min(2, len(os.sched_getaffinity(0)))
    assert render.free_memory() <= 4 * gib - gib // 2
    assert render.worker_count(8, 1000, gib) == render.usable_cpus(), "asking for more than the CPUs gets the CPUs"
    assert render.worker_count(None, 1000, 2 * gib) == 1, "the memory holds one"
    assert render.worker_count(None, 1, gib) == 1, "never more than the frames"


@needs_ffmpeg
def test_a_render_ended_by_a_signal_leaves_no_workers_and_the_next_clears_what_a_killed_one_left(project: Path):
    pan = [{"at": "start", "dur": 600, "view": {"at": [540, 960], "zoom": 1.1}}]
    folder = write_scene(project / "motion" / "long", [{"id": "p", "kind": "phrase", "text": "Ships *came* in", "at": "start", "until": "end"}], length=20, camera=pan, voice=None)

    def started(exclude: set[Path]) -> Path | None:
        """The work folder of a render whose worker has drawn its first frames, other than those in `exclude`."""
        return next((p.parent for p in folder.glob(".render-*/*.count") if p.parent not in exclude), None)

    def rendering() -> subprocess.Popen[bytes]:
        """The render command in a process of its own, one worker."""
        return subprocess.Popen([sys.executable, str(MOTION), "render", str(folder), "--workers", "1"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    killed = rendering()
    try:
        assert until(lambda: started(set()) is not None, 120)
        left = started(set())
        assert workers_of(folder)
    finally:
        killed.kill()
        killed.wait()
    assert until(lambda: not workers_of(folder), 15), "a worker stops once its render is gone"
    assert left is not None and left.exists(), "a killed render runs no cleanup of its own"
    ended = rendering()
    try:
        assert until(lambda: started({left}) is not None, 120)
        assert not left.exists(), "the next render clears what a killed one left"
        ended.terminate()
        assert ended.wait(timeout=30) != 0
    finally:
        ended.kill()
        ended.wait()
    assert until(lambda: not workers_of(folder), 15)
    assert not list(folder.glob(".render-*")), "an ended render cleans up after itself"


def test_a_scene_with_a_problem_is_refused_by_render_before_anything_is_written(project: Path):
    folder = write_scene(project / "motion" / "still", [{"id": "p", "kind": "phrase", "text": "Ships", "at": "start", "until": "end"}], length=2.5)
    problems = render.check(folder)
    assert any("nothing arrives, leaves, or moves" in p for p in problems)
    before = sorted(folder.iterdir())
    for glimpse in ([], ["--glimpse"]):
        done = subprocess.run([sys.executable, str(MOTION), "render", str(folder), *glimpse], capture_output=True, text=True)
        assert done.returncode == 1, glimpse
        assert done.stdout.splitlines() == problems, "the problems, as check prints them"
        assert sorted(folder.iterdir()) == before, "nothing is written"


@needs_ffmpeg
def test_a_glimpse_of_a_frame_whose_half_is_odd_renders(project: Path):
    folder = write_scene(project / "motion" / "odd", [{"id": "p", "kind": "phrase", "text": "Ships", "at": "start", "until": "end"}], size="1080x1350", length=0.5, voice=None)
    out = render.render(folder, glimpse=True, workers=1, log=lambda line: None)
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "json", str(out)], capture_output=True, text=True, check=True)
    (video,) = [s for s in json.loads(probe.stdout)["streams"] if "width" in s]
    assert video["width"] % 2 == 0 and video["height"] % 2 == 0
    assert abs(video["width"] / video["height"] - 1080 / 1350) < 0.01


def test_ink_leaves_as_its_leave_says():
    def ink(leave: str) -> dict:
        """A circle of ink at the middle of the frame, leaving on frame 20."""
        return {"id": leave, "kind": "ink", "shape": "circle", "screen": [0.5, 0.5], "r": 200, "arrive": "none", "at": "start", "until": {"frame": 20}, "leave": leave}

    scene = scene_of([ink("fade"), ink("slide"), ink("pop")], length=2, drift=0)
    renderer = render.Renderer(scene)

    def ink_at(f: int) -> dict[str, core.Box]:
        """Each ink's box at frame `f`."""
        marks: list = []
        renderer.frame(f, marks)
        return {element_id: box for element_id, box, _ in marks}

    before, leaving = ink_at(19), ink_at(22)
    assert "fade" in leaving, "a fading ink is still there while it fades"
    assert leaving["slide"].y0 < before["slide"].y0, "a sliding ink moves up as it goes"
    assert leaving["pop"].w < before["pop"].w, "a popping ink shrinks as it goes"
    assert ink_at(28) == {}, "every one is gone once its leaving is done"


def test_a_quote_and_a_card_measure_themselves_once_not_every_frame(monkeypatch: pytest.MonkeyPatch):
    calls: dict[str, int] = {}

    def counted(module: object, name: str) -> None:
        """Count the calls of `module.name` from now on."""
        real = getattr(module, name)

        def call(*args, **kwargs):
            """The real function, counted."""
            calls[name] = calls.get(name, 0) + 1
            return real(*args, **kwargs)

        monkeypatch.setattr(module, name, call)

    quote = {"id": "q", "kind": "phrase", "text": "Nothing is lost", "quote": True, "cite": "an old saying", "at": "start", "until": "end"}
    card = {"id": "c", "kind": "card", "lines": ["The harbor"], "at": "start", "until": "end"}
    scene = scene_of([quote, card], length=3)
    renderer = render.Renderer(scene)
    renderer.frame(60)
    for name in ("word_frames", "text_box"):
        counted(words, name)
    counted(shared.Ctx, "arrival")
    for f in range(61, 81):
        renderer.frame(f)
    assert calls.get("word_frames", 0) == 0 and calls.get("text_box", 0) == 0
    assert calls["arrival"] <= 20, "the card's arrival is read once a frame, its overshoot measured once"


def test_a_camera_move_eases_from_its_start_view_to_its_end_view():
    scene = scene_of(
        [],
        camera=[
            {"at": "start", "view": {"at": [0, 0], "zoom": 1.0}},
            {"at": {"frame": 30}, "dur": 30, "view": {"at": [400, 0], "zoom": 2.0}, "ease": "smooth"},
        ],
        length=4,
        drift=0,
    )
    cam = scene.camera
    before, start, middle, end, after = (cam.at(f) for f in (10, 30, 45, 60, 90))
    assert before.cx == pytest.approx(start.cx) and before.zoom == pytest.approx(start.zoom)
    assert end.cx == pytest.approx(400) and end.zoom == pytest.approx(2.0) and after.cx == pytest.approx(400)
    assert middle.cx == pytest.approx(200, abs=1), "halfway in time is halfway in place on a smooth step"
    assert middle.zoom == pytest.approx(2**0.5, rel=0.01), "zoom moves evenly in its logarithm"
    early, late = cam.at(33).cx - start.cx, end.cx - cam.at(57).cx
    assert early < 40 and late < 40 and cam.at(33).cx < cam.at(36).cx, "a move eases in and out"


def test_a_cue_field_a_kind_declares_is_checked_at_its_path():
    counter = {"id": "n", "kind": "counter", "to": 40, "label": "ships", "at": "start", "until": "end"}
    scene = scene_of([{**counter, "label_at": {"word": "harbour"}}, {**counter, "id": "m", "label_at": "later"}])
    text = "\n".join(scene.problems)
    assert 'elements[0] (id "n").label_at' in text and "harbor" in text, "a misspelled word is named with the nearest one said"
    assert 'elements[1] (id "m").label_at' in text, "a value that is not a cue at all is reported too"
    assert scene_of([{**counter, "label_at": {"word": "dawn"}}]).problems == []


def test_a_required_field_left_blank_is_refused_at_its_path():
    scene = scene_of(
        [
            {"id": "p", "kind": "phrase", "text": "", "at": "start", "until": "end"},
            {"id": "n", "kind": "counter", "to": "  ", "at": "start", "until": "end"},
        ]
    )
    text = "\n".join(scene.problems)
    assert 'elements[0] (id "p").text: blank' in text
    assert 'elements[1] (id "n").to: blank' in text


def camera_scene(views: list[dict], until: dict | str = "end") -> spec.Scene:
    """A phrase in the middle of the world under a camera that takes `views` in turn, the breathing drift off."""
    phrase = {"id": "p", "kind": "phrase", "text": "The harbor opened at dawn", "at": "start", "until": until}
    return scene_of([phrase], camera=views, length=6, drift=0)


def test_text_a_moving_camera_carries_past_the_edge_is_not_flagged():
    pan = [{"at": "start", "view": {"at": [540, 960]}}, {"at": {"frame": 0}, "dur": 150, "view": {"at": [2500, 960]}, "ease": "smooth"}]
    scene = camera_scene(pan, until={"frame": 120})
    assert not any(scene.camera.resting(f, scene.size) for f in range(14, 120))
    assert render.checked_frame(scene, scene.elements[0]) is None
    assert render.text_problems(scene) == []


def test_text_off_the_frame_while_the_camera_rests_is_flagged():
    still = camera_scene([{"at": "start", "view": {"at": [1300, 960]}}])
    (problem,) = render.text_problems(still)
    assert '"p"' in problem and "off the frame" in problem
    settles = camera_scene([{"at": "start", "view": {"at": [540, 960]}}, {"at": {"frame": 0}, "dur": 40, "view": {"at": [1300, 960]}}])
    f = render.checked_frame(settles, settles.elements[0])
    assert f is not None and f >= 40 - 1, "the text is read once the pan has come to rest"
    (problem,) = render.text_problems(settles)
    assert '"p"' in problem and "off the frame" in problem


def test_a_later_rest_that_cuts_earlier_text_at_the_edge_is_flagged_without_drawing_every_rest(monkeypatch: pytest.MonkeyPatch):
    def panned_to(cy: int) -> spec.Scene:
        """The phrase whole at the start, then a pan down to a second subject at `cy` that rests from frame 130."""
        phrase = {"id": "p", "kind": "phrase", "text": "The harbor opened at dawn", "at": "start", "until": "end"}
        subject = {"id": "l", "kind": "label", "text": "The town", "at": {"frame": 140}, "until": "end", "place": [540, cy]}
        pan = [{"at": "start", "view": {"at": [540, 960]}}, {"at": {"frame": 100}, "dur": 30, "view": {"at": [540, cy]}}]
        return scene_of([phrase, subject], camera=pan, length=6, drift=0)

    drawn: list[int] = []
    draw = render.Renderer.frame

    def counted(self: render.Renderer, f: int, marks: list | None = None) -> np.ndarray:
        """Draw as the renderer does, noting the frame."""
        drawn.append(f)
        return draw(self, f, marks)

    monkeypatch.setattr(render.Renderer, "frame", counted)
    half = panned_to(1830)
    assert render.checked_frame(half, half.element("p")) < 100, "the phrase is first read whole, before the pan"
    (problem,) = render.text_problems(half)
    assert '"p"' in problem and "partly in view" in problem and "off the frame" in problem
    drawn.clear()
    gone = panned_to(4000)
    assert render.text_problems(gone) == [], "text the camera has left wholly out of frame is fine"
    assert len(drawn) == 2, "each text element is drawn once; the later rest is read without drawing"


def test_a_card_arriving_in_its_default_place_stays_inside_the_safe_area():
    card = {"id": "c", "kind": "card", "at": "start", "until": "end", "tag": "PART 1", "lines": ["The harbor", "that moved"], "note": "since dawn"}
    for size in ("1080x1920", "1920x1080"):
        scene = scene_of([card], size=size, length=2)
        renderer = render.Renderer(scene)
        boxes = []
        for f in range(12):
            marks: list = []
            renderer.frame(f, marks)
            box = None
            for _, b, is_text in marks:
                box = b.union(box) if is_text else box
            boxes.append(box)
            assert render.unsafe_reason(box, scene.size) is None, (size, f, box)
        assert boxes[0].w > boxes[-1].w, "it still lands with a slap"
        assert render.text_problems(scene) == []


def test_a_style_check_is_listed_with_the_rest(project: Path, monkeypatch: pytest.MonkeyPatch):
    from motionkit.styles import get_style

    folder = write_scene(project / "motion" / "demo", [{"id": "p", "kind": "phrase", "text": "The harbor", "at": "start"}])
    monkeypatch.setattr(get_style("words"), "problems", lambda scene: [f"layout: {len(scene.elements)} element on the board"])
    problems = render.check(folder)
    assert "layout: 1 element on the board" in problems
    assert any('elements[0] (id "p").until: missing' in p for p in problems), "the engine's own checks still run beside it"
    monkeypatch.setattr(get_style("words"), "problems", lambda scene: 1 / 0)
    assert any("own check failed: ZeroDivisionError" in p for p in render.check(folder))


def test_a_camera_key_aimed_at_an_element_keeps_the_world_s_own_view_rules(monkeypatch: pytest.MonkeyPatch):
    label = {"kind": "label", "text": "Hi", "at": "start", "until": "end"}
    scene = scene_of([{**label, "id": "p", "place": [300, 400]}, {**label, "id": "q", "place": "p"}])
    asked: list = []

    def view(spec_: dict) -> core.View:
        """The world's view, noting what it was asked for."""
        asked.append(spec_)
        return core.View(1.0, 2.0, 3.0)

    monkeypatch.setattr(scene.world, "view", view)
    assert scene.view_of({"at": "q", "zoom": 2.0}) == core.View(1.0, 2.0, 3.0)
    assert asked == [{"at": [300, 400], "zoom": 2.0}], "the element is followed to its place and the world reads the view"


def test_the_piece_cache_budget_covers_the_premultiplied_twin_a_laid_piece_keeps():
    piece = np.full((100, 100, 4), 200, np.uint8)
    cache = core.PieceCache(max_bytes=3 * piece.nbytes)
    canvas = np.zeros((120, 120, 3), np.float32)
    for key in ("a", "b"):
        core.composite(canvas, cache.get(key, piece.copy), 60, 60)
    assert len(cache) == 1, "two pieces and their twins are four times a piece, past a budget of three"
    assert cache.bytes <= cache.max_bytes


def test_banded_blending_gives_the_pixels_one_pass_gives_in_every_mode():
    gen = np.random.default_rng(7)
    layer = gen.integers(0, 256, (300, 90, 4), dtype=np.uint8)
    layer[70:200] = 0
    layer[..., :3] = (layer[..., :3].astype(np.uint16) * layer[..., 3:4] // 255).astype(np.uint8)
    base = gen.uniform(0, 255, (300, 90, 3)).astype(np.float32)
    for mode in ("normal", "multiply", "screen"):
        banded, whole = base.copy(), base.copy()
        core.blend_premult(banded, layer, 0.8, mode)
        core._blend_band(whole, layer, 0.8, mode)
        assert np.array_equal(banded, whole), mode


def test_a_frame_is_the_same_every_time_it_is_drawn():
    elements = [
        {"id": "p", "kind": "phrase", "text": "The *harbor* opened", "at": "start", "until": "end"},
        {"id": "s", "kind": "slam", "text": "Dawn", "at": {"word": "dawn"}, "until": "end"},
    ]
    scene = scene_of(elements)
    f = scene.cue({"word": "dawn"}) + 3
    first = render.Renderer(scene).frame(f)
    again = render.Renderer(scene_of(elements)).frame(f)
    renderer = render.Renderer(scene)
    renderer.frame(0)
    later = renderer.frame(f)
    assert first.shape == (scene.H, scene.W, 3) and first.dtype == np.uint8
    assert np.array_equal(first, again) and np.array_equal(first, later)
    assert first.std() > 5, "the frame has something drawn on it"


def test_hits_landing_together_make_one_louder_sound():
    events = [sound.SoundEvent("slap", 10), sound.SoundEvent("slap", 11), sound.SoundEvent("pop", 11), sound.SoundEvent("slap", 40)]
    merged = sound.merge(events)
    assert [(e.name, e.frame) for e in merged] == [("slap", 10), ("slap", 40)]
    assert merged[0].gain > 1.0


def test_a_picture_on_a_plain_backdrop_is_cut_out_and_a_busy_one_refused():
    img = np.full((240, 200, 3), (230, 226, 218), np.uint8)
    img[60:200, 50:150] = (40, 90, 160)
    piece = pictures.cut(img)
    assert piece.shape[0] == pytest.approx(140, abs=3) and piece.shape[1] == pytest.approx(100, abs=3)
    assert piece[piece.shape[0] // 2, piece.shape[1] // 2, 3] == 255
    for look in pictures.LOOKS:
        out = pictures.picture_piece(img, look, 120)
        assert out.shape[2] == 4 and out[..., 3].max() == 255
    busy = (np.random.default_rng(0).random((120, 120, 3)) * 255).astype(np.uint8)
    with pytest.raises(pictures.PictureError, match="not plain"):
        pictures.cut(busy)


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="the render encodes with FFmpeg")
def test_a_two_second_scene_renders_to_a_video_with_its_sound(project: Path):
    text = "Ships came in."
    folder = write_scene(
        project / "motion" / "short",
        [{"id": "p", "kind": "phrase", "text": "Ships *came* in.", "at": "start", "until": "end"}],
        text,
        tail=0.2,
    )
    said = timing.fake_timing(text)["duration"]
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=frequency=220:duration={said + 0.2:.2f}", str(folder / "voice.wav")],
        check=True,
    )
    scene = spec.load(folder)
    assert 1.2 < scene.frames / scene.fps < 2.5
    out = render.render(folder, workers=2, log=lambda line: None)
    assert out == folder.resolve() / "short.mp4"
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,nb_frames", "-of", "json", str(out)],
        capture_output=True,
        text=True,
        check=True,
    )
    streams = {s["codec_type"]: s for s in json.loads(probe.stdout)["streams"]}
    assert streams["video"]["width"] == 1080 and streams["video"]["height"] == 1920
    assert int(streams["video"]["nb_frames"]) == scene.frames
    assert "audio" in streams
    assert not list(folder.glob(".render-*")), "the workers' segments are cleaned away"


def test_new_drafts_a_whole_words_scene_from_a_timing(project: Path):
    (project / "timing.json").write_text(json.dumps(timing.fake_timing(TEXT)), encoding="utf-8")
    done = subprocess.run([sys.executable, str(MOTION), "new", "words", "--name", "harbor", "--from", "timing.json"], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    folder = project / "motion" / "harbor"
    assert (folder / "timing.json").exists()
    scene = spec.load(folder)
    assert len(scene.elements) >= 3
    assert [p for p in render.check(folder) if not p.startswith("voice:")] == [], "nothing but the voice still to record"
    again = subprocess.run([sys.executable, str(MOTION), "new", "words", "--name", "harbor", "--from", "timing.json"], capture_output=True, text=True)
    assert again.returncode != 0 and "--force" in again.stderr


def test_a_new_scene_plays_the_voice_its_timing_was_heard_from_whatever_its_name(project: Path):
    said = {**timing.fake_timing(TEXT), "voice": "narration.mp3"}
    (project / "timing.json").write_text(json.dumps(said), encoding="utf-8")
    done = subprocess.run([sys.executable, str(MOTION), "new", "words", "--name", "harbor", "--from", "timing.json"], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert json.loads((project / "motion" / "harbor" / "scene.json").read_text(encoding="utf-8"))["voice"] == "../../narration.mp3"
    folder = project / "motion" / "board"
    folder.mkdir(parents=True)
    (folder / "timing.json").write_text(json.dumps({**said, "voice": "take2.m4a"}), encoding="utf-8")
    done = subprocess.run([sys.executable, str(MOTION), "new", "board", "--name", "board"], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert json.loads((folder / "scene.json").read_text(encoding="utf-8"))["voice"] == "take2.m4a", "a skeleton takes the voice of the timing beside it"


def test_numbers_print_rounded_half_up_with_separators_sign_prefix_and_suffix():
    assert core.format_number(1234567) == "1,234,567"
    assert core.format_number(8.09, 2) == "8.09"
    assert core.format_number(1479.7, suffix="M") == "1,480M"
    assert core.format_number(12.5) == "13", "a half rounds away from zero, as a reader rounds"
    assert core.format_number(2.675, 2) == "2.68", "rounding works on the written digits, not the binary float"
    assert core.format_number(-1250.5, 1, prefix="$") == "-$1,250.5", "the sign goes before the prefix"
    assert core.format_number(-0.004, 2) == "0.00", "a value that rounds to zero carries no sign"
    assert core.format_number(1234.5, 1, separator=".", point=",") == "1.234,5"
    assert core.format_number(1234.5678, step=10) == "1,230" and core.format_number(12_345.6, step=100) == "12,300", "a step rounds to its multiples"


def test_compact_numbers_carry_into_the_next_unit_only_when_they_would_print_a_thousand():
    assert core.format_number(8_090_000_000, 1, compact=True) == "8.1B"
    assert core.format_number(999_960, 1, compact=True) == "1.0M"
    assert core.format_number(999.7, compact=True) == "1K"
    assert core.format_number(950, compact=True) == "950"


def test_a_piece_is_drawn_once_at_the_deepest_zoom_and_shrunk_half_again_per_step():
    assert camera.master_scale(0.7) == 1.0 and camera.master_scale(1.3) == 1.5 and camera.master_scale(9) == 3.0
    master = 2.0
    assert camera.rung(2.4, master) == 0, "closer than the master draws from the master"
    assert camera.rung(master / camera.LADDER, master) == 1
    assert camera.rung(master / camera.LADDER + 0.01, master) == 0, "a level is used only where it is at least as fine as the zoom"
    assert camera.rung(master / camera.LADDER**2 - 0.01, master) == 2


def test_a_point_and_an_array_of_points_reach_the_screen_alike():
    view = core.View(500.0, 300.0, 1.7)
    points = np.array([[480.25, 310.5], [0.0, 0.0], [1e4, -3.3]])
    one = [camera.to_screen(view, tuple(p), (1080, 1920), (-0.5, 7.0)) for p in points]
    assert np.array_equal(camera.to_screen(view, points, (1080, 1920), (-0.5, 7.0)), np.array(one))
    x, y = camera.to_screen(view, (view.cx, view.cy), (1080, 1920))
    assert (x, y) == (540, 960), "the view's center is the frame's"
    assert camera.to_world(view, camera.to_screen(view, (480.25, 310.5), (1080, 1920)), (1080, 1920)) == pytest.approx((480.25, 310.5))


def test_safe_margin_is_one_share_of_the_short_side_in_both_orientations():
    for size in (core.VERTICAL, core.HORIZONTAL):
        safe, m = core.safe_box(size), core.safe_margin(size)
        assert m == pytest.approx(core.SAFE_MARGIN * 1080)
        assert safe.x0 == pytest.approx(m) and size[0] - safe.x1 == pytest.approx(m)
        assert safe.y0 >= m - 1e-6 and size[1] - safe.y1 >= m - 1e-6
    assert render.unsafe_reason(core.Box(20, 400, 600, 500), core.HORIZONTAL) is not None
    assert render.unsafe_reason(core.Box(200, 400, 600, 500), core.HORIZONTAL) is None
