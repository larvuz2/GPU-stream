# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Lays V73's words and end card over the rendered frames, moves the camera slowly in, and encodes the video.

    /opt/moody-tools/bin/python post.py <frames folder> <sound folder> <out.mp4>

The frames are 540 x 960 with few samples, so each is denoised and scaled to 1080 x 1920 once; a frame `film.py`
did not render is the one before it. The push-in is done here, over still and moving frames alike, quicker
while the square table waits and again at the end. Text is drawn
after, at full size, and stays out of the top 250, right 130, and bottom 370 pixels.
"""

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
FONTS = "/usr/share/fonts/opentype/inter/"
WISH = ImageFont.truetype(FONTS + "Inter-ExtraBold.otf", 68)
LINK = ImageFont.truetype(FONTS + "Inter-ExtraBold.otf", 84)
SMALL = ImageFont.truetype(FONTS + "Inter-Bold.otf", 34)
INK, MARKER, WHITE, GRAY = (29, 36, 51, 255), (255, 214, 64, 255), (255, 255, 255, 255), (60, 62, 70, 255)
MIDDLE = 500
"""The middle of the safe width."""


def rows(words: list[str]) -> list[list[str]]:
    """The words broken into rows no wider than 820 pixels."""
    made: list[list[str]] = [[]]
    for word in words:
        if made[-1] and WISH.getlength(" ".join([*made[-1], word])) > 820:
            made.append([])
        made[-1].append(word)
    return made


def wish(draw: ImageDraw.ImageDraw, line: dict, t: float) -> None:
    """The line being spoken, each word appearing as it is said, on a marker."""
    words = line["words"]
    shown = sum(a - 0.08 <= t for _, a, _ in words)
    n = 0
    for r, row in enumerate(rows([w for w, _, _ in words])):
        y = 335 + r * 92
        width = WISH.getlength(" ".join(row))
        x = MIDDLE - width / 2
        said = row[: max(shown, 1) - n] if max(shown, 1) > n else []
        if said:
            draw.rounded_rectangle((x - 22, y - 46, x + WISH.getlength(" ".join(said)) + 22, y + 46), 18, fill=(255, 255, 255, 225))
        for word in row:
            if n < max(shown, 1):
                if n == shown - 1:
                    draw.rectangle((x - 4, y + 24, x + WISH.getlength(word) + 4, y + 40), fill=MARKER)
                draw.text((x, y), word, font=WISH, fill=INK, anchor="lm")
            x += WISH.getlength(word + " ")
            n += 1


def clean(frame: Path) -> bytes:
    """One rendered frame denoised and scaled to the full size, as raw RGB."""
    return subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(frame), "-vf",
         "nlmeans=s=2.6:p=5:r=9,scale=1080:1920:flags=lanczos,unsharp=5:5:0.4", "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout


def main() -> None:
    """Draws every frame and pipes it to the encoder."""
    frames, sound, out = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    said = json.loads((sound / "words.json").read_text())
    lines, total = said["lines"], round(said["seconds"] * FPS)
    encode = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-i", str(sound / "mix.wav"), "-af", "volume=11.3dB,alimiter=limit=0.78:attack=3:release=60:level=false",
         "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-c:v", "libx264", "-crf", "21", "-preset", "medium",
         "-pix_fmt", "yuv420p", "-shortest", "-movflags", "+faststart", out],
        stdin=subprocess.PIPE)
    still = None
    pool = ThreadPoolExecutor(4)
    rendered = [n for n in range(total) if (frames / f"f{n:04d}.png").exists()]
    cleaned = {n: pool.submit(clean, frames / f"f{n:04d}.png") for n in rendered}
    for n in range(total):
        if n in cleaned:
            still = Image.frombytes("RGB", (W, H), cleaned.pop(n).result())
        assert still is not None, "the first frame is missing"
        t = n / FPS
        late = min(1.0, max(0.0, (t - 11) / (said['seconds'] - 11)))
        early = min(1.0, max(0.0, (t - 1.0) / 2.2))
        zoom = 1 + 0.05 * n / total + 0.05 * late + 0.04 * early * early * (3 - 2 * early)
        cx, cy = 540, 1050
        box = (cx - cx / zoom, cy - cy / zoom, cx + (W - cx) / zoom, cy + (H - cy) / zoom)
        image = still.resize((W, H), Image.Resampling.BICUBIC, box=box).convert("RGBA")
        over = Image.new("RGBA", (W, H))
        draw = ImageDraw.Draw(over)
        call = lines[-1]["from"] - 0.1
        if t >= call:
            draw.rounded_rectangle((110, 290, 890, 440), 75, fill=INK)
            draw.text((MIDDLE, 365), "Open moody.tools", font=LINK, fill=WHITE, anchor="mm")
        else:
            current = [line for line in lines[:-1] if line["from"] - 0.08 <= t]
            if current:
                wish(draw, current[-1], t)
        draw.text((MIDDLE, 1522), "Animation rendered in Blender", font=SMALL, fill=GRAY, anchor="mm",
                  stroke_width=3, stroke_fill=(255, 255, 255, 160))
        encode.stdin.write(Image.alpha_composite(image, over).convert("RGB").tobytes())
    encode.stdin.close()
    assert encode.wait() == 0


if __name__ == "__main__":
    main()
