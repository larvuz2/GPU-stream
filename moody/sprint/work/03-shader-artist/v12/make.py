# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V12: the eclipse shader, its voice and captions, and a draft of its sound.

    python3 moody/sprint/tools/setup.py
    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v12/make.py [--clip c.mp4] [--scale 1]

The voice is spoken from `script.txt` by the Scout's `read_aloud.py`, taken from that seat's branch, and
the captions show on the words' own times. The picture's times are in `v12.glsl`.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
MEDIA = HERE.parent / "media"
SHADE = ROOT / "moody/marketing/ads/split-chat/shade.ts"
READER = "origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py"
FPS, LENGTH, RATE, LEAD = 30, 22.4, 48000, 0.35
CENTER_X = 515
WHITE, DIM, WARM, LIME = (255, 255, 255), (170, 180, 205), (255, 206, 140), (198, 255, 61)
# Captions, as runs of the script's words: how many words each shows.
PHRASES = (7, 5, 5, 3, 3, 4, 4, 3, 4, 5, 4, 6, 4)


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    """The installed font that fontconfig gives for `name`."""
    path = subprocess.run(["fc-match", "-f", "%{file}", name], capture_output=True, text=True, check=True).stdout
    return ImageFont.truetype(path, size)


CAPTION, ADDRESS = font("Archivo Black", 46), font("Archivo Black", 70)
LABEL, NOTE = font("IBM Plex Mono:bold", 30), font("IBM Plex Mono", 26)


def speak(work: Path) -> tuple[Path, list[dict]]:
    """The spoken script and each word's text and times."""
    reader = work / "read_aloud.py"
    reader.write_bytes(subprocess.run(["git", "-C", ROOT, "show", READER], capture_output=True, check=True).stdout)
    subprocess.run(["/opt/moody-tools/bin/python", reader, HERE / "script.txt", "--out", work / "voice", "--gap", "0.45"], check=True)
    data = json.loads((work / "voice.words.json").read_text())
    words = data["words"] if isinstance(data, dict) else data
    return work / "voice.wav", [w for w in words if w.get("type", "word") == "word"]


def captions(words: list[dict]) -> list[tuple[float, float, str]]:
    """Each caption with the film times it shows from and to."""
    if sum(PHRASES) != len(words):
        raise SystemExit(f"PHRASES covers {sum(PHRASES)} words, the voice has {len(words)}")
    shown, first = [], 0
    for count in PHRASES:
        run = words[first : first + count]
        first += count
        shown.append((LEAD + run[0]["start"] - 0.05, LEAD + run[-1]["end"] + 0.45, " ".join(w["text"] for w in run).replace(" dot tools.", ".tools")))
    return [(on, min(off, shown[i + 1][0]) if i + 1 < len(shown) else off, text) for i, (on, off, text) in enumerate(shown)]


def ramp(t: float, on: float, off: float, fade: float = 0.3) -> float:
    """Opacity of something shown from `on` to `off` film seconds."""
    return max(0.0, min(1.0, (t - on) / fade, (off - t) / fade)) if on <= t < off else 0.0


def overlay(t: float, shown: list[tuple[float, float, str]]) -> Image.Image:
    """The words of the frame at `t`, on a clear ground."""
    picture = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(picture)

    def word(x: float, y: float, text: str, face: ImageFont.FreeTypeFont, color: tuple[int, int, int], alpha: float, anchor: str = "mm") -> None:
        if alpha <= 0:
            return
        if face.getlength(text) > 850:
            raise SystemExit(f"too wide: {text}")
        a = int(255 * alpha)
        draw.text((x, y), text, font=face, fill=(*color, a), anchor=anchor, stroke_width=3, stroke_fill=(4, 5, 12, a))

    word(CENTER_X, 278, "TOTAL SOLAR ECLIPSE", LABEL, DIM, ramp(t, -1.0, 9.6))
    word(CENTER_X, 278, "GLASSES ON UNTIL THE RING IS GONE", LABEL, WARM, ramp(t, 9.9, 13.6))
    lens = ramp(t, 2.0, 14.0, 0.5)
    word(218, 1178, "THE MOON'S EDGE ×8", LABEL, WHITE, lens, "lm")
    word(CENTER_X, 1458, "mountains drawn far taller than life", NOTE, DIM, lens)
    closing = LEAD + 17.0
    for on, off, text in shown:
        if on >= closing:
            continue
        word(CENTER_X, 1520 if on < 14.0 else 1300, text, CAPTION, WHITE, ramp(t, on, off, 0.12))
    word(CENTER_X, 1300, "This film was drawn in code.", CAPTION, WHITE, ramp(t, closing, LENGTH + 1, 0.3))
    word(CENTER_X, 1420, "open moody.tools", ADDRESS, LIME, ramp(t, LEAD + 18.9, LENGTH + 1, 0.3))
    return picture


def bed(length: float) -> np.ndarray:
    """A draft of the sound under the voice: a low drone that darkens, one chime a bead, and a chord at totality."""
    t = np.arange(int(length * RATE)) / RATE
    fade = np.clip(t / 0.05, 0, 1) * np.clip((length - t) / 0.4, 0, 1)
    track = sum(a * np.sin(2 * np.pi * f * t + f) for f, a in ((55.0, 0.11), (82.4, 0.07), (110.3, 0.05), (164.8, 0.025)))
    track = track * (0.85 + 0.15 * np.sin(2 * np.pi * 0.13 * t))

    def chime(at: float, pitch: float, decay: float, gain: float) -> None:
        s = t - at
        on = s >= 0
        track[on] += gain * np.sin(2 * np.pi * pitch * s[on]) * np.exp(-s[on] / decay) * np.clip(s[on] / 0.005, 0, 1)

    for at, pitch in ((6.3, 1318.5), (6.9, 1174.7), (7.6, 1568.0), (8.6, 1046.5), (9.5, 1318.5)):
        chime(at, pitch, 0.35, 0.035)
    for pitch in (880.0, 1760.0, 2637.0):
        chime(11.3, pitch, 0.9, 0.06 * 880 / pitch)
    swell = np.clip((t - 13.4) / 2.5, 0, 1) ** 2
    track += swell * sum(a * np.sin(2 * np.pi * f * t) for f, a in ((220.0, 0.05), (277.2, 0.035), (329.6, 0.035), (440.0, 0.022), (659.3, 0.01)))
    return track * fade


def loudness(path: Path) -> float:
    """The file's integrated loudness in LUFS."""
    heard = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", heard)[-1])


def master(voice: Path, work: Path) -> Path:
    """The voice over the bed, gained to -14 LUFS and limited."""
    spoken = work / "spoken.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", voice, "-ar", str(RATE), "-ac", "1", spoken], check=True)
    said, _ = soundfile.read(spoken)
    track = bed(LENGTH)
    start = int(LEAD * RATE)
    track[start : start + len(said)] += said * 0.9
    raw, out = work / "raw.wav", work / "mix.wav"
    soundfile.write(raw, track, RATE, subtype="FLOAT")
    gain = -14.0 - loudness(raw)
    for _ in range(3):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", f"volume={gain:.2f}dB,alimiter=limit=0.7:attack=3:release=60:level=false", "-ar", str(RATE), out], check=True)
        gain += -14.0 - loudness(out)
    return out


def main() -> None:
    """Render the whole film."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scale", default="1")
    parser.add_argument("--clip", help="a shader clip already rendered, to redo only words and sound")
    parser.add_argument("--out", default=str(MEDIA / "V12.mp4"))
    arguments = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        clip = Path(arguments.clip) if arguments.clip else work / "clip.mp4"
        if not arguments.clip:
            subprocess.run(["node", SHADE, HERE / "v12.glsl", "--seconds", str(LENGTH), "--out", clip, "--scale", arguments.scale], check=True)
        voice, words = speak(work)
        shown = captions(words)
        mix = master(voice, work)
        encoder = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-i", clip, "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", mix,
             "-filter_complex", "[0:v]scale=1080:1920:flags=lanczos:in_color_matrix=bt709:out_color_matrix=bt709[bg];[bg][1:v]overlay=format=auto,format=yuv420p[v]",
             "-map", "[v]", "-map", "2:a", "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-maxrate", "3900k", "-bufsize", "7800k",
             "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-t", str(LENGTH), "-movflags", "+faststart", arguments.out],
            stdin=subprocess.PIPE,
        )
        assert encoder.stdin is not None
        for index in range(int(round(LENGTH * FPS))):
            encoder.stdin.write(overlay(index / FPS, shown).tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise SystemExit("ffmpeg failed")


if __name__ == "__main__":
    main()
