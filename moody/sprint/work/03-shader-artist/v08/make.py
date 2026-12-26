# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V08: the descent's shader, its depth counter, words and chart labels, and a draft sound.

    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v08/make.py [--clip c.mp4] [--scale 1]
    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v08/make.py --still 0,6,27 --still-out s.jpg

The voice is spoken by the Scout's `read_aloud.py`, taken from that seat's branch, one line at a time so
that each starts when its subject is on screen. The times in `LINES` follow `table.KEYS` and `v08.glsl`.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile
import table
from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
MEDIA = HERE.parent / "media"
SHADE = ROOT / "moody/marketing/ads/split-chat/shade.ts"
READER = "origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py"
FPS, SECONDS, RATE = 30, 30.0, 48000
TEXT_X = 515
WHITE, LIME, PALE = (255, 255, 255), (198, 255, 61), (170, 205, 235)
# The shader's chart: screen y of the surface and of the floor, and when the pull back starts.
CHART_TOP, CHART_FLOOR, PULL = 420, 1310, 22.7
# Screen y of the depth the counter reads (`v08.glsl`), and when the surface is about to leave the picture.
MARK_Y, RISE = 880, 4.75
# When each line starts, what is said, and the caption, with `|` between its rows.
LINES = (
    (0.1, "How deep does the ocean go?", "how deep does|the ocean go?"),
    (2.1, "By two hundred meters, sunlight is almost gone.", "by 200 meters,|sunlight is almost gone"),
    (5.3, "At one thousand, none. This fish brings its own.", "at 1,000, none.|this fish brings its own"),
    (8.6, "Sperm whales can dive past two thousand.", "sperm whales can|dive past 2,000"),
    (11.6, "The Titanic lies at thirty-eight hundred.", "the Titanic lies|at 3,800"),
    (14.85, "Octopuses live here too.", "octopuses live|here too"),
    (16.55, "The deepest fish ever filmed: eighty-three hundred.", "the deepest fish|ever filmed: 8,300"),
    (19.6, "The bottom. Almost eleven kilometers.", "the bottom.|almost 11 kilometers"),
    (22.9, "Put Mount Everest down here,", "put Mount Everest|down here,"),
    (24.65, "and its peak is still two kilometers under water.", "and its peak is still|2 kilometers under water"),
    (27.75, "Open moody dot tools.", ""),
)
# What the counter calls the thing beside it, from and until.
NAMES = ((5.2, 8.6, "anglerfish"), (9.0, 11.6, "sperm whale"), (12.0, 14.6, "wreck of the Titanic"), (15.0, 16.4, "dumbo octopus"), (16.8, 19.5, "snailfish"), (20.4, 22.6, "Challenger Deep, amphipods"))


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    """The installed font that fontconfig gives for `name`."""
    path = subprocess.run(["fc-match", "-f", "%{file}", name], capture_output=True, text=True, check=True).stdout
    return ImageFont.truetype(path, size)


NUMBER, SMALL, MARK = font("IBM Plex Mono:semibold", 112), font("IBM Plex Mono:semibold", 44), font("IBM Plex Mono:semibold", 40)
CAPTION, ADDRESS = font("Archivo Black", 58), font("Archivo Black", 76)


def ramp(t: float, on: float, off: float, fade: float = 0.2) -> float:
    """Opacity of something shown from `on` to `off` seconds."""
    return max(0.0, min(1.0, (t - on) / fade, (off - t) / fade))


def reading(t: float) -> float:
    """The counter's meters: the camera's depth, easing onto the floor's own as the floor comes to rest."""
    onto = min(max((t - 19.4) / 1.2, 0.0), 1.0)
    return table.depth(t) + (10935.0 - 10822.0) * onto * onto * (3 - 2 * onto)


def overlay(t: float, spoken: list[float]) -> Image.Image:
    """The counter, captions, and chart labels of the frame at `t`, on a clear ground."""
    picture = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))

    def word(x: float, y: float, text: str, face: ImageFont.FreeTypeFont, color: tuple[int, int, int], alpha: float, anchor: str = "mm") -> None:
        if alpha <= 0:
            return
        sheet = Image.new("RGBA", picture.size, (0, 0, 0, 0))
        ImageDraw.Draw(sheet).text((x, y), text, font=face, fill=color, anchor=anchor, stroke_width=4, stroke_fill=(2, 8, 18))
        if alpha < 1:
            sheet.putalpha(sheet.getchannel("A").point(lambda value: int(value * alpha)))
        picture.alpha_composite(sheet)

    descending = ramp(t, -1.0, PULL + 0.3, 0.3)
    # While the surface is in view the number stands on a line at the depth it means, then rises to the top.
    rise = min(max((t - RISE) / 0.5, 0.0), 1.0)
    rise = rise * rise * (3 - 2 * rise)
    if rise < 1:
        draw = ImageDraw.Draw(picture)
        alpha = int(255 * (1 - rise))
        draw.line((60, MARK_Y, 270, MARK_Y), fill=(*LIME, alpha), width=7)
        draw.polygon(((300, MARK_Y), (266, MARK_Y - 17), (266, MARK_Y + 17)), fill=(*LIME, alpha))
    word(205 + (TEXT_X - 205) * rise, MARK_Y - 72 + (320 - MARK_Y + 72) * rise, f"{reading(t):,.0f} m", NUMBER, WHITE, descending)
    for on, off, name in NAMES:
        word(TEXT_X, 405, name, SMALL, PALE, ramp(t, on, off))

    chart = PULL + 2.3  # The waterline has come to rest under these words by then.
    word(TEXT_X, 282, "to scale", NUMBER, WHITE, ramp(t, chart, 99.0, 0.3))
    word(TEXT_X, 357, "the depths; not the drawings", MARK, WHITE, ramp(t, chart, 99.0, 0.3))
    for y, text in ((503, "1,000 m"), (587, "2,000 m"), (734, "3,800 m"), (908, "6,000 m"), (1104, "8,336 m")):
        word(345, y, text, MARK, PALE, ramp(t, chart, 99.0, 0.3), "lm")
    word(60, 1348, "10,935 m", MARK, PALE, ramp(t, chart, 99.0, 0.3), "lm")
    word(690, 1150, "Everest", SMALL, WHITE, ramp(t, 25.6, 99.0, 0.3))
    word(690, 1208, "8,849 m", SMALL, WHITE, ramp(t, 25.6, 99.0, 0.3))

    # The gap the last line names: from the surface down to the summit.
    grown = min(max((t - 25.9) / 0.6, 0.0), 1.0)
    if grown > 0:
        summit = CHART_TOP + (10935 - 8849) / 10935 * (CHART_FLOOR - CHART_TOP)
        bottom = CHART_TOP + (summit - CHART_TOP) * grown
        draw = ImageDraw.Draw(picture)
        for y in (CHART_TOP + 3, bottom):
            draw.line((625, y, 705, y), fill=(*LIME, 255), width=7)
        draw.line((665, CHART_TOP + 3, 665, bottom), fill=(*LIME, 255), width=7)
        word(722, (CHART_TOP + summit) / 2, "2 km", ADDRESS, LIME, grown, "lm")

    for index, (start, _, caption) in enumerate(LINES):
        if not caption:
            continue
        rows = caption.split("|")
        following = LINES[index + 1][0] if index + 1 < len(LINES) else SECONDS
        off = min(spoken[index] + 0.45, following - 0.05)
        if index == 1:
            off = 4.75  # The camera then drops to the anglerfish, and this line must not ride along.
        for row, text in enumerate(rows):
            word(TEXT_X, 1462 - 36 * (len(rows) - 1) + 72 * row, text, CAPTION, WHITE, ramp(t, start - 0.1 if index else -1.0, off, 0.1))
    word(TEXT_X, 1420, "Drawn in code.", CAPTION, WHITE, ramp(t, 27.55, 99.0))
    word(TEXT_X, 1505, "open moody.tools", ADDRESS, LIME, ramp(t, 27.75, 99.0))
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
        first = int(start * RATE)
        line = line[: len(track) - first]
        track[first : first + len(line)] += line
        ends.append(start + len(line) / RATE)
    return track, ends


def sound(voice: np.ndarray) -> np.ndarray:
    """The draft sound: the voice over a drone that deepens, rushing water, sonar pings, and the pull back."""
    n = len(voice)
    time = np.arange(n) / RATE
    random = np.random.default_rng(8)
    depths = np.interp(time, time[::480], [table.depth(value) for value in time[::480]])
    speed = np.gradient(depths) * RATE
    low = 82.0 * 2 ** (-depths / 11000.0)
    phase = 2 * np.pi * np.cumsum(low) / RATE
    drone = 0.10 * np.sin(phase) + 0.05 * np.sin(2.003 * phase) + 0.03 * np.sin(3.01 * phase)
    noise = np.convolve(random.standard_normal(n), np.ones(48) / 48, mode="same")
    rush = noise * (0.12 + 1.1 * np.clip(speed / 2500.0, 0, 1) * (time < 21.0))
    bed = drone + rush
    stereo = np.stack((bed, bed), axis=1)
    for at, pitch in ((0.05, 1318.5), (5.2, 1174.7), (9.2, 987.8), (12.2, 880.0), (15.2, 784.0), (17.0, 659.3), (20.6, 440.0)):
        first = int(at * RATE)
        local = np.arange(min(int(2.0 * RATE), n - first)) / RATE
        ping = np.sin(2 * np.pi * pitch * local) * np.exp(-local * 3.2) * np.minimum(local / 0.008, 1) * 0.10
        for echo, loud, pan in ((0.0, 1.0, 0.5), (0.27, 0.4, 0.2), (0.55, 0.18, 0.8)):
            shift = int(echo * RATE)
            stereo[first + shift : first + len(ping)] += loud * ping[: len(ping) - shift, None] * np.array((2 - 2 * pan, 2 * pan))
    swell = np.clip((time - PULL) / 3.2, 0, 1)
    chord = sum(np.sin(2 * np.pi * f * time) for f in (220.0, 277.2, 329.6, 440.0))
    stereo += (0.025 * swell**2 * chord)[:, None]
    loud = np.convolve(np.abs(voice), np.ones(4800) / 4800, mode="same")
    stereo *= (1 - 0.55 * np.clip(loud / 0.04, 0, 1))[:, None]
    stereo += (0.75 * voice / np.max(np.abs(voice)))[:, None]
    return stereo * np.minimum(1.0, (SECONDS - time) / 0.4)[:, None]


def master(raw: Path, out: Path) -> None:
    """Gain to -14 LUFS from a measuring pass, with a limiter that keeps peaks under -1 dBTP."""
    heard = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    gain = -13.6 - float(re.findall(r"I:\s+(-?[\d.]+) LUFS", heard)[-1])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", f"volume={gain:.2f}dB,alimiter=limit=0.74:attack=3:release=60:level=false", "-ar", str(RATE), out], check=True)


def shader(work: Path) -> Path:
    """The shader and its table of depths, written beside each other for `shade.ts`."""
    (work / "v08.glsl").write_text((HERE / "v08.glsl").read_text(encoding="utf-8"), encoding="utf-8")
    (work / "table.glsl").write_text(table.glsl(), encoding="utf-8")
    return work / "v08.glsl"


def encode(clip: Path, mix: Path, spoken: list[float]) -> None:
    """Lay the words over the shader's clip and write the video.

    The two meet as RGB, converted with the BT.709 matrix both ways: blending them as YUV with ffmpeg's `overlay`
    shifts every color.
    """
    decoder = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", clip, "-vf", "scale=1080:1920:flags=lanczos:in_color_matrix=bt709,format=rgb24", "-f", "rawvideo", "-"],
        stdout=subprocess.PIPE,
    )
    MEDIA.mkdir(exist_ok=True)
    encoder = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", mix,
         "-map", "0:v", "-map", "1:a", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
         "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-maxrate", "2900k", "-bufsize", "5800k",
         "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-t", str(SECONDS),
         "-movflags", "+faststart", MEDIA / "V08.mp4"],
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


def main() -> None:
    """Render stills for checking, or the whole film."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--still")
    parser.add_argument("--still-out", default="stills.jpg")
    parser.add_argument("--scale", default="1")
    parser.add_argument("--clip", help="a shader clip already rendered, to redo only words and sound")
    arguments = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        voice, spoken = speak(work)
        if arguments.still:
            times = [float(value) for value in arguments.still.split(",")]
            sheet = Image.new("RGB", (440 * min(len(times), 6) - 8, 776 * ((len(times) + 5) // 6) - 8), (110, 110, 110))
            for index, t in enumerate(times):
                subprocess.run(["node", SHADE, shader(work), "--still", str(t), "--out", work / "s.png", "--scale", "0.4"], check=True, capture_output=True)
                frame = Image.open(work / "s.png").convert("RGBA").resize((1080, 1920), Image.Resampling.LANCZOS)
                frame.alpha_composite(overlay(t, spoken))
                sheet.paste(frame.convert("RGB").resize((432, 768), Image.Resampling.LANCZOS), (440 * (index % 6), 776 * (index // 6)))
            sheet.save(arguments.still_out, quality=90)
            return
        soundfile.write(work / "raw.wav", sound(voice), RATE, subtype="FLOAT")
        master(work / "raw.wav", work / "mix.wav")
        clip = Path(arguments.clip) if arguments.clip else work / "clip.mp4"
        if not arguments.clip:
            subprocess.run(["node", SHADE, shader(work), "--seconds", str(SECONDS), "--out", clip, "--scale", arguments.scale], check=True)
        encode(clip, work / "mix.wav", spoken)


if __name__ == "__main__":
    main()
