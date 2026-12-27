# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V119's clock, sound, and pictures: `python3 film.py <work folder> plan|picture`.

`plan` writes `jobs.json` (every distinct picture `scene.py` has to render), `music.wav`, `effects.wav`, and
`film.json` for `assemble.py`. `picture`, after the renders, joins them into `picture.mp4`: a slow push on each held
view, the small floor plan that shows where the lamp stands, and Blender's own window (`window.png`, `window.py`)
when the film's folder has it. A held view is rendered at full size, a moving one at two thirds and enlarged.
"""

from __future__ import annotations

import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile
from PIL import Image, ImageDraw

RATE, FPS, END = 48000, 30, 29.6
WALK, CLOSE, CUT, BOTH, ASK = 5.9, 10.4, 13.4, 21.3, 23.7
BLOCK = 14.7
"""Until when Blender's window covers the uncut block."""
TALL, CENTER, RISE = 2.13, 0.6, 11.5
"""The wall views: the height the frame covers, the height at its middle, and the camera's own."""
CTA = "Which two shapes could never be one? Describe the pair in a chat for a cartoon."
LINES = [
    (0.10, "A dog. Now watch him while the thing turns.", "a dog. now watch him|while the *thing* turns", {}),
    (3.20, "So what shape is the thing that throws him?", "so what *shape* is the|thing that throws him?", {}),
    (5.90, "Walk the lamp a quarter round.", "walk the *lamp*|a quarter round", {}),
    (8.20, "The same thing throws a bone.", "the *same thing*|throws a *bone*", {}),
    (10.55, "And here it is. Is that either one?", "and here it is.|is that *either* one?", {}),
    (13.50, "Moody runs real Blender.", "moody runs|real *blender*", {}),
    (15.60, "Push a dog through a block one way,", "push a *dog* through|a block one way,", {}),
    (18.40, "and a bone through it the other.", "and a *bone* through|it the other", {}),
    (21.40, "Two lamps. The dog gets a bone.", "two lamps.|the dog gets a *bone*", {}),
    (23.80, CTA, "which two shapes could never|be one? describe the pair|in a chat for a *cartoon*", {"size": 48, "until": 28.0}),
    (28.15, "moody dot tools.", "*moody.tools*", {"size": 76, "until": END}),
]


def ease(t: float, start: float, end: float) -> float:
    """0 before `start`, 1 after `end`, smooth between."""
    x = min(1.0, max(0.0, (t - start) / (end - start)))
    return x * x * (3 - 2 * x)


def mix(a: float, b: float, k: float) -> float:
    """The point `k` of the way from `a` to `b`."""
    return a + (b - a) * k


def view(t: float) -> dict:
    """What `scene.py` must show at second `t`."""
    if t < CLOSE:
        k = ease(t, WALK, WALK + 2.2)
        turn = 62 * (ease(t, 0.35, 1.7) - ease(t, 2.4, 3.2))
        # the camera follows the middle of the shadow along the walls, which keeps the thing far in front of it
        walk = math.radians(90 * k)
        reach = min(1.25 / max(math.cos(walk), 1e-6), 1.05 / max(math.sin(walk), 1e-6))
        return {"azimuth": 90 * k, "elevation": 0, "target": [-reach * math.sin(walk), reach * math.cos(walk), CENTER],
                "rise": mix(RISE, 18, k), "tall": TALL, "a": 3.2, "b": 0, "walk": 90 * k, "turn": turn, "dim": True}
    if t < CUT:
        k = (t - CLOSE) / (CUT - CLOSE)
        return {"azimuth": 45, "elevation": 24, "target": [0, 0, 0.42], "tall": 2.3 - 0.25 * k, "a": 2.0, "b": 2.0, "walk": 30,
                "turn": 154 + 24 * k}
    if t < BOTH:
        # the flying waste changes every second picture, which halves its renders
        t = math.floor(t * 15) / 15
        return {"azimuth": 34, "elevation": 26, "target": [0, 0, 0.42], "tall": 2.7, "a": 2.0, "b": 2.0, "walk": 30,
                "turn": 0, "stage": "cut", "first": ease(t, 16.3, 17.8), "second": ease(t, 18.6, 20.0),
                "lines": [t < 20.0, t < 20.0]}
    turn = 55 * math.sin(math.pi * ease(t, ASK + 0.3, 28.3)) ** 2
    return {"azimuth": 45, "elevation": 35, "target": [-0.1, 0.2, 0.2], "tall": 4.2, "a": 3.2, "b": 3.2, "walk": 0, "turn": turn}


def jobs() -> tuple[list[str], dict[str, dict]]:
    """The picture's name for every frame, and each name's job."""
    poses = [json.dumps({k: round(v, 2) if isinstance(v, float) else v for k, v in view(n / FPS).items()})
             for n in range(round(END * FPS))]
    names, wanted = [], {}
    for n, pose in enumerate(poses):
        held = all(poses[max(0, min(len(poses) - 1, n + k))] == pose for k in (-1, 1)) or pose in (poses[max(0, n - 3)], poses[min(len(poses) - 1, n + 3)])
        job = json.loads(pose) | ({"size": 100, "samples": 14} if held else {"size": 67, "samples": 5})
        name = hashlib.sha256(f"{pose}{held}".encode()).hexdigest()[:12]
        names.append(name)
        wanted[name] = {"name": name, **job}
    return names, wanted


def music(folder: Path) -> None:
    """A tiptoeing minuet for pizzicato and clarinet, which opens out when both lamps come on."""
    sys.path.insert(0, str(folder))
    from band import Band

    bpm = 112
    band = Band(bpm=bpm, seed=119)
    chords = [("A2", ["C4", "E4"]), ("D2", ["D4", "F4"]), ("E2", ["D4", "G#4"]), ("A2", ["C4", "E4"])]
    tune = ["A4", "C5", "E5", "D5", "F5", "A5", "G#4", "B4", "E5", "C5", "A4", "E4"]
    bass, pluck, lead, pad = [], [], [], []
    for bar in range(int(END * bpm / 60 / 3) + 1):
        at = bar * 3
        second = at * 60 / bpm
        if second > END - 1.6:
            continue
        low, chord = chords[bar % 4]
        bass.append((at, 0.5, low, 0.6))
        pluck += [(at + 1, 0.3, chord, 0.34), (at + 2, 0.3, chord, 0.3)]
        if second < CUT - 0.5 or second >= BOTH:
            lead += [(at + i, 0.8, tune[(bar % 4) * 3 + i], 0.42) for i in range(3)]
        if second >= BOTH:
            pad.append((at, 3, chord, 0.3))
    band.play("pizzicato", bass, gain=-3)
    band.play("pizzicato", pluck, gain=-6, pan=0.3)
    band.play("clarinet", lead, gain=-7, pan=-0.25)
    band.play("strings", pad, gain=-12)
    soundfile.write(folder / "music.wav", band.render(END), RATE, subtype="FLOAT")


def effects(folder: Path) -> None:
    """A slide for the walking lamp, wooden knocks for the waste, a bell for each shadow."""
    sound = np.zeros(round(END * RATE))
    t = np.arange(RATE) / RATE
    noise = np.random.default_rng(119).standard_normal(RATE)

    def place(at: float, part: np.ndarray) -> None:
        start = round(at * RATE)
        sound[start: start + len(part)] += part[: len(sound) - start]

    def bell(pitch: float, gain: float) -> np.ndarray:
        return (np.sin(2 * np.pi * pitch * t) + 0.3 * np.sin(2 * np.pi * pitch * 2.76 * t)) * np.exp(-t * 5) * np.minimum(t * 500, 1) * gain

    swish = np.convolve(noise, np.ones(40) / 40, "same") * np.sin(np.pi * np.minimum(t, 1)) ** 2
    for at in (0.4, WALK + 0.2, WALK + 1.1, 16.3, 18.6):
        place(at, swish * 0.25)
    knock = (np.sin(2 * np.pi * 190 * t) + 0.5 * noise * np.exp(-t * 200)) * np.exp(-t * 30) * 0.2
    for at in (17.4, 17.55, 17.75, 19.8):
        place(at, knock)
    for at, pitch in ((8.2, 880), (BOTH, 660), (BOTH + 0.15, 990)):
        place(at, bell(pitch, 0.09))
    soundfile.write(folder / "effects.wav", np.repeat(sound[:, None], 2, axis=1), RATE, subtype="FLOAT")


def floor_plan(t: float) -> Image.Image | None:
    """The room seen from above, while the lamps matter: two walls, the table, and each lit lamp on its quarter round."""
    seen = ease(t, WALK - 0.4, WALK) - ease(t, CLOSE - 0.3, CLOSE) + ease(t, BOTH, BOTH + 0.3) - ease(t, ASK - 0.3, ASK)
    if seen <= 0:
        return None
    card = Image.new("RGBA", (320, 320), (0, 0, 0, 0))
    draw = ImageDraw.Draw(card)
    draw.rounded_rectangle((0, 0, 319, 319), 44, (28, 20, 36, 225))
    draw.line([(52, 270), (52, 52), (270, 52)], (222, 180, 130, 255), 14, "curve")
    middle = (132, 132)
    draw.ellipse((middle[0] - 36, middle[1] - 36, middle[0] + 36, middle[1] + 36), (140, 82, 44, 255))
    angles = (0, 90) if t >= BOTH else (90 * ease(t, WALK, WALK + 2.2),)
    draw.arc((middle[0] - 130, middle[1] - 130, middle[0] + 130, middle[1] + 130), 0, 90, (255, 255, 255, 70), 6)
    for angle in angles:
        # the walk starts below the table (the camera's side) and ends to its right, lighting the left wall
        turn = math.radians(angle)
        x, y = middle[0] + 130 * math.sin(turn), middle[1] + 130 * math.cos(turn)
        for k in (-20, 0, 20):
            side = (math.cos(turn) * k, -math.sin(turn) * k)
            draw.line([(x + side[0], y + side[1]), (x + side[0] - 58 * math.sin(turn), y + side[1] - 58 * math.cos(turn))], (255, 206, 110, 170), 5)
        draw.ellipse((x - 26, y - 26, x + 26, y + 26), (255, 196, 80, 255))
    card.putalpha(card.getchannel("A").point(lambda a: round(a * seen)))
    return card


def picture(folder: Path) -> None:
    """Join the renders into the silent film."""
    names, _ = jobs()
    out = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-framerate", str(FPS),
                            "-i", "-", "-c:v", "libx264", "-crf", "15", "-pix_fmt", "yuv420p", str(folder / "picture.mp4")], stdin=subprocess.PIPE)
    window = folder / "window.png"
    shot = Image.open(window).convert("RGB") if window.exists() else None
    held, last = None, None
    for n, name in enumerate(names):
        t = n / FPS
        if name != last:
            held, last = Image.open(folder / "frames" / f"{name}.jpg").convert("RGB").resize((1080, 1920), Image.LANCZOS), name
        push = 1 + 0.05 * (ease(t, 3.0, 5.9) - ease(t, 5.9, 7.0)) + 0.05 * ease(t, 8.2, 10.4) * (t < CLOSE) + 0.04 * ease(t, BOTH, ASK) * (1 - ease(t, ASK, 28.0))
        frame = held if push <= 1.0005 else held.resize((1080, 1920), Image.BICUBIC, box=(540 - 540 / push, 800 - 800 / push, 540 + 540 / push, 800 + 1120 / push))
        frame = frame.copy()
        if shot and CUT <= t < BLOCK:
            part = shot.crop((0, 0, 1322, 1090))
            wide = part.resize((1040, round(1040 * part.height / part.width)), Image.LANCZOS)
            back = frame.point(lambda v: v * 0.3)
            back.paste(wide, (20, 960 - wide.height // 2))
            frame = back
        plan = floor_plan(t)
        if plan:
            frame.paste(plan, (44, 400 if t < CLOSE else 1220), plan)
        out.stdin.write(frame.tobytes())
    out.stdin.close()
    out.wait()


def main(folder: Path, step: str) -> None:
    """Plan the renders and the sound, or join the pictures."""
    if step == "picture":
        picture(folder)
        return
    _, wanted = jobs()
    (folder / "jobs.json").write_text(json.dumps(list(wanted.values())))
    print(len(wanted), "pictures to render,", sum(j["size"] == 100 for j in wanted.values()), "at full size")
    music(folder)
    effects(folder)
    (folder / "film.json").write_text(json.dumps({
        "picture": "picture.mp4", "music": "music.wav", "effects": "effects.wav", "voice": "af_heart", "speed": 1.1,
        "music_under": 12, "cover_at": 0.2, "caption": {"font": "Archivo Black", "size": 56, "y": 258},
        "lines": [{"at": at, "say": say, "show": show, **extra} for at, say, show, extra in LINES],
    }, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2])
