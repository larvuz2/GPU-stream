# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V51: the bubble's shader, its droplets, numbers, words, and a draft sound, into one video.

    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v51/make.py [--clip c.mp4] [--scale 1]

The voice is spoken by the Scout's `read_aloud.py`, taken from that seat's branch.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
import soundfile
import table
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
MEDIA = HERE.parent / "media"
SHADE = ROOT / "moody/marketing/ads/split-chat/shade.ts"
READER = "origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py"
FPS, SECONDS, RATE = 30, 23.0, 48000
# These five are the shader's own.
CENTER, RADIUS, TILT = (525.0, 872.0), 455.0, 0.62
DRAIN, BURST, BURST_LAST, AGAIN = 13.2, 13.6, 3.8, 17.7
TEXT_X = 515
WHITE, LIME, PALE = (255, 255, 255), (198, 255, 61), (178, 196, 232)
DROPS, DRAG = 1500, 0.22
SCRIPT = """This soap bubble has three seconds left.

Light bounces off both sides of its skin, and the thickness picks the color.

As water drains down, the colors slide with it.

At the top, the skin gets so thin that it looks black.

Then it bursts.

The hole crosses it in under a hundredth of a second.

Every color was computed from thickness.

Open moody dot tools.
"""
CAPTIONS = (
    (-1.0, 2.4, "this soap bubble has|three seconds left"),
    (2.45, 4.95, "light bounces off both|sides of its skin"),
    (5.05, 6.9, "and the thickness|picks the color"),
    (6.95, 9.95, "as water drains down,|the colors slide with it"),
    (10.0, 13.2, "at the top, the skin gets|so thin it looks black"),
    (13.25, 14.45, "then it bursts"),
    (14.5, 17.7, "the hole crosses it|in under a hundredth|of a second"),
    (17.85, 20.15, "every color was|computed from thickness"),
)


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    """The installed font that fontconfig gives for `name`."""
    path = subprocess.run(["fc-match", "-f", "%{file}", name], capture_output=True, text=True, check=True).stdout
    return ImageFont.truetype(path, size)


NUMBER, SMALL = font("IBM Plex Mono:semibold", 100), font("IBM Plex Mono:semibold", 48)
CAPTION, ADDRESS = font("Archivo Black", 58), font("Archivo Black", 76)
CUT = font("IBM Plex Mono:semibold", 68)


def ramp(t: float, on: float, off: float, fade: float = 0.15) -> float:
    """Opacity of something shown from `on` to `off` seconds."""
    return max(0.0, min(1.0, (t - on) / fade, (off - t) / fade))


def top_skin(t: float) -> float:
    """Thickness in nm at the top of the bubble, the shader's `thickness` there without its swirls."""
    x = min(t / DRAIN, 1.0)
    black = -0.22 + 0.53 * x**1.25
    return 14.0 if black > 0 else 250.0 - 140.0 * x + (800.0 - 150.0 * x) * -black


class Droplets:
    """The water the hole's edge throws off: released as the edge passes, then stopped by the air."""

    def __init__(self) -> None:
        random = np.random.default_rng(51)
        edge, _ = table.rim()
        edge = np.minimum(edge, np.pi)
        steps = np.linspace(0, BURST_LAST, len(edge))
        theta = np.arccos(random.uniform(-0.995, 0.93, DROPS))
        phi = random.uniform(0, 2 * np.pi, DROPS)
        self.born = BURST + np.interp(theta, edge, steps)
        speed = np.interp(theta, edge[:-1], np.diff(edge) / np.diff(steps)) * random.uniform(0.45, 1.15, DROPS)
        start = np.stack((np.sin(theta) * np.cos(phi), np.cos(theta), np.sin(theta) * np.sin(phi)), axis=1)
        along = np.stack((np.cos(theta) * np.cos(phi), -np.sin(theta), np.cos(theta) * np.sin(phi)), axis=1)
        out = start * random.uniform(-0.25, 0.45, DROPS)[:, None]
        self.start, self.velocity = start, (along + out) * speed[:, None]
        self.size = 1.6 + 5.0 * random.uniform(0, 1, DROPS) ** 3
        self.phase = random.uniform(0, 2 * np.pi, DROPS)
        colors = table.film()
        paths = 1.33 * table.skin_at_burst(theta / np.pi) + random.uniform(-90, 90, DROPS)
        rows = np.clip(paths / table.FILM_REACH * (table.FILM_SIZE - 1), 0, table.FILM_SIZE - 1).astype(int)
        linear = 0.3 + 0.7 * colors[rows]
        self.color = (255 * np.clip(linear, 0, 1) ** (1 / 2.2)).astype(int)

    def places(self, t: float) -> np.ndarray:
        """Where each droplet is at `t`: x and y in pixels and z toward the eye."""
        age = np.maximum(t - self.born, 0)[:, None]
        q = self.start + self.velocity * DRAG * (1 - np.exp(-age / DRAG)) + self.start * 0.012 * age
        c, s = np.cos(TILT), np.sin(TILT)
        y, z = c * q[:, 1] - s * q[:, 2], s * q[:, 1] + c * q[:, 2]
        sag = 2.5 * np.maximum(t - self.born, 0) ** 1.6
        return np.stack((CENTER[0] + RADIUS * q[:, 0], CENTER[1] - RADIUS * y + sag, z), axis=1)

    def draw(self, t: float) -> Image.Image:
        """The droplets of the frame at `t`, on a clear ground."""
        layer = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
        fade = 1.0 - min(max((t - AGAIN) / 0.9, 0.0), 1.0)
        if t < BURST or fade == 0:
            return layer
        draw = ImageDraw.Draw(layer)
        now, before = self.places(t), self.places(t - 0.6 / FPS)
        for index in np.flatnonzero(self.born <= t):
            x, y, z = now[index]
            glint = 0.72 + 0.28 * np.sin(self.phase[index] + 5.0 * t)
            alpha = int(255 * fade * min(1.0, glint * (0.85 + 0.25 * z)))
            radius = self.size[index] * (1.0 + 0.2 * z)
            fill = (*self.color[index].tolist(), alpha)
            draw.line((before[index, 0], before[index, 1], x, y), fill=fill, width=max(1, round(radius * 1.4)))
            draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=fill)
        glow = layer.filter(ImageFilter.GaussianBlur(7))
        glow.putalpha(ImageChops.multiply(glow.getchannel("A"), Image.new("L", glow.size, 190)))
        return Image.alpha_composite(glow, layer)


def scale_bar() -> Image.Image:
    """The color a film reflects at each thickness from 0 to 1200 nm, straight on, from the shader's own table."""
    linear = table.film()
    thick = np.linspace(0, 1200, 760)
    rows = np.clip(1.33 * thick / table.FILM_REACH * (table.FILM_SIZE - 1), 0, table.FILM_SIZE - 1)
    colors = np.stack([np.interp(rows, np.arange(table.FILM_SIZE), linear[:, channel]) for channel in range(3)], axis=1)
    bright = (255 * np.clip(colors, 0, 1) ** (1 / 2.2)).astype(np.uint8)
    return Image.fromarray(np.tile(bright[None], (54, 1, 1)), "RGB").convert("RGBA")


BAR = scale_bar()


def magnifier(t: float) -> Image.Image:
    """A cut through the skin at `t`: one ray in, one reflection off each side, and the color the two leave.

    The thickness drawn holds still while the voice names the two sides, then sweeps while it names the color;
    the swatch is the table's color at that thickness. Drawn at twice the size and shrunk.
    """
    sweep = min(max((t - 4.9) / 2.0, 0.0), 1.0)
    nm = 300.0 + 280.0 * np.sin(np.pi * 1.5 * sweep) * (1.0 - 0.3 * sweep)
    linear = table.film()[int(1.33 * nm / table.FILM_REACH * (table.FILM_SIZE - 1))]
    color = tuple(int(v) for v in 255 * np.clip(linear, 0, 1) ** (1 / 2.2))
    size = 600
    layer = Image.new("RGBA", (2 * size, 2 * size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)

    def at(x: float, y: float) -> tuple[float, float]:
        return 2 * (size / 2 + x), 2 * (size / 2 + y)

    def ray(a: tuple[float, float], b: tuple[float, float], fill: tuple[int, ...], upto: float) -> None:
        if upto > 0:
            end = (a[0] + (b[0] - a[0]) * min(upto, 1.0), a[1] + (b[1] - a[1]) * min(upto, 1.0))
            draw.line((*at(*a), *at(*end)), fill=fill, width=14)
            x, y = at(*end)
            draw.ellipse((x - 12, y - 12, x + 12, y + 12), fill=fill)

    draw.ellipse((*at(-285, -285), *at(285, 285)), fill=(6, 8, 24, 244), outline=(*PALE, 255), width=8)
    top, bottom = 20.0, 20.0 + 0.22 * nm
    draw.rectangle((*at(-200, top), *at(200, bottom)), fill=(34, 66, 108, 255))
    draw.line((*at(-200, top), *at(200, top)), fill=(170, 215, 255, 255), width=6)
    draw.line((*at(-200, bottom), *at(200, bottom)), fill=(170, 215, 255, 255), width=6)
    step = (bottom - top) * 0.45
    lands, leaves = (-95.0, top), (-95.0 + 2 * step, top)
    travel = (t - 2.55) / 0.5
    ray((-215.0, top - 170), lands, (255, 255, 255, 255), travel)
    ray(lands, (lands[0] + 120, top - 170), (*color, 255), travel - 1)
    ray(lands, (lands[0] + step, bottom), (255, 255, 255, 190), travel - 1)
    ray((lands[0] + step, bottom), leaves, (255, 255, 255, 190), travel - 1.6)
    ray(leaves, (leaves[0] + 120, top - 170), (*color, 255), travel - 2.2)
    swatch = min(max(travel - 3.0, 0.0), 1.0)
    if swatch > 0:
        draw.ellipse((*at(120, -175), *at(210, -85)), fill=(*color, int(255 * swatch)), outline=(255, 255, 255, int(255 * swatch)), width=5)
    draw.text(at(0, -205), "cut open", font=CUT, fill=(*PALE, 255), anchor="mm")
    draw.text(at(0, bottom + 48), f"{nm:.0f} nm thick", font=CUT, fill=(*WHITE, 255), anchor="mm")
    return layer.resize((size, size), Image.Resampling.LANCZOS)


def overlay(t: float, droplets: Droplets) -> Image.Image:
    """The droplets, the cut through the skin, numbers, and words of the frame at `t`, on a clear ground."""
    picture = droplets.draw(t)
    cut = ramp(t, 2.4, 6.95, 0.3)
    if cut > 0:
        lens = magnifier(t)
        lens.putalpha(lens.getchannel("A").point(lambda value: int(value * cut)))
        picture.alpha_composite(lens, (int(CENTER[0]) - 300, 690))
    words = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(words)

    def word(y: float, text: str, face: ImageFont.FreeTypeFont, color: tuple[int, int, int], alpha: float) -> None:
        if alpha > 0:
            solid = int(255 * alpha)
            draw.text((TEXT_X, y), text, font=face, fill=(*color, solid), anchor="mm", stroke_width=4, stroke_fill=(3, 3, 10, solid))

    left = 3.0 * max(0.0, 1.0 - t / DRAIN)
    before = ramp(t, -1.0, BURST - 0.02, 0.01)
    word(305, f"{left:.2f} s left", NUMBER, WHITE, before)
    word(378, f"skin at the top: {round(top_skin(t), -1):.0f} nm", SMALL, PALE, ramp(t, -1.0, 6.3, 0.3))
    word(378, f"slowed {DRAIN / 3.0:.1f} times", SMALL, PALE, min(before, ramp(t, 6.45, 99.0, 0.3)))
    _, took = table.rim()
    after = ramp(t, BURST, AGAIN, 0.2)
    word(305, f"{1000 * took * min(1.0, (t - BURST) / BURST_LAST):.1f} ms", NUMBER, LIME, after)
    word(378, f"slowed {round(BURST_LAST / took, -1):.0f} times", SMALL, PALE, after)

    chart = ramp(t, AGAIN + 0.2, 99.0, 0.3)
    if chart > 0:
        bar = BAR.copy()
        bar.putalpha(int(255 * chart))
        words.alpha_composite(bar, (TEXT_X - BAR.width // 2, 300))
        draw.rectangle((TEXT_X - BAR.width // 2 - 2, 298, TEXT_X + BAR.width // 2 + 1, 355), outline=(255, 255, 255, int(150 * chart)), width=2)
    for x, label in ((TEXT_X - BAR.width // 2 + 50, "0 nm"), (TEXT_X, "thickness"), (TEXT_X + BAR.width // 2 - 90, "1200 nm")):
        if chart > 0:
            draw.text((x, 390), label, font=SMALL, fill=(*PALE, int(255 * chart)), anchor="mm")

    for on, off, text in CAPTIONS:
        lines = text.split("|")
        for index, line in enumerate(lines):
            word(1455 - 36 * (len(lines) - 1) + 72 * index, line, CAPTION, WHITE, ramp(t, on, off, 0.1))
    end = ramp(t, 20.2, 99.0)
    word(1415, "Drawn in code.", CAPTION, WHITE, end)
    word(1500, "open moody.tools", ADDRESS, LIME, end)
    return Image.alpha_composite(picture, words)


def speak(work: Path) -> np.ndarray:
    """The voice, resampled to the video's rate."""
    reader = subprocess.run(["git", "-C", ROOT, "show", READER], capture_output=True, check=True).stdout
    (work / "read_aloud.py").write_bytes(reader)
    (work / "script.txt").write_text(SCRIPT, encoding="utf-8")
    subprocess.run(["/opt/moody-tools/bin/python", work / "read_aloud.py", work / "script.txt", "--out", work / "voice", "--gap", "0.3"], check=True)
    voice, rate = soundfile.read(work / "voice.wav")
    return np.interp(np.arange(int(len(voice) * RATE / rate)) / RATE, np.arange(len(voice)) / rate, voice)


def sound(work: Path, path: Path, droplets: Droplets) -> None:
    """Write the draft sound: the voice, a tone that rises as the skin thins, the burst, and the droplets."""
    n = int(SECONDS * RATE)
    time = np.arange(n) / RATE
    random = np.random.default_rng(7)
    pad = sum(np.sin(2 * np.pi * f * time) * a for f, a in ((110.0, 0.05), (164.81, 0.035), (220.4, 0.02)))
    stereo = np.stack((pad, pad), axis=1)
    pitch = 330.0 * 2 ** (1.3 * np.clip(time / DRAIN, 0, 1))
    thin = np.sin(2 * np.pi * np.cumsum(pitch) / RATE) * (0.012 + 0.035 * np.clip(time / DRAIN, 0, 1) ** 2)
    thin *= (time < BURST) * (1 + 0.5 * np.sin(2 * np.pi * 5 * time))
    stereo += thin[:, None]
    local = np.arange(n - int(BURST * RATE)) / RATE
    noise = np.convolve(random.standard_normal(len(local)), np.ones(6) / 6, mode="same")
    pop = noise * np.exp(-local * 14) * 0.9 + np.sin(2 * np.pi * (48 * local + 3.0 * (1 - np.exp(-local * 22)))) * np.exp(-local * 4) * 0.6
    tear = noise * 0.12 * np.clip(1 - local / BURST_LAST, 0, 1) * np.minimum(local / 0.2, 1)
    stereo[int(BURST * RATE) :] += (pop + tear)[:, None]
    swell = np.arange(int(1.3 * RATE)) / RATE
    first = int(AGAIN * RATE)
    stereo[first : first + len(swell)] += (0.07 * np.sin(2 * np.pi * (220 * swell + 90 * swell**2)) * np.sin(np.pi * swell / 1.3) ** 2)[:, None]
    for index in range(0, DROPS, 14):
        first = int((droplets.born[index] + random.uniform(0.2, 4.5)) * RATE)
        length = min(int(0.25 * RATE), n - first)
        if length <= 0:
            continue
        tick = np.arange(length) / RATE
        chime = np.sin(2 * np.pi * random.choice((1760.0, 2217.5, 2637.0, 3520.0)) * tick) * np.exp(-tick * 22) * 0.035
        pan = random.uniform(0.15, 0.85)
        stereo[first : first + length] += chime[:, None] * np.array((1 - pan, pan))
    voice = speak(work)[:n]
    duck = np.ones(n)
    loud = np.convolve(np.abs(voice), np.ones(4800) / 4800, mode="same")
    duck[: len(voice)] -= 0.5 * np.clip(loud / 0.04, 0, 1)
    stereo *= duck[:, None]
    stereo[: len(voice)] += 1.1 * voice[:, None]
    stereo *= np.minimum(1.0, (SECONDS - time) / 0.4)[:, None]
    with wave.open(str(path), "wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes((np.tanh(stereo) * 30000).astype(np.int16).tobytes())


def main() -> None:
    """Render the whole video, or one contact sheet of it."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scale", default="1")
    parser.add_argument("--clip", help="a shader clip already rendered, to redo only droplets, words, and sound")
    arguments = parser.parse_args()
    droplets = Droplets()
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        sound(work, work / "draft.wav", droplets)
        clip = Path(arguments.clip) if arguments.clip else work / "clip.mp4"
        if not arguments.clip:
            shader = (HERE / "v51.glsl").read_text(encoding="utf-8")
            (work / "v51.glsl").write_text(shader, encoding="utf-8")
            (work / "table.glsl").write_text(table.glsl(), encoding="utf-8")
            subprocess.run(["node", SHADE, work / "v51.glsl", "--seconds", str(SECONDS), "--out", clip, "--scale", arguments.scale], check=True)
        MEDIA.mkdir(exist_ok=True)
        encoder = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-i", clip, "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", work / "draft.wav",
             "-filter_complex", "[0:v]scale=1080:1920:flags=lanczos:in_color_matrix=bt709:out_color_matrix=bt709[bg];[bg][1:v]overlay=format=auto,format=yuv420p[v];[2:a]loudnorm=I=-14:TP=-2.5:LRA=11,aresample=48000[a]",
             "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-maxrate", "3700k", "-bufsize", "7400k",
             "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-t", str(SECONDS), "-movflags", "+faststart", MEDIA / "V51.mp4"],
            stdin=subprocess.PIPE,
        )
        assert encoder.stdin is not None
        for index in range(int(SECONDS * FPS)):
            encoder.stdin.write(overlay(index / FPS, droplets).tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise SystemExit("ffmpeg failed")
    print(json.dumps({"burst_ms": 1000 * table.rim()[1]}))


if __name__ == "__main__":
    main()
