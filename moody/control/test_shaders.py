# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A shader checked against the shaders skill's library, shown live, and rendered to the library, free.

The shaders are written here against the real skill (`moody/skills/shaders`),
compiled by this machine's glslang and drawn by its Mesa, and the wiring runs
on the fakes of `test_api.py`: the tools called by the scripted model, the
files kept in the fake store.
"""

from __future__ import annotations

import ctypes.util
import json
import re
import shutil
import math
import pickle
import struct
import subprocess
import threading
import time
import wave
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

import pytest

import shader_inputs
import shaders
from agent import SPECS
from agent_base import ARTIFACT_MARK
from definitions import read_skills, skills_directory, skills_for
from test_api import CATALOG, TOOL_NAMES, unmerged, events, handed, kinds, message, new_project, reply, say, studio, tool_charges, tool_results, use

# The backend a test runs on, which pytest finds by name in this module
__all__ = ["studio"]

# A test that compiles a shader, and one that draws it too
compiles = pytest.mark.skipif(shutil.which("glslangValidator") is None, reason="glslang, which compiles a shader, is not installed here")
draws = pytest.mark.skipif(
    shutil.which("glslangValidator") is None or shutil.which("ffmpeg") is None
    or not ctypes.util.find_library("EGL") or not ctypes.util.find_library("GLESv2"),
    reason="glslang, ffmpeg, or Mesa's EGL and OpenGL ES, which render a shader, are not installed here",
)

# Rings of the library's noise: a shader that calls `fbm` and `cosinePalette` by name and pastes neither
RINGS = """// Rings of noise
#define SPEED 0.5

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 uv = (2.0 * fragCoord - iResolution.xy) / iResolution.y;
    float n = fbm(uv * 3.0 + iTime * SPEED, 5);
    vec3 color = cosinePalette(n + length(uv), vec3(0.5), vec3(0.5), vec3(1.0), vec3(0.0, 0.33, 0.67));
    fragColor = vec4(color, 1.0);
}
"""
# Brightness that climbs with time and never comes round: a clip of it jumps where it loops unless it is crossfaded
RAMP = """void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    fragColor = vec4(vec3(0.1 + 0.2 * iTime), 1.0);
}
"""
# A pass that adds a fiftieth to its own last frame each time it runs: how many times it ran, read off its red
COUNTER = """void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    fragColor = texelFetch(iChannel0, ivec2(fragCoord), 0) + vec4(0.02, 0.0, 0.0, 0.0);
}
"""
# The image of a shader with passes: the counter's red, the bake's green, and the fixed-step pass's blue, as gray
SHOWN = """void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 uv = fragCoord / iResolution.xy;
    fragColor = vec4(texture(iChannel0, uv).r, texture(iChannel1, uv).r, texture(iChannel2, uv).r, 1.0);
}
"""
# The image of a picture: the library file on iChannel0, filling the frame
PICTURE = """void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    fragColor = vec4(texture(iChannel0, fragCoord / iResolution.xy).rgb, 1.0);
}
"""
# Gray that follows the sound's loudness and the spectrum texture's lowest band
LOUD = """void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float low = texture(iChannel0, vec2(0.01, 0.25)).r;
    fragColor = vec4(vec3(iLevel), 1.0) * 0.5 + vec4(vec3(low), 1.0) * 0.5;
}
"""


def png_size(data: bytes) -> tuple[int, int]:
    """A PNG's width and height, from its header."""
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    return struct.unpack(">II", data[16:24])


def passes_piece() -> dict:
    """A shader of three passes as the model writes it: a counter reading itself, a bake run five times, a fixed-step pass."""
    return {
        "source": SHOWN,
        "passes": [
            {"name": "A", "source": COUNTER, "channels": {"iChannel0": {"pass": "A"}}},
            {"name": "B", "source": COUNTER, "run": "once", "steps": 5, "size": [8, 8], "channels": {"iChannel0": {"pass": "B"}}},
            {"name": "C", "source": COUNTER, "step": 0.1, "steps": 4, "size": [8, 8], "format": "f16", "channels": {"iChannel0": {"pass": "C"}}},
        ],
        "channels": {"iChannel0": {"pass": "A"}, "iChannel1": {"pass": "B"}, "iChannel2": {"pass": "C", "filter": "nearest"}},
    }


def still_pixel(rendered: shaders.Rendered, tmp_path: Path) -> tuple[int, int, int]:
    """The red, green, and blue of the middle of a rendered still."""
    (tmp_path / "still.png").write_bytes(rendered.data)
    raw = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(tmp_path / "still.png"), "-vf", "scale=1:1:flags=neighbor",
                          "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    return raw[0], raw[1], raw[2]


def pulses(seconds: float, every: float) -> bytes:
    """A WAV of silence with a loud low thump every `every` seconds, at the analysis's own rate."""
    rate = shader_inputs.SAMPLE_RATE
    samples = []
    for index in range(int(seconds * rate)):
        since = (index / rate) % every
        samples.append(int(28000 * math.sin(2 * math.pi * 80 * index / rate) * math.exp(-since * 12)) if since < 0.25 else 0)
    out = BytesIO()
    with wave.open(out, "wb") as made:
        made.setnchannels(1)
        made.setsampwidth(2)
        made.setframerate(rate)
        made.writeframes(struct.pack(f"<{len(samples)}h", *samples))
    return out.getvalue()


def ffprobe(data: bytes, tmp_path: Path) -> dict:
    """What ffprobe says of a clip's streams and length."""
    (tmp_path / "probe.mp4").write_bytes(data)
    said = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name,width,height,nb_frames:format=duration",
                           "-of", "json", str(tmp_path / "probe.mp4")], capture_output=True, check=True, text=True).stdout
    return json.loads(said)


def gray_levels(clip: bytes, tmp_path: Path) -> list[float]:
    """The mean gray level of every frame of a clip, in order, as ffmpeg decodes it."""
    (tmp_path / "clip.mp4").write_bytes(clip)
    raw = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(tmp_path / "clip.mp4"), "-vf", "scale=8:8",
                          "-pix_fmt", "gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    return [sum(raw[index : index + 64]) / 64 for index in range(0, len(raw), 64)]


@compiles
def test_a_shader_that_calls_the_library_by_name_is_bundled_with_what_it_calls_and_what_those_call():
    checked = shaders.check(RINGS)
    assert {"fbm", "cosinePalette", "gradientNoise", "hash12"} <= set(checked.functions), "fbm's own dependencies come along"
    assert re.search(r"^float fbm\(vec2 p, int octaves\)", checked.bundled, re.M) and checked.bundled.rstrip().endswith("}")
    assert checked.bundled.index("float fbm(") < checked.bundled.index("void mainImage("), "the library is declared before the shader"
    assert checked.bundled.startswith("// Rings of noise\n#define SPEED 0.5"), "the shader's own defines stay on top, where the library sees them"
    assert shaders.check(checked.bundled).bundled == checked.bundled, "a bundle is complete: checking it again adds nothing"
    assert shaders.check("void mainImage(out vec4 c, in vec2 p) { c = vec4(1.0); }\n").functions == (), "a shader that calls nothing is itself"


@compiles
def test_every_name_a_global_declaration_of_the_shader_declares_is_its_own_and_brings_in_no_library_function():
    shared = RINGS.replace("void mainImage(", "float scan, gain, rho;\n\nvoid mainImage(").replace(
        "fragColor = vec4(color, 1.0);", "scan = n;\n    gain = 0.5;\n    rho = scan * gain;\n    fragColor = vec4(color * rho, 1.0);")
    checked = shaders.check(shared)
    assert "gain" not in checked.functions and not re.search(r"^float gain\(", checked.bundled, re.M), "a global named gain is the shader's own"


@compiles
def test_a_broken_shader_is_answered_with_each_problem_on_the_line_of_its_own_source():
    misspelled = RINGS.replace("fragColor = vec4(color, 1.0);", "fragColor = vec4(colour, 1.0);")
    with pytest.raises(shaders.Broken) as broken:
        shaders.check(misspelled)
    assert broken.value.problems == ["Line 8: 'colour' : undeclared identifier"], "the line is the source's, past the library inlined above it"

    hashed = RINGS.replace("float n = fbm(uv * 3.0 + iTime * SPEED, 5);", "float n = fract(sin(dot(uv, vec2(12.9898, 78.233))) * 43758.5453);")
    with pytest.raises(shaders.Broken) as broken:
        shaders.check(hashed)
    assert broken.value.problems[0].startswith("Line 6: sine hash"), "a rule of the skill's linter is placed too"

    shadowing = "float hash12(vec2 p) { return 0.0; }\n" + RINGS.replace("// Rings of noise\n", "")
    with pytest.raises(shaders.Broken) as broken:
        shaders.check(shadowing)
    assert broken.value.problems[0].startswith("In the library's "), "a problem inside the library names the function it surfaced in"

    for empty in ("", "  \n"):
        with pytest.raises(shaders.Broken, match="empty"):
            shaders.check(empty)
    with pytest.raises(shaders.Broken, match="KB"):
        shaders.check("//" + "x" * shaders.SOURCE_BYTES)


@compiles
def test_the_player_page_carries_the_shader_and_asks_nothing_of_the_network():
    checked = shaders.check(RINGS.replace("// Rings of noise", "// </script><script>alert(1)</script>"))
    page = shaders.player_page(checked, "Rings & <noise>", b"\xff\xd8poster")
    assert shaders.published_shader(page) == checked.bundled, "the page keeps the shader whole, as data"
    assert page.count("</script>") == 2 and "alert(1)</script>" not in page, "nothing in the shader closes its element"
    assert "<title>Rings &amp; &lt;noise&gt;</title>" in page and "data:image/jpeg;base64," in page
    assert "default-src 'none'" in page
    code = shaders.CONFIG_ELEMENT.sub("", page)
    assert not re.search(r"https?:|//[a-z]", re.sub(r"<!--.*?-->", "", code, flags=re.S)), "no address outside the shader's own comments"
    assert not re.search(r"\b(fetch|XMLHttpRequest|WebSocket|EventSource|import|sendBeacon|RTCPeerConnection)\b", code)
    assert not re.search(r"""\b(src|href)\s*=\s*["'](?!data:)""", code), "nothing on the page loads from anywhere"
    assert shaders.published_shader("<p>A page, not a shader.</p>") is None


def test_a_render_is_refused_out_of_bounds_before_anything_is_drawn(monkeypatch):
    def never(*_: object) -> None:
        raise AssertionError("nothing is drawn for a render out of bounds")

    monkeypatch.setattr(shaders, "Raster", never)
    checked = shaders.Checked(source=RAMP, bundled=RAMP, functions=(), warnings=())
    for width, height in ((4096, 720), (1280, 8), (1920, 1920)):
        with pytest.raises(shaders.Broken, match="pixels"):
            shaders.render_still(checked, 0.0, width, height)
    for seconds, fps in ((shaders.CLIP_SECONDS[1] + 1, 30), (0.1, 30), (4.0, 240)):
        with pytest.raises(shaders.Broken):
            shaders.render_clip(checked, 0.0, seconds, fps, 640, 360, False)
    with pytest.raises(shaders.Broken, match="at is a time"):
        shaders.render_still(checked, -1.0, 640, 360)
    assert shaders.sized(1281, 721) == (1280, 720), "a clip's sides are even, as H.264 takes them"
    schema = SPECS["shader_render"]["input_schema"]["properties"]
    assert (schema["seconds"]["maximum"], schema["fps"]["maximum"], schema["width"]["maximum"]) == (
        shaders.CLIP_SECONDS[1], shaders.CLIP_RATES[1], shaders.SIDE_PIXELS[1]), "the model is told the bounds the render holds"


def test_a_clip_is_planned_as_parts_split_across_renderers_with_each_crossfade_drawn_from_both_sides():
    plain = shaders.Checked(source=RAMP, bundled=RAMP, functions=(), warnings=())
    stateful = shaders.Checked(source=RAMP, bundled=RAMP, functions=(), warnings=(),
                               passes=(shaders.Pass("A", COUNTER, COUNTER, (None,) * 4),))
    looped = shaders.plan([shaders.Shot(plain, shaders.Inputs(), 0.0, 4.0)], 64, 64, 30, True, 0.5, 4)
    assert looped.frames == 120 and looped.order[0][0] == "fade", "a looping clip opens on its end fading into its start"
    tail = looped.segments[looped.order[0][1][0]]
    assert tail.cuts[0] == 120, "the fade's outgoing half is drawn past the clip's end"
    bodies = [step for step in looped.order if step[0] == "part"]
    assert len(bodies) == 4, "a scene without passes is split across the renderers"
    assert sum(looped.segments[step[1]].cuts[-1] - looped.segments[step[1]].cuts[0] for step in bodies) + looped.order[0][3] == 120

    timeline = shaders.plan([shaders.Shot(stateful, shaders.Inputs(), 2.0, 2.0), shaders.Shot(plain, shaders.Inputs(), 0.0, 2.0, fade=False),
                             shaders.Shot(plain, shaders.Inputs(), 0.0, 2.0)], 64, 64, 30, False, 0.5, 4)
    first = [one for one in timeline.segments if one.scene == 0]
    assert len(first) == 1 and first[0].begin == 0 and first[0].cuts[0] == 60, "a scene with passes is simulated from its first frame"
    fades = [step for step in timeline.order if step[0] == "fade"]
    assert timeline.frames == 180 and len(fades) == 1 and fades[0][3] == 15, "a cut joins its scene with no fade"


@draws
def test_a_looping_clip_runs_on_from_its_last_frame_into_its_first(tmp_path):
    checked = shaders.check(RAMP)
    plain = gray_levels(shaders.render_clip(checked, 0.0, 2.0, 10, 64, 64, False).data, tmp_path)
    looped = gray_levels(shaders.render_clip(checked, 0.0, 2.0, 10, 64, 64, True).data, tmp_path)
    step = max(abs(b - a) for a, b in zip(plain, plain[1:]))
    assert len(plain) == len(looped) == 20
    assert abs(plain[0] - plain[-1]) > 5 * step, "the clip as drawn jumps where it comes round"
    assert abs(looped[-1] - looped[0]) <= 2 * step, "looped, its last frame runs on into its first"


@compiles
def test_a_shader_with_passes_is_checked_pass_by_pass_and_read_back_from_its_page_whole():
    checked = shaders.check(**passes_piece())
    assert [one.name for one in checked.passes] == ["A", "B", "C"] and checked.stateful
    assert checked.passes[1].once and checked.passes[1].size == (8, 8) and checked.passes[2].step == 0.1
    assert checked.channels[0].filter == "nearest" and checked.passes[2].format == "f16", "an f32 pass is read nearest unless asked"
    page = shaders.player_page(checked, "Counters")
    again = shaders.check(**shaders.published_piece(page))
    assert again.described() == checked.described(), "the page keeps every pass, channel, and setting"
    config = shaders.published_config(page)
    assert config["layout"] == shaders.layout(checked, {}) and config["mainBuffer"] in shaders.tools().MAIN_BUFFER

    broken = passes_piece()
    broken["passes"][0]["source"] = COUNTER.replace("vec4(0.02", "vec4(colour")
    with pytest.raises(shaders.Broken) as said:
        shaders.check(**broken)
    assert said.value.problems == ["Pass A, line 2: 'colour' : undeclared identifier"], said.value.problems
    with pytest.raises(shaders.Broken) as said:
        shaders.check(SHOWN, common="float shared() { return colour; }\n", passes=passes_piece()["passes"])
    assert any(problem.startswith("Common, line 1:") for problem in said.value.problems), said.value.problems
    for wrong, words in (({"iChannel0": {"pass": "Z"}}, "not one of the passes"), ({"iChannel0": {"sound": True}}, "has none"),
                         ({"iChannel0": {"pass": "A", "tag": "@x"}}, "reads one thing"), ({"iChannel9": {"pass": "A"}}, "iChannel0 to iChannel3")):
        with pytest.raises(shaders.Broken, match=words):
            shaders.check(SHOWN, passes=passes_piece()["passes"], channels=wrong)
    with pytest.raises(shaders.Broken, match="its own last step"):
        shaders.check(SHOWN, passes=[{"name": "A", "source": COUNTER, "channels": {"iChannel0": {"pass": "A", "previous": True}}}])
    with pytest.raises(shaders.Broken, match="steps is 1 to"):
        shaders.check(SHOWN, passes=[{"name": "A", "source": COUNTER, "steps": shaders.MOST_STEPS + 1}])


@draws
def test_a_feedback_pass_runs_from_the_first_frame_a_bake_once_and_a_fixed_step_pass_on_its_own_clock(tmp_path):
    checked = shaders.check(**passes_piece())
    opening = still_pixel(shaders.render_still(checked, 0.0, 32, 32), tmp_path)
    later = still_pixel(shaders.render_still(checked, 1.0, 32, 32), tmp_path)
    assert abs(opening[0] - 0.02 * 255) <= 2, "the first frame's feedback has run once, from a cleared target"
    assert abs(later[0] - 31 * 0.02 * 255) <= 3, "a still a second in is simulated through every frame before it"
    assert abs(opening[1] - 0.1 * 255) <= 2 and abs(later[1] - 0.1 * 255) <= 2, "the bake ran its five iterations once"
    assert abs(opening[2] - 0.02 * 255) <= 2 and abs(later[2] - 11 * 0.02 * 255) <= 3, "the fixed-step pass ran once a tenth of a second"


@draws
def test_a_picture_is_read_bottom_row_first_as_the_page_uploads_it(tmp_path):
    made = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-f", "lavfi", "-i", "color=red:size=16x8,format=rgb24", "-f", "lavfi",
                           "-i", "color=blue:size=16x8,format=rgb24", "-filter_complex", "[0][1]vstack", "-frames:v", "1", "-f", "image2pipe",
                           "-c:v", "png", "-"], capture_output=True, check=True).stdout
    checked = shaders.check(PICTURE, channels={"iChannel0": {"tag": "@photo", "filter": "nearest"}})
    assert checked.tags == ("@photo",)
    inputs = shaders.read_inputs(checked, {"@photo": ("picture", made)}, None)
    rendered = shaders.render_still(checked, 0.0, 16, 16, inputs)
    (tmp_path / "picture.png").write_bytes(rendered.data)
    raw = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(tmp_path / "picture.png"), "-pix_fmt", "rgb24", "-f", "rawvideo",
                          "-"], capture_output=True, check=True).stdout
    top, bottom = raw[: 3], raw[-3:]
    assert top[0] > 200 > top[2] and bottom[2] > 200 > bottom[0], "the picture's top is the frame's top"
    with pytest.raises(shaders.Broken, match="no picture or video"):
        shaders.read_inputs(checked, {}, None)


def test_a_sound_is_read_into_frames_whose_levels_rise_on_its_beats():
    rate = shader_inputs.SAMPLE_RATE
    raw = pulses(2.0, 0.5)
    count = (len(raw) - 44) // 2
    samples = list(struct.unpack(f"<{count}h", raw[44:]))
    analysis = shader_inputs.analyze(samples, len(samples) / rate)
    assert analysis.period == 2.0 and analysis.count == 2 * shader_inputs.ANALYSIS_RATE
    assert len(analysis.texture(0.3)) == 2 * shader_inputs.TEXTURE_WIDTH
    onsets = [analysis.values(t)["iBeat"] for t in (0.02, 0.52, 1.02, 1.52)]
    quiet = [analysis.values(t)["iBeat"] for t in (0.4, 0.9, 1.4, 1.9)]
    assert min(onsets) > 0.5 > max(quiet), (onsets, quiet)
    assert analysis.values(0.05)["iBass"] > analysis.values(0.45)["iBass"], "the bass falls as a thump fades"
    assert analysis.values(2.25) == analysis.values(0.25), "the analysis loops at its period"
    assert shader_inputs.stretched(bytes([0, 255]), 5) == bytes([0, 64, 128, 191, 255]), "stretching rounds half up, as the page does"


@draws
def test_a_clip_carries_its_sound_trimmed_to_its_length_and_moves_with_its_levels(tmp_path):
    sound = pulses(1.0, 0.5)
    checked = shaders.check(LOUD, channels={"iChannel0": {"sound": True}}, sound="@thump")
    inputs = shaders.read_inputs(checked, {}, sound)
    clip = shaders.render_clip(checked, 0.0, 2.5, 10, 32, 32, False, inputs)
    facts = ffprobe(clip.data, tmp_path)
    kinds = {stream["codec_type"]: stream for stream in facts["streams"]}
    assert set(kinds) == {"video", "audio"} and kinds["audio"]["codec_name"] == "aac"
    assert abs(float(facts["format"]["duration"]) - 2.5) < 0.1, "the one-second sound loops under the whole clip and ends with it"
    levels = gray_levels(clip.data, tmp_path)
    assert max(levels) - min(levels) > 40, "the picture moves with the sound"
    assert levels[0] > levels[3] and levels[5] > levels[3], "it is loud on each thump, at 0 and half a second"


# The most a container with no network hands back at once: past it, Modal goes through storage on the internet
MODAL_INLINE_BYTES = 2 * 1024 * 1024


def test_a_detailed_segment_leaves_its_renderer_in_pieces_modal_carries_without_the_internet(monkeypatch):
    import app

    parts = (b"a" * (3 * shaders.PIECE_BYTES + 7), b"", b"b" * shaders.PIECE_BYTES)
    drawn = [shaders.Drawn(parts, (1.0, 2.0, 3.0), 0.25), shaders.Drawn((b"",), (4.0,), 0.5)]

    def remote_gen(number):
        for piece in shaders.sent(drawn[number]):
            assert len(pickle.dumps(piece)) < MODAL_INLINE_BYTES
            yield piece

    monkeypatch.setattr(app, "shader_segment", SimpleNamespace(remote_gen=remote_gen))
    assert app.ModalJobs().shader_segments([0, 1]) == drawn, "each segment arrives whole, in order, its empty parts too"


def test_a_segment_that_fails_fails_the_clip_without_waiting_for_the_others(monkeypatch):
    import app

    others = threading.Event()

    def remote_gen(number):
        if number == 0:
            raise shaders.Broken(["it does not draw"])
        others.wait(30)
        yield from shaders.sent(shaders.Drawn((b"",), (0.0,), 0.0))

    monkeypatch.setattr(app, "shader_segment", SimpleNamespace(remote_gen=remote_gen))
    began = time.monotonic()
    try:
        with pytest.raises(shaders.Broken, match="does not draw"):
            app.ModalJobs().shader_segments([0, 1])
        assert time.monotonic() - began < 15, "the other renderer is still drawing"
    finally:
        others.set()


@draws
def test_scenes_join_by_crossfade_or_cut_into_one_clip_and_a_black_opening_is_said(tmp_path):
    dark = shaders.check("void mainImage(out vec4 c, in vec2 p) { c = vec4(0.0, 0.0, 0.0, 1.0); }\n")
    light = shaders.check("void mainImage(out vec4 c, in vec2 p) { c = vec4(1.0); }\n")
    shots = [shaders.Shot(dark, shaders.Inputs(), 0.0, 1.0), shaders.Shot(light, shaders.Inputs(), 0.0, 1.0),
             shaders.Shot(dark, shaders.Inputs(), 0.0, 1.0, fade=False)]
    clip = shaders.render_scenes(shots, 10, 32, 32, fade_seconds=0.4)
    levels = gray_levels(clip.data, tmp_path)
    assert len(levels) == 30 and clip.opens_black, "the clip is as long as its scenes and says it opens black"
    assert any(60 < level < 200 for level in levels[10:14]), "the second scene fades in over its first frames"
    assert levels[19] > 200 and levels[20] < 30, "the third cuts in"
    with pytest.raises(shaders.Broken, match="one scene"):
        shaders.render_scenes(shots, 10, 32, 32, loop=True)


@draws
def test_the_agent_checks_shows_and_renders_a_shader_into_the_library_for_free(studio):
    client, model, store = studio.client, studio.model, studio.store
    film = new_project(client, asks=True)
    broken = use("shader_check", source=RINGS.replace("color, 1.0", "colour, 1.0"))
    shown = use("shader_check", source=RINGS, show=True, title="Rings of noise")
    still = use("shader_render", name="rings-of-noise", width=320, height=180, at=1.5,
                save_to={"section": "Shaders", "name": "Rings still", "tag": "@rings-still"})
    clip = use("shader_render", name="rings-of-noise", kind="clip", seconds=1, fps=12, width=160, height=90, loop=True,
               save_to={"section": "Shaders", "name": "Rings loop", "tag": "@rings-loop"})
    neither = use("shader_render", save_to={"tag": "@rings-still"})
    page = use("artifact", title="Notes", html="<p>Notes</p>")
    not_a_shader = use("shader_render", name="notes", save_to={"tag": "@rings-still"})
    model.script(reply(broken), reply(shown), reply(still, clip), reply(neither, page), reply(not_a_shader), reply(say("Done.")))
    assert message(client, film["id"], "Glass rings of noise, as a loop").status_code == 202
    assert "approval" not in kinds(client, film["id"]), "it spends nothing, so it asks no one"

    failed = tool_results(model.requests[1])[broken["id"]]
    assert failed["is_error"] and "Line 8: 'colour' : undeclared identifier" in failed["content"]

    told = handed(tool_results(model.requests[2])[shown["id"]]["content"])
    assert [kind for kind, _ in told] == ["text", "picture", "text"], "showing hands the model the first frame"
    answer = json.loads(told[2][1])
    assert answer["shown"] == "Rings of noise" and answer["name"] == "rings-of-noise" and "fbm" in answer["library"]
    published = next(e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "artifact")
    assert published["name"] == "rings-of-noise"
    entry = next(row for row in store.tables["assets"].values() if row["tag"] == "@rings-of-noise")
    assert entry["metadata"][ARTIFACT_MARK] and shaders.published_shader(store.files[entry["media"][0]["path"]][0].decode())

    results = tool_results(model.requests[3])
    picture = store.files[next(row for row in store.tables["assets"].values() if row["tag"] == "@rings-still")["media"][0]["path"]][0]
    assert png_size(picture) == (320, 180) and [kind for kind, _ in handed(results[still["id"]]["content"])] == ["text", "picture", "text"]
    (video,) = next(row for row in store.tables["assets"].values() if row["tag"] == "@rings-loop")["media"]
    assert (video["kind"], video["seconds"]) == ("video", 1.0) and video.get("thumb"), "a clip has its tile, drawn from its opening"
    assert json.loads(handed(results[clip["id"]]["content"])[2][1])["seconds_per_frame"] >= 0, "a frame this small can round to no time"

    refused = {**tool_results(model.requests[4]), **tool_results(model.requests[5])}
    for call, said in ((neither, "by name"), (not_a_shader, "not a shown shader")):
        assert refused[call["id"]]["is_error"] and said in refused[call["id"]]["content"], refused[call["id"]]["content"]
    assert not tool_charges(studio), "no tool call was charged"
    started = [e["data"]["title"] for e in events(client, film["id"])["events"] if e["kind"] == "tool_start" and e["data"]["tool"].startswith("shader")]
    assert started[:4] == ["Checking the shader", "Running Rings of noise", "Rendering rings-of-noise as a still", "Rendering rings-of-noise as a clip"]


@draws
def test_the_agent_shows_and_renders_passes_a_picture_and_a_sound_read_from_the_projects_own_library_alone(studio, tmp_path):
    client, model, store, sessions = studio.client, studio.model, studio.store, studio.sessions
    film, other = new_project(client, asks=True), new_project(client, name="Other")
    picture = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-f", "lavfi", "-i", "color=orange:size=16x16", "-frames:v", "1",
                              "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True, check=True).stdout
    for project_id, tag, data, content_type, filename in ((film["id"], "@photo", picture, "image/png", "photo.png"),
                                                          (film["id"], "@thump", pulses(1.0, 0.5), "audio/wav", "thump.wav"),
                                                          (other["id"], "@private", picture, "image/png", "private.png")):
        project = store.tables["projects"][project_id]
        row, _ = sessions.upsert_asset(project, "References", tag.lstrip("@"), tag, "", None)
        sessions.store_media(project, row, data, content_type, filename)
    piece = passes_piece()
    piece["channels"]["iChannel3"] = {"tag": "@photo"}
    shown = use("shader_check", **piece, sound="@thump", show=True, title="Counters")
    clip = use("shader_render", name="counters", kind="clip", seconds=1, fps=10, width=64, height=64,
               save_to={"section": "Shaders", "name": "Counters clip", "tag": "@counters-clip"})
    timeline = use("shader_render", scenes=[{"name": "counters", "seconds": 1}, {"source": RAMP, "seconds": 1, "transition": "cut"}],
                   track="@thump", fps=10, width=64, height=64, save_to={"section": "Shaders", "name": "Two scenes", "tag": "@two-scenes"})
    foreign = use("shader_check", source=PICTURE, channels={"iChannel0": {"tag": "@private"}}, show=True, title="Not mine")
    model.script(reply(shown), reply(clip, timeline), reply(foreign), reply(say("Done.")))
    assert message(client, film["id"], "Counters over a photo, to a thump").status_code == 202

    answer = json.loads(handed(tool_results(model.requests[1])[shown["id"]]["content"])[2][1])
    assert answer["shown"] == "Counters" and answer["passes"] == ["A", "B", "C"]
    published = next(e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "artifact")
    assert [(one["name"], one["kind"]) for one in published["media"]] == [("input-0", "image"), ("sound", "audio")]
    entry = next(row for row in store.tables["assets"].values() if row["tag"] == "@counters")
    config = shaders.published_config(store.files[entry["media"][0]["path"]][0].decode())
    assert config["media"] == {"@photo": "moody-media://input-0", "@thump": "moody-media://sound"} and config["audio"]["period"] == 1.0

    results = tool_results(model.requests[2])
    for call, tag, seconds in ((clip, "@counters-clip", 1.0), (timeline, "@two-scenes", 2.0)):
        assert not results[call["id"]].get("is_error"), results[call["id"]]["content"]
        (video,) = next(row for row in store.tables["assets"].values() if row["tag"] == tag)["media"]
        facts = ffprobe(store.files[video["path"]][0], tmp_path)
        assert sorted(stream["codec_type"] for stream in facts["streams"]) == ["audio", "video"], tag
        assert abs(float(facts["format"]["duration"]) - seconds) < 0.1, tag
    refused = tool_results(model.requests[3])[foreign["id"]]
    assert refused["is_error"] and "No library entry is tagged @private" in refused["content"], "a shader reads its own project's files alone"


def test_the_shaders_skill_is_read_for_every_project_and_names_only_tools_the_agent_has():
    skills = read_skills(skills_directory())
    skill = next(one for one in skills if one.name == "shaders")
    for discipline in CATALOG.disciplines:
        assert "shaders" in [one.name for one in skills_for(skills, CATALOG, discipline)], discipline
    named = set(re.findall(r"`([a-z]+_[a-z_]+)[`(]", unmerged(skill.body))) - {"glsl_tools"}
    assert {"shader_check", "shader_render", "ask_user", "show_ui"} <= named <= set(TOOL_NAMES), named - set(TOOL_NAMES)
    for linked in re.findall(r"\]\(((?:references|templates)/[\w.-]+)\)", skill.body):
        assert (skill.directory / linked).is_file(), linked
    for template in re.findall(r"`([\w-]+\.glsl)`", (skill.directory / "references" / "subject-routing.md").read_text()):
        assert (skill.directory / "templates" / template).is_file(), template
    for reference in (skill.directory / "references").glob("*.md"):
        for linked in re.findall(r"\]\(((?:\.\./)?[\w./-]+)(?:#[\w-]*)?\)", reference.read_text()):
            assert (reference.parent / linked).is_file(), f"{reference.name} links {linked}, which the skill does not carry"
    flat = " ".join(skill.body.split())
    taught = " ".join(re.sub(r"<!--.*?-->", "", skill.body, flags=re.S).split())
    assert "do not open them" in taught and "glsl-studies" not in taught.lower() and "GLSL Studies" not in taught, "nothing is fetched"
    assert (skill.directory / "LICENSE").is_file() and "MIT License" in (skill.directory / "LICENSE").read_text()
    spoken = flat.lower().replace("credits.md", "")
    assert not any(word in spoken for word in ("credit", "price", "cost", "$")), "a skill never speaks of money"
