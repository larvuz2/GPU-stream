# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V65: the shader, the gap between two blinks, captions, and a draft sound.

    python3 moody/sprint/work/03-shader-artist/v65/sim.py
    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v65/make.py [--clip c.mp4] [--scale 0.8]
    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v65/make.py --still 0,6,14 --still-out s.jpg

The picture, the two rows of ticks, and every chirp read the same blink times from `sim.py`. The voice is
spoken by the Scout's `read_aloud.py`, taken from that seat's branch, one line at a time.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import sim
import soundfile
from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
MEDIA = HERE.parent / "media"
SHADE = ROOT / "moody/marketing/ads/split-chat/shade.ts"
READER = "origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py"
FPS, SECONDS, RATE = sim.FPS, sim.SECONDS, 48000
TEXT_X = 515
WHITE, LIME, PALE = (255, 255, 255), (198, 255, 61), (185, 200, 230)
OWN, OTHER = (255, 214, 64), (120, 220, 255)
# When the dark after the first whole flash ends.
DARK_END = 14.68
# When each line starts, what is said, and the caption, with `|` between its rows.
LINES = (
    (0.15, "This firefly blinks at the wrong moment.", "this firefly blinks|at the wrong moment"),
    (3.0, "It sees its neighbor, and waits a little less.", "it sees its neighbor,|and waits a little less"),
    (7.5, "Now they blink together.", "now they blink|together"),
    (9.7, "Then the others start to watch.", "then the others|start to watch"),
    (13.85, "Then it goes dark,", "then it|goes dark,"),
    (15.95, "and lights up as one.", "and lights up|as one"),
    (17.6, "No leader. Some fireflies really do this.", "no leader.|some fireflies|really do this"),
    (20.3, "Open moody dot tools.", ""),
)


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    """The installed font that fontconfig gives for `name`."""
    path = subprocess.run(["fc-match", "-f", "%{file}", name], capture_output=True, text=True, check=True).stdout
    return ImageFont.truetype(path, size)


SMALL = font("IBM Plex Mono:semibold", 40)
BIG, CAPTION, ADDRESS = font("Archivo Black", 60), font("Archivo Black", 52), font("Archivo Black", 68)
_, BLINKS = sim.run()


def ramp(t: float, on: float, off: float, fade: float = 0.2) -> float:
    """Opacity of something shown from `on` to `off` seconds."""
    return max(0.0, min(1.0, (t - on) / fade, (off - t) / fade))


def gap(t: float) -> float | None:
    """Seconds between the hero's last blink and the neighbor's nearest one."""
    own = [b for b in BLINKS[0] if b <= t]
    return min(abs(own[-1] - b) for b in BLINKS[1]) if own else None


def ticks(t: float, alpha: float) -> Image.Image:
    """The last four seconds of both fireflies' blinks, and how far apart the two are."""
    sheet = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(sheet)
    draw.rounded_rectangle((100, 255, 930, 455), 28, fill=(4, 9, 18, 200))
    for row, (name, color, blinks) in enumerate((("this one", OWN, BLINKS[0]), ("neighbor", OTHER, BLINKS[1]))):
        y = 300 + 55 * row
        draw.text((130, y), name, font=SMALL, fill=color, anchor="lm")
        draw.line((360, y, 895, y), fill=(70, 85, 110), width=3)
        for blink in blinks:
            if t - 4.0 < blink <= t:
                x = 895 - 535 * (t - blink) / 4.0
                draw.rounded_rectangle((x - 7, y - 24, x + 7, y + 24), 7, fill=color)
    apart = gap(t)
    if apart is not None:
        text = "together" if apart < 0.08 else f"{apart:.2f} s apart"
        draw.text((TEXT_X, 413), text, font=BIG, fill=LIME if apart < 0.08 else WHITE, anchor="mm")
    sheet.putalpha(sheet.getchannel("A").point(lambda value: int(value * alpha)))
    return sheet


def overlay(t: float, spoken: list[float]) -> Image.Image:
    """The labels and captions of the frame at `t`, on a clear ground."""
    picture = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    def word(x: float, y: float, text: str, face: ImageFont.FreeTypeFont, color: tuple[int, int, int], alpha: float) -> None:
        if alpha <= 0:
            return
        sheet = Image.new("RGBA", picture.size, (0, 0, 0, 0))
        ImageDraw.Draw(sheet).text((x, y), text, font=face, fill=color, anchor="mm", stroke_width=5, stroke_fill=(3, 5, 12))
        if alpha < 1:
            sheet.putalpha(sheet.getchannel("A").point(lambda value: int(value * alpha)))
        picture.alpha_composite(sheet)

    shown = ramp(t, 1.9, 10.28, 0.3)
    if shown > 0:
        picture.alpha_composite(ticks(t, shown))
    model = ramp(t, 10.8, 20.2, 0.3)
    word(TEXT_X, 290, "a simple model: each one is", SMALL, PALE, model)
    word(TEXT_X, 342, "nudged by the ones it sees", SMALL, PALE, model)

    for index, (start, _, caption) in enumerate(LINES):
        if not caption:
            continue
        rows = caption.split("|")
        following = LINES[index + 1][0] if index + 1 < len(LINES) else SECONDS
        off = min(spoken[index] + 0.5, following - 0.05)
        if index == 4:
            off = DARK_END  # The next flash begins here, and "dark" must not stand over it.
        for row, text in enumerate(rows):
            word(TEXT_X, 1485 - 62 * (len(rows) - 1) + 62 * row, text, CAPTION, WHITE, ramp(t, start - 0.1 if index else -1.0, off, 0.1))
    word(TEXT_X, 1415, "Drawn in code.", CAPTION, WHITE, ramp(t, 20.2, 99.0))
    word(TEXT_X, 1500, "open moody.tools", ADDRESS, LIME, ramp(t, 20.35, 99.0))
    return picture


def speak(work: Path) -> tuple[np.ndarray, list[float]]:
    """The voice track, and when each line of it ends."""
    reader = subprocess.run(["git", "-C", ROOT, "show", READER], capture_output=True, check=True).stdout
    (work / "read_aloud.py").write_bytes(reader)
    track = np.zeros(int(SECONDS * RATE))
    ends = []
    for index, (start, text, _) in enumerate(LINES):
        (work / f"l{index}.txt").write_text(text + "\n", encoding="utf-8")
        subprocess.run(["/opt/moody-tools/bin/python", work / "read_aloud.py", work / f"l{index}.txt", "--out", work / f"v{index}"], check=True, capture_output=True)
        line, rate = soundfile.read(work / f"v{index}.wav")
        line = np.interp(np.arange(int(len(line) * RATE / rate)) / RATE, np.arange(len(line)) / rate, line)
        ends.append(start + len(line) / RATE)
        following = LINES[index + 1][0] if index + 1 < len(LINES) else SECONDS
        if ends[-1] > following:
            print(f"line {index} runs into the next: ends {ends[-1]:.2f}, next {following}")
        first = int(start * RATE)
        line = line[: len(track) - first]
        track[first : first + len(line)] += line
    return track, ends


def sound(voice: np.ndarray) -> np.ndarray:
    """The draft sound: the voice over night noise, a chirp for every blink, and a chord when all blink as one."""
    n = len(voice)
    time = np.arange(n) / RATE
    random = np.random.default_rng(65)
    pad = 0.035 * np.sin(2 * np.pi * 73.4 * time) + 0.018 * np.sin(2 * np.pi * 110.0 * time)
    stereo = np.stack((pad, pad), axis=1)
    for side in range(2):
        night = np.diff(random.standard_normal(n + 1))
        stereo[:, side] += 0.004 * night * (1 + 0.6 * np.sin(2 * np.pi * 14 * time + side))

    def add(at: float, wave: np.ndarray, pan: float = 0.5) -> None:
        first = int(at * RATE)
        wave = wave[: n - first]
        stereo[first : first + len(wave)] += wave[:, None] * np.array((2 - 2 * pan, 2 * pan))

    def note(pitch: float, loud: float, decay: float, length: float = 0.25) -> np.ndarray:
        local = np.arange(int(length * RATE)) / RATE
        edge = np.minimum(local / 0.004, 1) * np.minimum((length - local) / 0.03, 1)
        return loud * np.sin(2 * np.pi * pitch * local) * np.exp(-local * decay) * edge

    scale = (587.3, 659.3, 740.0, 880.0, 987.8, 1174.7, 1318.5, 1480.0)
    spots, blinks = sim.run()
    for index, own in enumerate(blinks):
        pan = float(np.clip((spots[index][0] + 0.6) / 2.2, 0, 1))
        for at in own:
            if index < 2:
                add(at, note((880.0, 1174.7)[index], 0.13, 14.0), pan)
            else:
                add(at, note(scale[index % 8], 0.012, 30.0, 0.15), pan)
    for at in blinks[0]:
        if sim.together(blinks, at) > 0.9:
            for pitch in (146.8, 220.0, 370.0, 440.0):
                add(at, note(pitch, 0.07, 3.0, 1.2))
    loud = np.convolve(np.abs(voice), np.ones(4800) / 4800, mode="same")
    stereo *= (1 - 0.55 * np.clip(loud / 0.04, 0, 1))[:, None]
    stereo += (0.75 * voice / np.max(np.abs(voice)))[:, None]
    fade = np.minimum(1.0, (SECONDS - time) / 0.3)
    return stereo * fade[:, None]


def master(raw: Path, out: Path) -> None:
    """Gain to -14 LUFS from a measuring pass, with a limiter that keeps peaks under -1 dBTP."""
    heard = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    gain = -13.6 - float(re.findall(r"I:\s+(-?[\d.]+) LUFS", heard)[-1])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", f"volume={gain:.2f}dB,alimiter=limit=0.74:attack=3:release=60:level=false", "-ar", str(RATE), out], check=True)


def encode(clip: Path, mix: Path, spoken: list[float]) -> None:
    """Lay the words over the shader's clip and write the video, both met as RGB under the BT.709 matrix."""
    decoder = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", clip, "-vf", "scale=1080:1920:flags=lanczos:in_color_matrix=bt709,format=rgb24", "-f", "rawvideo", "-"],
        stdout=subprocess.PIPE,
    )
    MEDIA.mkdir(exist_ok=True)
    encoder = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", mix,
         "-map", "0:v", "-map", "1:a", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
         "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-maxrate", "3200k", "-bufsize", "6400k",
         "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-t", str(SECONDS),
         "-movflags", "+faststart", MEDIA / "V65.mp4"],
        stdin=subprocess.PIPE,
    )
    assert decoder.stdout is not None and encoder.stdin is not None
    for index in range(int(SECONDS * FPS)):
        picture = Image.frombytes("RGB", (1080, 1920), decoder.stdout.read(1080 * 1920 * 3)).convert("RGBA")
        picture.alpha_composite(overlay(index / FPS, spoken))
        encoder.stdin.write(picture.convert("RGB").tobytes())
    encoder.stdin.close()
    if encoder.wait() or decoder.wait():
        raise SystemExit("ffmpeg failed")


def draw(work: Path, clip: Path, scale: str) -> None:
    """Draw the shader in parts of two seconds, each with its own table, and join them."""
    spots, blinks = sim.run()
    (work / "v65.glsl").write_bytes((HERE / "v65.glsl").read_bytes())
    parts = []
    for start in range(0, int(SECONDS), 2):
        (work / "track.glsl").write_text(sim.table(spots, blinks, start, start + 2), encoding="utf-8")
        parts.append(work / f"part{start:02d}.mp4")
        subprocess.run(["node", SHADE, work / "v65.glsl", "--from", str(start), "--seconds", "2", "--out", parts[-1], "--scale", scale], check=True)
    (work / "parts.txt").write_text("".join(f"file '{part}'\n" for part in parts), encoding="utf-8")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", work / "parts.txt", "-c", "copy", clip], check=True)


def main() -> None:
    """Render stills for checking, or the whole film."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--still")
    parser.add_argument("--still-out", default="stills.jpg")
    parser.add_argument("--scale", default="0.65")
    parser.add_argument("--clip", help="a shader clip already rendered, to redo only words and sound")
    arguments = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        voice, spoken = speak(work)
        if arguments.still:
            times = [float(value) for value in arguments.still.split(",")]
            sheet = Image.new("RGB", (440 * min(len(times), 6) - 8, 776 * ((len(times) + 5) // 6) - 8), (110, 110, 110))
            for index, t in enumerate(times):
                subprocess.run(["node", SHADE, HERE / "v65.glsl", "--still", str(t), "--out", work / "s.png", "--scale", "0.4"], check=True, capture_output=True)
                frame = Image.open(work / "s.png").convert("RGBA").resize((1080, 1920), Image.Resampling.LANCZOS)
                frame.alpha_composite(overlay(t, spoken))
                sheet.paste(frame.convert("RGB").resize((432, 768), Image.Resampling.LANCZOS), (440 * (index % 6), 776 * (index // 6)))
            sheet.save(arguments.still_out, quality=90)
            return
        soundfile.write(work / "raw.wav", sound(voice), RATE, subtype="FLOAT")
        master(work / "raw.wav", work / "mix.wav")
        clip = Path(arguments.clip) if arguments.clip else work / "clip.mp4"
        if not arguments.clip:
            draw(work, clip, arguments.scale)
        encode(clip, work / "mix.wav", spoken)


if __name__ == "__main__":
    main()
