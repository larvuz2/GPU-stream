# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V83: a flat picture developed by the real LightCraft, one setting at a time, full screen.

    film.py states <dir>    speaks the lines and lists the develop states the frames need (`states.json`)
    film.py render <dir>    lays the words over LightCraft's exports and writes `silent.mp4` and `mix.wav`

`develop.ts` runs between the two. Every picture on screen is one of LightCraft's own exports of `flat.jpg`; this
script adds the slow push-in, the wipe between two exports, and the words. A frame's develop values are a pure
function of its time (`values`), so the export a frame shows and the numbers written on it cannot drift apart.
`<dir>` holds `flat.jpg`, and `read_aloud.py` from the Scout's branch.
"""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FPS, SECONDS, W, H = 30, 15.3, 1080, 1920
RATE = 48_000
# Inside develop.ts's screenshot of LightCraft: the window without the host page's margin, and in it the picture
WINDOW = (12, 12, 1638, 1650)
PHOTO = (165, 148, 574, 1020)
LINES = [
    (0.10, "This came out flat."),
    (1.45, "Now develop it."),
    (2.70, "Exposure."),
    (3.80, "Contrast."),
    (4.90, "Depth."),
    (6.00, "Warmth."),
    (7.10, "Color."),
    (8.45, "The original never changes."),
    (11.15, "It runs in a browser tab."),
    (13.45, "Open moody dot tools."),
]
# Each step: when it starts, the card's name, and each control with its end value and what the screen calls it
STEPS = [
    (2.70, "Exposure", [("light.exposure", 1.8, "Exposure", "{:+.2f}")]),
    (3.80, "Contrast", [("light.contrast", 85, "Contrast", "{:+.0f}"), ("light.whites", 70, "Whites", "{:+.0f}")]),
    (4.90, "Depth", [("light.blacks", -75, "Blacks", "{:+.0f}"), ("effects.dehaze", 35, "Dehaze", "{:+.0f}")]),
    (6.00, "Warmth", [("wb.temp", 10000, "Temp", "{:.0f}"), ("wb.tint", 22, "Tint", "{:+.0f}")]),
    (7.10, "Color", [("color.vibrance", 75, "Vibrance", "{:+.0f}"), ("color.saturation", 38, "Saturation", "{:+.0f}")]),
]
NEUTRAL = {"wb.temp": 6500}
RAMP = 0.8
FINAL = {key: end for _, _, controls in STEPS for key, end, _, _ in controls}
ZERO = {key: NEUTRAL.get(key, 0) for key in FINAL}


def smooth(x: float) -> float:
    """Eases 0 to 1, clamped outside."""
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def values(t: float) -> dict[str, float]:
    """The develop settings at time `t`."""
    out = dict(ZERO)
    for start, _, controls in STEPS:
        for key, end, _, _ in controls:
            v = out[key] + (end - out[key]) * smooth((t - start) / RAMP)
            out[key] = round(v, 2) if key == "light.exposure" else round(v)
    return out


def layers(t: float) -> tuple[dict, dict | None, float]:
    """What the frame shows: the right side's settings, the left side's, and where the edge between them is."""
    if t < 1.75:
        edge = 0.62 - 0.08 * smooth(t / 0.8) - 0.56 * smooth((t - 0.8) / 0.9)
        return ZERO, FINAL, max(edge, 0.0) if t < 1.7 else 0.0
    if 8.8 <= t < 11.0:
        # the original comes across from the left, stays, and leaves again
        return FINAL, ZERO, smooth((t - 8.8) / 0.5) - smooth((t - 10.45) / 0.5)
    return values(t), None, 0.0


def speak(out: Path) -> list[dict]:
    """Speaks each line at its time into `voice_mix.wav` and returns the words with their times."""
    sys.path.insert(0, str(out))
    import read_aloud

    voice = np.zeros(round(SECONDS * RATE))
    captions = []
    for start, line in LINES:
        (out / "line.txt").write_text(line)
        sys.argv = ["read_aloud", str(out / "line.txt"), "--out", str(out / "voice"), "--voice", "af_heart"]
        read_aloud.main()
        audio, rate = soundfile.read(out / "voice.wav")
        audio = np.interp(np.arange(round(len(audio) / rate * RATE)) / RATE, np.arange(len(audio)) / rate, audio)
        i = round(start * RATE)
        voice[i : i + len(audio)] += audio[: len(voice) - i]
        words = json.loads((out / "voice.words.json").read_text())["words"]
        captions.append({"start": start, "end": round(start + len(audio) / RATE, 2), "words": words})
        print(start, captions[-1]["end"], line)
    soundfile.write(out / "voice_mix.wav", voice, RATE)
    return captions


def states(out: Path) -> None:
    """Writes the captions and every distinct develop state, each once."""
    (out / "captions.json").write_text(json.dumps(speak(out)))
    seen = []
    for n in range(round(SECONDS * FPS)):
        right, left, _ = layers(n / FPS)
        for state in (right, left):
            if state is not None and state not in seen:
                seen.append(state)
    # last, so that the window develop.ts photographs holds it
    seen.remove(FINAL)
    seen.append(FINAL)
    (out / "states.json").write_text(json.dumps(seen))
    print(len(seen), "states")


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    """One of the machine's Inter faces."""
    return ImageFont.truetype(f"/usr/share/fonts/opentype/inter/{name}.otf", size)


def words(frame: Image.Image, lines: list[tuple[str, float, float, ImageFont.FreeTypeFont, tuple, float]]) -> None:
    """Draws centered lines `(text, center x, top, font, color, opacity)` over one soft shadow each."""
    over = Image.new("RGBA", frame.size)
    shadow = Image.new("RGBA", frame.size)
    for text, x, y, face, color, alpha in lines:
        if alpha <= 0:
            continue
        ImageDraw.Draw(shadow).text((x, y + 4), text, font=face, fill=(8, 6, 24, round(230 * alpha)), anchor="ma", stroke_width=6, stroke_fill=(8, 6, 24, round(230 * alpha)))
        ImageDraw.Draw(over).text((x, y), text, font=face, fill=(*color, round(255 * alpha)), anchor="ma")
    frame.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(14)))
    frame.alpha_composite(over)


def pulled_back(frame: Image.Image, window: Image.Image, a: float, held: float) -> Image.Image:
    """`frame` on its way to being the picture open in LightCraft's window: at 0 it fills the screen, at 1 it sits in
    its place in the window, which is then 895 pixels wide and keeps widening for as long as it is `held`, in seconds. The frame itself is drawn in that place, so it stays as
    sharp as LightCraft's export while the window's own preview of it is smaller.
    """
    px, py, pw, ph = PHOTO
    near, far = W / pw, (895 + 28 * held) / window.width
    k = near * (far / near) ** a
    # the screen position of the picture's center, from the middle of the screen to its place in the window
    end = (20 + (px + pw / 2) * far, 540 + (py + ph / 2) * far)
    cx, cy = W / 2 + (end[0] - W / 2) * a, H / 2 + (end[1] - H / 2) * a
    ox, oy = cx - (px + pw / 2) * k, cy - (py + ph / 2) * k
    behind = frame.resize((W // 8, H // 8)).filter(ImageFilter.GaussianBlur(5)).resize((W, H))
    out = Image.blend(behind, Image.new("RGBA", (W, H), (10, 8, 20, 255)), 0.55)
    out.alpha_composite(window.transform((W, H), Image.Transform.AFFINE, (1 / k, 0, -ox / k, 0, 1 / k, -oy / k), Image.Resampling.BICUBIC))
    out.paste(frame.resize((round(pw * k), round(ph * k)), Image.Resampling.LANCZOS), (round(cx - pw * k / 2), round(cy - ph * k / 2)))
    return out


def render(out: Path) -> None:
    """Writes the picture to `silent.mp4` and the draft sound to `mix.wav`."""
    listed = json.loads((out / "states.json").read_text())
    captions = json.loads((out / "captions.json").read_text())
    cache: dict[int, Image.Image] = {}

    def picture(state: dict) -> Image.Image:
        n = listed.index(state)
        if n not in cache:
            cache[n] = Image.open(out / f"s{n}.jpg").convert("RGBA")
        return cache[n]

    window = Image.open(out / "ui.png").convert("RGBA").crop(WINDOW)
    big, caption, row, small, tag = (font("InterDisplay-Black", 130), font("InterDisplay-Bold", 70),
                                     font("Inter-SemiBold", 46), font("Inter-Medium", 30), font("Inter-ExtraBold", 40))
    white, gold = (255, 255, 255), (255, 214, 120)
    ffmpeg = subprocess.Popen(
        ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", str(out / "silent.mp4")],
        stdin=subprocess.PIPE,
    )
    for n in range(round(SECONDS * FPS)):
        t = n / FPS
        right, left, edge = layers(t)
        frame = picture(right).copy()
        x = round(edge * W)
        if left is not None and x > 0:
            frame.paste(picture(left).crop((0, 0, x, H)), (0, 0))
        # a slow push toward the cabin and the sun, about a point on the waterline
        zoom = 1 + 0.085 * t / SECONDS
        cx, cy = 470, 1130
        frame = frame.transform((W, H), Image.Transform.AFFINE, (1 / zoom, 0, cx - cx / zoom, 0, 1 / zoom, cy - cy / zoom), Image.Resampling.BICUBIC)
        # the camera pulls back until the picture is the one open in LightCraft's window, then goes in again
        back = smooth((t - 11.05) / 0.8) - smooth((t - 13.0) / 0.55)
        if back > 0:
            frame = pulled_back(frame, window, back, max(t - 11.05, 0.0))
        text = []
        if left is not None and 6 < x < W - 6:
            sx = (x - cx) * zoom + cx
            ImageDraw.Draw(frame).rectangle((sx - 4, 0, sx + 4, H), fill=(255, 255, 255, 255))
            names = ("AFTER", "BEFORE") if t < 2 else ("ORIGINAL", "DEVELOPED")
            for name, a, b in ((names[0], 0, sx), (names[1], sx, W)):
                text.append((name, (a + min(b, 950)) / 2, 1180, tag, white, smooth((b - a - 300) / 120)))
        for line, after in zip(captions, captions[1:] + [None]):
            said = line["words"]
            # gone before the next line or the app's name takes its place
            until = min(line["end"] + 0.25, after["start"] - 0.05 if after else SECONDS, 2.64 if line["start"] < 2.6 else SECONDS)
            if line["start"] - 0.05 <= t < until and not 2.6 <= line["start"] < 8.2:
                shown = " ".join(w["text"] for w in said).replace("moody dot tools", "moody.tools")
                if line["start"] < 13:
                    text.append((shown, 500, 330, caption, white, smooth((t - line["start"] + 0.05) / 0.12)))
        for start, name, controls in STEPS:
            # one card at a time: each leaves as the next arrives
            if start - 0.05 <= t < (8.35 if name == "Color" else start + 1.05):
                a = smooth((t - start + 0.05) / 0.15)
                text.append((name, 500, 1240, big, white, a))
                now = values(t)
                for i, (key, _, label, form) in enumerate(controls):
                    text.append((f"{label}  {form.format(now[key])}", 500, 1400 + 66 * i, row, gold, a))
        if 2.65 <= t < 8.35:
            text.append(("LightCraft", 500, 330, caption, white, smooth((t - 2.65) / 0.2) * (1 - smooth((t - 8.15) / 0.2))))
        if 11.1 <= t < 13.35:
            text.append(("LightCraft, in Moody", 500, 420, row, gold, smooth((t - 11.25) / 0.25)))
        if t >= 13.45:
            a = smooth((t - 13.45) / 0.25)
            text += [("Open moody.tools", 500, 330, font("InterDisplay-Black", 92), white, a)]
        text.append(("Picture drawn in code. Developed by LightCraft.", 500, 1508, small, white, 0.85 if t >= 8.4 else 0.0))
        words(frame, text)
        ffmpeg.stdin.write(frame.convert("RGB").tobytes())
    ffmpeg.stdin.close()
    if ffmpeg.wait():
        raise SystemExit("ffmpeg failed")
    sound(out)


def sound(out: Path) -> None:
    """The draft sound: the voice, a chord that opens with each step, a tick as each begins, and a swish per wipe."""
    voice, _ = soundfile.read(out / "voice_mix.wav")
    total = len(voice)
    bed = np.zeros(total)
    rng = np.random.default_rng(83)

    def place(at: float, part: np.ndarray) -> None:
        i = round(at * RATE)
        bed[i : i + len(part)] += part[: total - i]

    def pad(notes: list[float], seconds: float) -> np.ndarray:
        t = np.arange(round(seconds * RATE)) / RATE
        tone = sum(np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t + 1) for f in notes)
        return tone * np.minimum(np.minimum(t / 0.25, (seconds - t) / 0.6), 1).clip(0) * 0.025

    def bell(pitch: float, gain: float) -> np.ndarray:
        t = np.arange(round(1.6 * RATE)) / RATE
        return (np.sin(2 * np.pi * pitch * t) + 0.3 * np.sin(5.5 * np.pi * pitch * t) * np.exp(-t * 6)) * np.exp(-t * 3.5) * np.minimum(t * 400, 1) * gain

    def swish(seconds: float) -> np.ndarray:
        t = np.arange(round(seconds * RATE)) / RATE
        noise = np.convolve(rng.standard_normal(len(t)), np.ones(30) / 30, "same")
        return noise * np.sin(np.pi * t / seconds) ** 2 * 0.5

    place(0.0, pad([110.0, 164.8, 220.0], 3.0))
    for i, (start, _, _) in enumerate(STEPS):
        root = [146.8, 164.8, 185.0, 196.0, 220.0][i]
        place(start, pad([root / 2 * 2, root * 1.5, root * 2.52][: 2 + (i > 1)], 1.45))
        place(start, bell([587.3, 659.3, 740.0, 880.0, 1174.7][i], 0.1))
    place(8.3, pad([123.5, 185.0, 246.9], 2.9))
    place(10.9, pad([146.8, 220.0, 293.7, 370.0], 4.4))
    for at, long in ((0.75, 1.0), (8.75, 0.6), (10.4, 0.6), (11.0, 0.9), (12.95, 0.65)):
        place(at, swish(long))
    place(13.45, bell(880.0, 0.12))
    place(13.6, bell(1174.7, 0.09))
    ducked = np.convolve(np.abs(voice), np.ones(4800) / 4800, "same")
    mix = voice + bed * (1 - 0.45 * np.minimum(ducked * 20, 1))
    soundfile.write(out / "mix.wav", mix * 0.8 / np.abs(mix).max(), RATE)


if __name__ == "__main__":
    {"states": states, "render": render}[sys.argv[1]](Path(sys.argv[2]))
