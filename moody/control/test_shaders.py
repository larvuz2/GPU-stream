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
import struct
import subprocess
from pathlib import Path

import pytest

import shaders
from agent import ARTIFACT_MARK, SPECS
from definitions import read_skills, skills_directory, skills_for
from test_api import CATALOG, TOOL_NAMES, events, handed, kinds, message, new_project, reply, say, studio, tool_charges, tool_results, use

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


def png_size(data: bytes) -> tuple[int, int]:
    """A PNG's width and height, from its header."""
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    return struct.unpack(">II", data[16:24])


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
    for seconds, fps in ((60.0, 30), (0.1, 30), (4.0, 240)):
        with pytest.raises(shaders.Broken):
            shaders.render_clip(checked, 0.0, seconds, fps, 640, 360, False)
    with pytest.raises(shaders.Broken, match="at is a time"):
        shaders.render_still(checked, -1.0, 640, 360)
    assert shaders.sized(1281, 721) == (1280, 720), "a clip's sides are even, as H.264 takes them"
    schema = SPECS["shader_render"]["input_schema"]["properties"]
    assert (schema["seconds"]["maximum"], schema["fps"]["maximum"], schema["width"]["maximum"]) == (
        shaders.CLIP_SECONDS[1], shaders.CLIP_RATES[1], shaders.SIDE_PIXELS[1]), "the model is told the bounds the render holds"


def test_a_looping_clip_crossfades_its_opening_from_one_clip_length_later():
    count, fade = shaders.loop_frames(4.0, 30, True)
    assert (count, fade) == (120, 30) and shaders.loop_frames(4.0, 30, False) == (120, 0)
    assert shaders.loop_frames(1.0, 30, True)[1] < 30, "a short clip's fade is a share of it"
    assert shaders.loop_mix(0, count, fade, 30) == (4.0, 1.0), "the first frame is the one after the last"
    later, weight = shaders.loop_mix(fade - 1, count, fade, 30)
    assert later > 4.0 and 0 < weight < 0.1 and shaders.loop_mix(fade, count, fade, 30)[1] == 0


@draws
def test_a_looping_clip_runs_on_from_its_last_frame_into_its_first(tmp_path):
    checked = shaders.check(RAMP)
    plain = gray_levels(shaders.render_clip(checked, 0.0, 2.0, 10, 64, 64, False).data, tmp_path)
    looped = gray_levels(shaders.render_clip(checked, 0.0, 2.0, 10, 64, 64, True).data, tmp_path)
    step = max(abs(b - a) for a, b in zip(plain, plain[1:]))
    assert len(plain) == len(looped) == 20
    assert abs(plain[0] - plain[-1]) > 5 * step, "the clip as drawn jumps where it comes round"
    assert abs(looped[-1] - looped[0]) <= 2 * step, "looped, its last frame runs on into its first"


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


def test_the_shaders_skill_is_read_for_every_project_and_names_only_tools_the_agent_has():
    skills = read_skills(skills_directory())
    skill = next(one for one in skills if one.name == "shaders")
    for discipline in CATALOG.disciplines:
        assert "shaders" in [one.name for one in skills_for(skills, CATALOG, discipline)], discipline
    named = set(re.findall(r"`([a-z]+_[a-z_]+)[`(]", skill.body)) - {"glsl_tools"}
    assert {"shader_check", "shader_render", "ask_user", "show_ui"} <= named <= set(TOOL_NAMES), named - set(TOOL_NAMES)
    for linked in re.findall(r"\]\(((?:references|templates)/[\w.-]+)\)", skill.body):
        assert (skill.directory / linked).is_file(), linked
    for template in re.findall(r"`([\w-]+\.glsl)`", (skill.directory / "references" / "subject-routing.md").read_text()):
        assert (skill.directory / "templates" / template).is_file() or template in ("lensed-disk.glsl", "salt-marsh.glsl"), template
    flat = " ".join(skill.body.split())
    assert "do not open them" in flat and "glsl-studies" not in flat.lower() and "GLSL Studies" not in flat, "nothing is fetched"
    assert (skill.directory / "LICENSE").is_file() and "MIT License" in (skill.directory / "LICENSE").read_text()
    spoken = flat.lower().replace("credits.md", "")
    assert not any(word in spoken for word in ("credit", "price", "cost", "$")), "a skill never speaks of money"
