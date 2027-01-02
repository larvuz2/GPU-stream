# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""`moody-sound bake`: every target's file read, or run, by the program it is for, and held to the lanes' own values.

Blender, Chrome, three.js, and mido are used where they are, and their tests
skipped where they are not.
"""

from __future__ import annotations

import base64
import csv
import json
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest

pytest.importorskip("numpy", reason="the commands measure with NumPy")
pytest.importorskip("cv2", reason="textures are written with OpenCV")

import numpy as np

import twin
from moody_sound import bake, calm, cli, lanes, media
from moody_sound import control as ct

HERE = Path(__file__).resolve().parent
THREE = twin.KIT.parents[1] / "node_modules" / "three" / "build" / "three.module.js"
MAP = {
    "scale": {"from": "kick", "release": 0.2, "to": [1, 1.5]},
    "glow": [{"from": "level", "low": 0.3, "high": 0.9, "attack": 0.02, "release": 0.2, "to": [0.2, 1]}, {"from": "bar", "to": [1, 0.8], "blend": "multiply"}],
}
"""Two lanes: one by the kicks, one by two mappings."""


@pytest.fixture(scope="module")
def track(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Four seconds of drums at 120 beats a minute, as a control track: a kick a beat, a hat between, and two cues."""
    seconds, rate = 4.0, 60.0
    at = np.arange(int(seconds * rate) + 1) / rate
    kicks = [(beat * 0.5, 1.0 if beat % 4 == 0 else 0.6) for beat in range(8)]
    hats = [(0.25 + beat * 0.5, 0.4) for beat in range(8)]
    part = ct.Part({"level": 0.5 + 0.4 * np.sin(at * 3)}, {"onset": sorted([*kicks, *hats]), "kick": kicks, "snare": [], "hat": hats})
    beats = [beat * 0.5 for beat in range(9)]
    made = ct.Control("Tide", seconds, rate, part, ct.Tempo(120, 0, 4, 1.0), beats, cues=[(1.0, "whale"), (2.5, "drop")])
    path = tmp_path_factory.mktemp("track") / "tide.control.json"
    ct.write(made, path)
    return path


@pytest.fixture
def wrote(track: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    """Bakes to a target in an empty folder; gives the file and what was printed."""
    monkeypatch.chdir(tmp_path)

    def write(target: str, out: str, *words: str, what: object = MAP) -> tuple[Path, str]:
        given = ["--map", json.dumps(what)] if what else []
        status = cli.main(["bake", str(track), *given, "--to", target, "--out", out, *words])
        said = capsys.readouterr()
        assert status == 0, said.err
        return tmp_path / out, said.out

    return write


def truth(track: Path, fps: float = 24, seconds: float = 4.0) -> dict[str, np.ndarray]:
    """The lanes as the mapper gives them."""
    times = np.arange(round(seconds * fps)) / fps
    return {lane.name: lane.values(ct.read(track), times) for lane in lanes.parsed(MAP)}


def test_every_target_says_what_it_is_and_has_a_manual(capsys: pytest.CaptureFixture[str]) -> None:
    for name, target in bake.targets().items():
        assert cli.main(["bake", "--to", name]) == 0
        assert len(capsys.readouterr().out) > 60
        assert target.ENDING.startswith(".")


def test_a_lane_of_two_mappings_puts_the_second_on_the_first(track: Path) -> None:
    control = ct.read(track)
    first = lanes.Lane("glow", MAP["glow"][:1]).values(control, np.array([1.75]))
    both = lanes.Lane("glow", MAP["glow"]).values(control, np.array([1.75]))
    assert both[0] == pytest.approx(first[0] * (1 - 0.2 * 0.875))
    assert lanes.Lane("glow", MAP["glow"]).span == pytest.approx((0.16, 1.0))


def test_a_lane_that_flashes_is_held_to_three_flashes_a_second() -> None:
    hits = [(n / 8, 1.0) for n in range(40)]
    kept = np.array([at for at, _ in calm.hits(hits)])
    assert all(((kept >= at) & (kept < at + 1)).sum() <= 3 for at in np.arange(0, 5, 0.01))
    assert len(kept) >= 14


def test_a_csv_has_a_row_a_frame(wrote, track: Path) -> None:
    path, _ = wrote("csv", "x.csv")
    rows = list(csv.DictReader(path.open()))
    assert len(rows) == 96
    assert float(rows[36]["seconds"]) == pytest.approx(1.5)
    for name, row in truth(track).items():
        assert np.array([float(line[name]) for line in rows]) == pytest.approx(row, rel=1e-5)


def test_a_stretch_starts_at_frame_zero(wrote, track: Path) -> None:
    path, _ = wrote("json", "x.json", "--start", "1", "--end", "3")
    made = json.loads(path.read_text())
    assert made["frames"] == 48
    assert made["values"]["scale"] == pytest.approx(truth(track)["scale"][24:72].tolist(), rel=1e-5)
    assert made["cues"] == [[0, "whale"], [1.5, "drop"]]


@pytest.mark.skipif(shutil.which("node") is None, reason="needs Node")
def test_a_page_and_a_module_read_the_lanes_by_second_and_by_frame(wrote, track: Path, tmp_path: Path) -> None:
    script, _ = wrote("js", "x.js")
    module, _ = wrote("js", "x.mjs")
    asked = "JSON.stringify([SoundLanes.frame(13).scale, SoundLanes.at(13.5 / 24).scale, SoundLanes.value('glow', 99), SoundLanes.cues[1][1]])"
    classic = f"(0, eval)(require('fs').readFileSync('{script}', 'utf8')); console.log({asked})"
    (tmp_path / "ask.mjs").write_text(f"import {{ SoundLanes }} from './{module.name}'; console.log({asked})")
    values = truth(track)
    wanted = [values["scale"][13], values["scale"][13:15].mean(), values["glow"][-1]]
    for words in (["-e", classic], [str(tmp_path / "ask.mjs")]):
        said = json.loads(subprocess.run(["node", *words], capture_output=True, text=True, check=True).stdout)
        assert said[:3] == pytest.approx(wanted, rel=1e-5)
        assert said[3] == "drop"


@pytest.mark.parametrize("ending", ["png", "exr"])
def test_a_shader_reads_the_texture_to_its_sixteen_bits(wrote, track: Path, tmp_path: Path, ending: str) -> None:
    texture, _ = wrote("glsl", f"x.{ending}")
    code = texture.with_suffix(".glsl").read_text()
    fragment = f"""#version 300 es
precision highp float; precision highp int;
uniform sampler2D track; out vec4 color;
{code}
void main() {{ int n = int(gl_FragCoord.x); color = vec4(sound(track, n < 96 ? SOUND_scale : SOUND_glow, (float(n % 96) + 0.25) / 24.0), 0, 0, 1); }}"""
    if ending == "png":
        data = f"data:image/png;base64,{base64.b64encode(texture.read_bytes()).decode()}"
        load = "const image = new Image(); image.src = given.data; await image.decode(); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, image);"
    else:
        data = np.repeat(read_exr(texture)[..., None], 4, axis=2).ravel().tolist()
        load = "gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA32F, 96, 2, 0, gl.RGBA, gl.FLOAT, new Float32Array(given.data));"
    page_code = (
        """async (given) => {
      const canvas = document.createElement('canvas'); canvas.width = 192; canvas.height = 1;
      const gl = canvas.getContext('webgl2'); gl.getExtension('EXT_color_buffer_float');
      const make = (kind, text) => { const s = gl.createShader(kind); gl.shaderSource(s, text); gl.compileShader(s);
        if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; };
      const program = gl.createProgram();
      gl.attachShader(program, make(gl.VERTEX_SHADER, `#version 300 es
void main() { gl_Position = vec4(vec2(gl_VertexID & 1, gl_VertexID >> 1) * 4.0 - 1.0, 0, 1); }`));
      gl.attachShader(program, make(gl.FRAGMENT_SHADER, given.fragment)); gl.linkProgram(program); gl.useProgram(program);
      gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
      gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
      LOAD
      for (const key of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, key, gl.NEAREST);
      gl.bindFramebuffer(gl.FRAMEBUFFER, gl.createFramebuffer());
      const target = gl.createTexture(); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, target);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA32F, 192, 1, 0, gl.RGBA, gl.FLOAT, null);
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, target, 0);
      gl.viewport(0, 0, 192, 1); gl.drawArrays(gl.TRIANGLES, 0, 3);
      const out = new Float32Array(192 * 4); gl.readPixels(0, 0, 192, 1, gl.RGBA, gl.FLOAT, out);
      return Array.from(out).filter((_, index) => index % 4 === 0);
    }"""
    ).replace("LOAD", load)
    with twin.chrome() as page:
        said = np.array(page.evaluate(page_code, {"fragment": fragment, "data": data})).reshape(2, 96)
    for row, wanted in zip(said, truth(track).values(), strict=True):
        between = np.interp(np.arange(96) + 0.25, np.arange(96), wanted)
        assert np.abs(row - between).max() < 2e-5


def read_exr(path: Path) -> np.ndarray:
    """An EXR's red channel through FFmpeg's reader, which is not the writer's own."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "gbrpf32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<f4").reshape(3, -1, 96)[2]


def test_blender_has_the_curves_on_an_object_a_light_and_a_node(wrote, track: Path, tmp_path: Path) -> None:
    blender = shutil.which("blender")
    if blender is None:
        pytest.skip("needs Blender")
    scene, asked = tmp_path / "scene.blend", tmp_path / "read.json"
    setup = tmp_path / "setup.py"
    setup.write_text(f"""import bpy
bpy.context.scene.render.fps = 30
mesh = bpy.data.materials.new("Glow"); mesh.use_nodes = True; bpy.data.objects["Cube"].data.materials[0] = mesh
node = mesh.node_tree.nodes.new("ShaderNodeEmission"); node.name = "Emission"
bpy.ops.wm.save_as_mainfile(filepath={str(scene)!r})
""")
    subprocess.run([blender, "--factory-startup", "--background", "--python", str(setup)], check=True, capture_output=True)
    places = {
        "scale": 'objects["Cube"].scale',
        "glow": 'materials["Glow"].node_tree.nodes["Emission"].inputs["Strength"].default_value',
        "lamp": 'lights["Light"].energy',
        "z": 'objects["Camera"].location[2]',
    }
    what = {**MAP, "lamp": {"from": "kick", "to": [10, 1000]}, "z": {"from": "level", "to": [4, 6]}}
    script, _ = wrote("blender", "keys.py", *(word for name, place in places.items() for word in ("--bind", f"{name}={place}")), what=what)
    done = subprocess.run([blender, str(scene), "--background", "--python", str(script), "--", "--save"], capture_output=True, text=True, check=True)
    assert "96 keys" in done.stdout
    reader = tmp_path / "read.py"
    reader.write_text(f"""import bpy, json
scene, data, rows = bpy.context.scene, bpy.data, []
for n in range(96):
    at = scene.frame_start + n / 24 * 30
    scene.frame_set(int(at), subframe=at % 1)
    graph = bpy.context.evaluated_depsgraph_get()
    cube = data.objects["Cube"].evaluated_get(graph)
    rows.append([*cube.scale, data.materials["Glow"].node_tree.nodes["Emission"].inputs["Strength"].default_value, data.lights["Light"].energy, data.objects["Camera"].location[2]])
json.dump([rows, {{m.name: m.frame for m in scene.timeline_markers}}], open({str(asked)!r}, "w"))
""")
    subprocess.run([blender, str(scene), "--background", "--python", str(reader)], check=True, capture_output=True)
    rows, markers = json.loads(asked.read_text())
    rows, values = np.array(rows), truth(track)
    assert np.abs(rows[:, :3] - values["scale"][:, None]).max() < 1e-4
    assert np.abs(rows[:, 3] - values["glow"]).max() < 1e-4
    assert rows[0, 4] == pytest.approx(1000) and rows[11, 4] < 200
    assert markers == {"whale": 31, "drop": 76}


def gray(path: Path, size: tuple[int, int]) -> np.ndarray:
    """A video's frames in gray."""
    return np.stack(list(media.frames_of(media.open_video(path), size, gray=True))).astype(float)


@pytest.fixture(scope="module")
def card(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Four seconds at 24 frames a second of a gray square on black, with a steady tone, kept without loss."""
    path = tmp_path_factory.mktemp("card") / "card.mkv"
    draw = "color=black:s=320x180:r=24:d=4,drawbox=x=120:y=50:w=80:h=80:color=0x808080:t=fill"
    command = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", draw, "-f", "lavfi", "-i", "sine=440:r=48000:d=4", "-c:v", "ffv1", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", str(path)]
    subprocess.run(command, check=True)
    return path


def test_ffmpeg_moves_each_filter_on_its_own_frame(wrote, track: Path, card: Path, tmp_path: Path) -> None:
    what = {"zoom": MAP["scale"], "dim": {"from": "kick", "release": 0.2, "to": [1, 0.5]}, "volume": {"from": "kick", "release": 0.2, "to": [1, 0.1]}}
    _, said = wrote("ffmpeg", "x.cmd", "--into", str(card), what=what)
    assert '-vf "$(cat x.filter)"' in said and '-af "$(cat x-sound.filter)"' in said
    picture, sound = ((tmp_path / name).read_text().strip() for name in ("x.filter", "x-sound.filter"))
    out = tmp_path / "out.mkv"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(card), "-vf", picture, "-af", sound, "-c:v", "ffv1", "-c:a", "pcm_s16le", str(out)], check=True, timeout=60)
    frames = gray(out, (320, 180))
    zoom = truth(track)["scale"]
    assert len(frames) == 96
    wide = (frames[:, 90] > frames[:, 90, 160][:, None] / 2).sum(axis=1)
    assert np.abs(wide - 80 * zoom).max() <= 2
    dim = 1 - (zoom - 1)
    shown = frames[:, 90, 160] / frames[11, 90, 160]
    assert np.abs(shown - dim / dim[11]).max() < 0.03
    heard = media.read_sound(out, 48000, 1)[0]
    loud = np.array([np.abs(heard[round(at * 48000) : round((at + 0.01) * 48000)]).max() for at in (0.03, 0.45)])
    assert loud[0] < loud[1] * 0.5


def test_ffmpeg_refuses_what_it_has_no_option_for(track: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["bake", str(track), "--map", '{"wobble": {"from": "kick"}}', "--to", "ffmpeg"]) == 1
    assert "FFmpeg has no wobble" in capsys.readouterr().err
    assert cli.main(["bake", str(track), "--map", '{"zoom": {"from": "kick"}}', "--to", "ffmpeg", "--size", "320x180"]) == 1
    assert "keep it at 1 or over" in capsys.readouterr().err


def test_the_cut_room_takes_the_cuts_and_the_treatments(wrote, track: Path, card: Path, tmp_path: Path) -> None:
    script, said = wrote("cutroom", "cuts.sh", "--cut", "beat:2", "--bind", "scale=zoom", "--bind", "glow=saturation")
    assert "3 cuts" in said
    edit = HERE.parent / "cutroom" / "scripts" / "edit.py"
    shim = tmp_path / "bin" / "cutroom"
    shim.parent.mkdir()
    shim.write_text(f'#!/bin/sh\nshift\nexec "{sys.executable}" "{edit}" "$@"\n')
    shim.chmod(0o755)
    env = {"PATH": f"{shim.parent}:{os.environ['PATH']}", "HOME": str(tmp_path)}
    shutil.copy(card, tmp_path / "card.mkv")
    for words in (["cutroom", "edit", "film", "add", "card.mkv"], ["sh", str(script), "film"]):
        done = subprocess.run(words, cwd=tmp_path, env=env, capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
    clips = json.loads((tmp_path / "edits/film/edit.json").read_text())["clips"]
    assert [(clip["in"], clip["out"]) for clip in clips] == [(0, 1), (1, 2), (2, 3), (3, 4)]
    zoom = truth(track)["scale"]
    assert [clip["zoom"] for clip in clips] == pytest.approx([zoom[n * 24 : (n + 1) * 24].mean() for n in range(4)], abs=1e-3)


@pytest.mark.skipif(not THREE.is_file() or shutil.which("node") is None, reason="needs Node and the web client's three.js")
def test_three_plays_the_clip(wrote, track: Path) -> None:
    path, _ = wrote("three", "clip.json", "--bind", "glow=Ball.material.opacity")
    code = f"""
    import * as THREE from {json.dumps(THREE.as_uri())};
    import fs from 'node:fs';
    const clip = THREE.AnimationClip.parse(JSON.parse(fs.readFileSync({json.dumps(str(path))}, 'utf8')));
    const root = new THREE.Group();
    const ball = new THREE.Mesh(new THREE.BufferGeometry(), new THREE.MeshBasicMaterial({{ transparent: true }})); ball.name = 'Ball'; root.add(ball);
    const mixer = new THREE.AnimationMixer(root);
    mixer.clipAction(clip).play();
    const rows = [];
    for (let n = 0; n < 95; n += 1) {{ mixer.setTime(n / 24); rows.push([root.scale.x, root.scale.z, ball.material.opacity]); }}
    console.log(JSON.stringify(rows));"""
    done = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    rows, values = np.array(json.loads(done.stdout)), truth(track)
    assert np.abs(rows[:, 0] - values["scale"][:95]).max() < 1e-3
    assert np.array_equal(rows[:, 0], rows[:, 1])
    assert np.abs(rows[:, 2] - values["glow"][:95]).max() < 1e-3


def test_lottie_keys_go_into_the_layer_named(wrote, track: Path, tmp_path: Path) -> None:
    alone, _ = wrote("lottie", "disc.json", "--bind", "glow=disc.opacity")
    made = json.loads(alone.read_text())
    layer = made["layers"][0]["ks"]
    at = np.array([key["t"] for key in layer["s"]["k"]])
    assert np.abs(np.interp(np.arange(96), at, [key["s"][0] for key in layer["s"]["k"]]) / 100 - truth(track)["scale"]).max() < 1e-3
    made["layers"][0]["ks"]["s"] = {"a": 0, "k": [50, 80]}
    made["fr"] = 48
    alone.write_text(json.dumps(made))
    into, _ = wrote("lottie", "out.json", "--into", str(alone), "--bind", "scale=disc.scale", "--bind", "glow=disc.x")
    layer = json.loads(into.read_text())["layers"][0]["ks"]
    assert layer["s"]["k"][0]["s"] == pytest.approx([75, 120])
    assert layer["p"]["k"][0]["s"][1] == 200
    assert json.loads(into.read_text())["op"] == 192


def test_subtitles_name_the_cues_or_the_beats(wrote) -> None:
    cues, _ = wrote("srt", "x.srt", what=None)
    assert "00:00:01,000 --> 00:00:02,500\nwhale\n" in cues.read_text()
    bars, _ = wrote("srt", "x.vtt", "--cut", "bar")
    assert bars.read_text().startswith("WEBVTT\n\n1\n00:00:00.000 --> 00:00:02.000\nbar 1  (scale 1.5, glow ")


def test_touchdesigner_gets_a_column_a_channel(wrote, track: Path) -> None:
    table, _ = wrote("touchdesigner", "x.csv")
    chan, _ = wrote("touchdesigner", "x.chan")
    lines = table.read_text().splitlines()
    assert lines[0] == "scale,glow"
    assert np.loadtxt(chan) == pytest.approx(np.loadtxt(lines[1:], delimiter=","))
    assert np.loadtxt(chan)[:, 1] == pytest.approx(truth(track)["glow"], rel=1e-5)


def test_the_unreal_table_keeps_the_curve_and_the_script_names_it(wrote, track: Path, tmp_path: Path) -> None:
    table, _ = wrote("unreal", "tide.csv")
    head, *rows = csv.reader(table.open())
    assert head[0] == "---"
    times = np.array(head[1:], float)
    for row in rows:
        wanted = truth(track)[row[0]]
        assert np.abs(np.interp(np.arange(96) / 24, times, np.array(row[1:], float)) - wanted).max() < 1e-3
    script = (tmp_path / "tide_import.py").read_text()
    compile(script, "tide_import.py", "exec")
    assert "'tide.csv'" in script


def test_midi_has_the_hits_as_notes_and_the_lanes_as_controllers_in_time(wrote, track: Path) -> None:
    mido = pytest.importorskip("mido")
    path, _ = wrote("midi", "x.mid", "--bind", "glow=bend/2")
    file = mido.MidiFile(path)
    now, notes, control, bend = 0.0, [], [], []
    for message in file:
        now += message.time
        if message.type == "note_on":
            notes.append((now, message.note, message.velocity, message.channel))
        elif message.type == "control_change":
            control.append((now, message.value))
            assert message.control == 20
        elif message.type == "pitchwheel":
            bend.append((now, message.pitch))
            assert message.channel == 1
    kicks = [(at, velocity) for at, note, velocity, channel in notes if note == 36 and channel == 9]
    assert [at for at, _ in kicks] == pytest.approx([n * 0.5 for n in range(8)], abs=1e-3)
    assert kicks[0][1] == 127
    at, values = np.array(control).T
    frames = np.arange(96) / 24
    held = values[np.searchsorted(at, frames + 1e-3, side="right") - 1]
    assert np.abs(1 + held / 127 * 0.5 - truth(track)["scale"]).max() < 0.0025
    markers = [message.text for message in file.tracks[0] if message.type == "marker"]
    assert markers == ["whale", "drop"]


def test_midi_bars_are_the_music_s_where_the_first_comes_late_or_the_beat_bends(tmp_path: Path) -> None:
    mido = pytest.importorskip("mido")
    for name, tempo, beats in (
        ("late", ct.Tempo(100, 1.1, 3, 1.0), [1.1 + n * 0.6 for n in range(10)]),
        ("bends", ct.Tempo(100, 0.0, 3, 1.0), list(np.cumsum([0, 0.5, 0.52, 0.55, 0.6, 0.66, 0.7, 0.7]))),
    ):
        part = ct.Part({"level": np.ones(481) * 0.5}, {"kick": [(at, 1.0) for at in beats], "onset": [], "snare": [], "hat": []})
        made = bake.Baked(ct.Control(name, 8.0, 60.0, part, tempo, beats), [], 24, 0, 8)
        out = tmp_path / f"{name}.mid"
        bake.targets()["midi"].write(made, out)
        file = mido.MidiFile(out)
        now, seconds = 0.0, []
        for message in file:
            now += message.time
            if message.type == "note_on":
                seconds.append(now)
        assert seconds == pytest.approx(beats, abs=2e-3)
        ticks, total = [], 0
        for message in file.tracks[-1]:
            total += message.time
            if message.type == "note_on":
                ticks.append(total / 960)
        assert ticks[0] % 3 == pytest.approx(0, abs=0.01)
        assert np.diff(ticks) == pytest.approx(np.ones(len(ticks) - 1), abs=0.01)


def test_the_osc_sender_sends_each_message_at_its_second(wrote, track: Path, tmp_path: Path) -> None:
    path, _ = wrote("osc", "x.jsonl", "--end", "1.5", "--bind", "scale=/cube/scale")
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as ear:
        ear.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1 << 20)
        ear.bind(("127.0.0.1", 0))
        ear.settimeout(5)
        sender = subprocess.Popen([sys.executable, str(tmp_path / "x_send.py"), f"127.0.0.1:{ear.getsockname()[1]}"], stdout=subprocess.PIPE)
        heard = []
        for _ in rows:
            data = ear.recv(4096)
            heard.append((time.monotonic(), data))
        sender.communicate()
    late = np.array([at - heard[0][0] for at, _ in heard]) - np.array([row["at"] for row in rows])
    assert np.median(np.abs(late)) < 0.005
    first = next(data for _, data in heard if data.startswith(b"/cube/scale\0"))
    assert first[12:16] == b",f\0\0" and np.frombuffer(first[16:], ">f4")[0] == pytest.approx(1.5)
    assert any(data == b"/cue\0\0\0\0,s\0\0whale\0\0\0" for _, data in heard)


@pytest.mark.parametrize("fps", [24, 25, 30000 / 1001, 60])
@pytest.mark.parametrize("start", [0.0, 0.513])
def test_what_happens_is_whole_on_the_nearest_frame_and_a_cue_lets_go_on_its_drums(fps: float, start: float) -> None:
    at = np.arange(0.507, 9, 0.5)
    hits = [(second, 0.9) for second in at.tolist()]
    part = ct.Part({"level": np.full(601, 0.5)}, {"onset": hits, "kick": hits, "snare": [], "hat": []})
    control = ct.Control("x", 10.0, 60.0, part, ct.Tempo(120, 0.007, 4, 1.0), (0.007 + 0.5 * np.arange(20)).tolist(), cues=[(4.0, "drop")])
    known = lanes.parsed(
        {
            "kick": {"from": "kick", "release": 0.05},
            "until": {"from": "until:drop", "over": 1},
            "since": {"from": "cue:drop"},
            "beat": {"from": "beat"},
            "level": {"from": "level"},
        }
    )
    values = bake.Baked(control, known, fps, start, 9).values
    whole = at[at >= start]
    frames = np.floor((whole - start) * fps + 0.5).astype(int)
    assert values["kick"][frames] == pytest.approx(0.9, abs=1e-3)
    assert (values["beat"][frames] < 1 / fps / 0.5).all()
    drop = frames[np.abs(whole - 4.007).argmin()]
    assert values["until"][drop] == 0 and values["until"][drop - 1] > 0.9
    assert values["since"][drop] == 1 and values["since"][drop - 1] == 0


def test_strikes_a_whole_second_apart_are_kept_on_any_frames() -> None:
    for fps in (24, 25, 30, 60):
        for first in range(200):
            strikes = [((first + step) / fps, 1.0) for step in (0, fps // 3, 2 * fps // 3, fps)]
            assert calm.hits(strikes) == strikes
            assert len(calm.hits([*strikes[:3], ((first + fps - 1) / fps, 1.0)])) == 3
