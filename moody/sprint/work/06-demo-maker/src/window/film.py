# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Lays out V91's picture and effects from what `draw.ts` and `cut.py` left: `python film.py <folder>`.

Writes `picture.mp4` (silent), `effects.wav` (rain and the sound of each cut), and `film.json` for the factory's
`assemble.py`, which speaks and captions the lines. The first twelve seconds are FilmCraft's own export. The timeline
shot is its Timeline panel as photographed after each step, with the clip in its Program monitor kept playing.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile
from PIL import Image
from scipy.signal import butter, sosfilt

W, H, FPS, RATE = 1080, 1920, 30, 48000
OPEN, SKIP = 1.5, 0.6
"""The length of the opening on the face alone, and where FilmCraft's export is taken up after it: in the soup."""
TIMELINE, TRIPTYCH, CLOSE, END = OPEN + 12.0 - SKIP, 18.3, 22.5, 28.9
"""The second at which the timeline shot, the three side by side, and the closing face begin, and the film's length."""
GAME, PICTURE = 1.8, 0.7
"""One turn of the closing game, and how much of it shows the new picture before the face answers."""
NEW = ("cake", "letter", "suitcase")
STEPS = ((0.0, 0, "soup"), (1.2, 1, None), (1.9, 2, "chair"), (3.3, 3, None), (4.0, 4, "dog"))
"""Each step of the timeline shot: its second within the shot, the photograph's number, and the clip in the middle."""
NIGHT = (11, 26, 32)


def frames(clip: Path) -> list[Image.Image]:
    """Every frame of a clip."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(clip), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    size = W * H * 3
    return [Image.frombytes("RGB", (W, H), raw[at:at + size]) for at in range(0, len(raw), size)]


def push(picture: Image.Image, scale: float, x: float = W / 2, y: float = H / 2) -> Image.Image:
    """The picture pushed in by `scale` about a point."""
    return picture.transform((W, H), Image.Transform.AFFINE, (1 / scale, 0, x - x / scale, 0, 1 / scale, y - y / scale),
                             Image.Resampling.BICUBIC)


class Film:
    """The clips and photographs, and the picture at any second."""

    def __init__(self, folder: Path) -> None:
        """Read what the film is laid out from."""
        self.cut = frames(folder / "cut.mp4")[:round(12.0 * FPS)]
        self.clips = {name: frames(folder / f"{name}.mp4") for name in ("face", "soup", "chair", "dog", *NEW)}
        self.lines = [Image.open(folder / f"ui{n}-Timeline.png").convert("RGB") for n in range(5)]

    def timeline(self, t: float) -> Image.Image:
        """The Program monitor's picture above the Timeline, as the middle clip is taken out and another put in."""
        reached = [s for s in STEPS if s[0] <= t]
        at, step, name = reached[-1]
        # The old picture stays in the monitor while its clip is out: the gap shows in the timeline strip alone.
        shown_at, _, shown = [s for s in reached if s[2]][-1]
        sheet = Image.new("RGB", (W, H), NIGHT)
        picture = self.clips[shown][min(len(self.clips[shown]) - 1, round((t - shown_at) * FPS) + 12)]
        sheet.paste(picture.resize((540, 960), Image.Resampling.LANCZOS), (250, 170))
        # The video track about the middle clip, its neighbors' near ends on both sides.
        band = (700, 262, 1530, 382)
        panel = self.lines[step].crop(band)
        since = t - at
        if step and since < 0.18:
            panel = Image.blend(self.lines[step - 1].crop(band), panel, since / 0.18)
        sheet.paste(panel.resize((1040, 150), Image.Resampling.LANCZOS), (20, 1180))
        return push(sheet, 1 + 0.012 * t, W / 2, 900)

    def triptych(self, t: float) -> Image.Image:
        """The three pictures, each over the same face, side by side."""
        sheet = Image.new("RGB", (W, H), NIGHT)
        index = round((0.4 + t) * FPS)
        face = self.clips["face"][index].crop((215, 340, 885, 1240)).resize((285, 383), Image.Resampling.LANCZOS)
        for column, name in enumerate(("soup", "chair", "dog")):
            x = 20 + column * 310
            rise = round(120 * max(0, 1 - (t - column * 0.12) / 0.35) ** 3)
            clip = self.clips[name]
            thing = clip[min(len(clip) - 1, round((t + 0.3) * FPS))].crop((110, 450, 970, 1500))
            sheet.paste(thing.resize((285, 348), Image.Resampling.LANCZOS), (x, 440 + rise))
            sheet.paste(face, (x, 830 + rise))
        return push(sheet, 1 + 0.01 * t, W / 2, 860)

    def face(self, since: float) -> Image.Image:
        """The face, the same stretch of its clip as in FilmCraft's export, `since` seconds after it appears."""
        clip = self.clips["face"]
        return clip[min(len(clip) - 1, round((0.4 + since) * FPS))]

    def at(self, t: float) -> Image.Image:
        """The picture at a second of the film."""
        if t < OPEN:
            return push(self.face(t), 1.42 + 0.05 * t, 550, 790)
        if t < TIMELINE:
            return self.cut[min(len(self.cut) - 1, round((t - OPEN + SKIP) * FPS))]
        if t < TRIPTYCH:
            return self.timeline(t - TIMELINE)
        if t < CLOSE:
            return self.triptych(t - TRIPTYCH)
        turn, since = divmod(t - CLOSE, GAME)
        if turn < len(NEW):
            if since < PICTURE:
                clip = self.clips[NEW[int(turn)]]
                # Raised, so that the invitation does not cover the new picture.
                return push(clip[min(len(clip) - 1, round(since * FPS))], 1.2 + 0.03 * since, 540, 1900)
            return push(self.face(since - PICTURE), 1 + 0.02 * since, 540, 760)
        return push(self.face(1.1 + since), 1.036 + 0.02 * since, 540, 760)


def effects(folder: Path) -> None:
    """Rain on the glass, a soft knock at each cut of the pictures, and a click at each cut on the timeline."""
    rng = np.random.default_rng(91)
    n = round(END * RATE)
    rain = sosfilt(butter(2, (500, 6000), "bandpass", fs=RATE, output="sos"), rng.standard_normal((n, 2)), axis=0) * 0.012
    drops = np.zeros((n, 2))
    for at in rng.uniform(0, END - 0.1, 500):
        tick = np.arange(round(0.012 * RATE)) / RATE
        ping = np.sin(2 * np.pi * rng.uniform(1800, 4200) * tick) * np.exp(-tick * 500) * rng.uniform(0.005, 0.03)
        start = round(at * RATE)
        drops[start:start + len(ping), rng.integers(2)] += ping
    sound = rain + drops

    def knock(at: float, pitch: float, level: float) -> None:
        tick = np.arange(round(0.16 * RATE)) / RATE
        body = np.sin(2 * np.pi * pitch * tick) * np.exp(-tick * 38) + 0.3 * rng.standard_normal(len(tick)) * np.exp(-tick * 220)
        start = round(at * RATE)
        sound[start:start + len(body)] += level * body[:, None]

    for pair in range(3):
        answer = OPEN - SKIP + pair * 4
        knock(answer + 1.6, 170, 0.12)
        knock(max(OPEN, answer), 130, 0.12)
    for at, step, _ in STEPS:
        knock(TIMELINE + at, 420 if step % 2 else 260, 0.16)
    for column in range(3):
        knock(TRIPTYCH + 0.25 + column * 0.12, 200 + 40 * column, 0.12)
        knock(CLOSE + column * GAME, 130, 0.12)
        knock(CLOSE + column * GAME + PICTURE, 170, 0.12)
    soundfile.write(folder / "effects.wav", sound, RATE, subtype="FLOAT")


LINES = [
    (0.1, "What is this face feeling?", "what is this face|*feeling?*"),
    (1.75, "Some soup.", "some *soup*"),
    (2.75, "This face is hungry.", "this face is|*hungry*"),
    (5.0, "An empty chair.", "an *empty* chair"),
    (6.65, "Now it misses someone.", "now it *misses*|someone"),
    (9.0, "A dog in the rain.", "a dog in the *rain*"),
    (10.65, "Now this face wants to help.", "now this face|wants to *help*"),
    (13.05, "Here it is in FilmCraft.", "here it is|in *FilmCraft*"),
    (15.4, "Only the middle picture changes.", "only the *middle*|picture changes"),
    (18.55, "The face never did.", "the face|*never did*"),
    (20.3, "You added the feeling.", "*you* added|the feeling"),
    (22.8, "Send a photo of a face, and chat it into three films.", "send a photo of a face,|and chat it into|*three films*"),
    (26.9, "moody dot tools.", "*moody.tools*"),
]
"""Each line's second, what is said, and what is shown."""


def main(folder: Path) -> None:
    """Write the silent picture, the effects, and the film's description."""
    film = Film(folder)
    encoder = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                                "-c:v", "libx264", "-preset", "medium", "-crf", "14", "-pix_fmt", "yuv420p", str(folder / "picture.mp4")],
                               stdin=subprocess.PIPE)
    for number in range(round(END * FPS)):
        encoder.stdin.write(film.at(number / FPS).tobytes())
    encoder.stdin.close()
    if encoder.wait():
        raise SystemExit("the picture could not be encoded")
    effects(folder)
    (folder / "film.json").write_text(json.dumps({
        "picture": "picture.mp4", "effects": "effects.wav", "voice": "af_heart", "speed": 1.05,
        "caption": {"font": "Archivo Black", "size": 60, "y": 1390},
        # The invitation takes three rows, so it starts higher to stay in the safe area.
        "lines": [{"at": at, "say": say, "show": show, **({"y": 1300} if show.count("|") > 1 else {})} for at, say, show in LINES],
    }, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
