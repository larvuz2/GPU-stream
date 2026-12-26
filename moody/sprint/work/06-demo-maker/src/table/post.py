# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Lays V57's captions, dimension marks, and end card over the rendered frames and encodes the video.

    /opt/moody-tools/bin/python post.py <frames folder> <sound folder> <out.mp4>

The film is rendered at 720 x 1280 with few samples, so it is denoised and scaled to 1080 x 1920 first; text is
drawn after, at full size. Text stays out of the top 250, right 130, and bottom 370 pixels.
"""

import json
import math
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H, FPS, FRAMES = 1080, 1920, 30, 510
CARD = 14.45
FONTS = "/usr/share/fonts/opentype/inter/"
CAPTION = ImageFont.truetype(FONTS + "Inter-ExtraBold.otf", 62)
MARK = ImageFont.truetype(FONTS + "Inter-Bold.otf", 46)
LINK = ImageFont.truetype(FONTS + "Inter-ExtraBold.otf", 92)
SMALL = ImageFont.truetype(FONTS + "Inter-Bold.otf", 40)
YELLOW, WHITE, INK = (255, 214, 64, 255), (255, 255, 255, 255), (8, 9, 12, 235)
SHOWN = {"moody": "moody.tools.", "dot": "", "tools.": ""}


def text(draw: ImageDraw.ImageDraw, at: tuple, words: str, font, fill=WHITE, anchor: str = "mm") -> None:
    """Outlined text."""
    draw.text(at, words, font=font, fill=fill, anchor=anchor, stroke_width=6, stroke_fill=INK)


def rows(words: list) -> list[list]:
    """The words broken into rows no wider than 800 pixels."""
    made: list[list] = [[]]
    for word in words:
        line = " ".join(w for w, _, _ in [*made[-1], word])
        if made[-1] and CAPTION.getlength(line) > 800:
            made.append([])
        made[-1].append(word)
    return made


def caption(draw: ImageDraw.ImageDraw, line: dict, t: float) -> None:
    """The spoken line, the word being said in yellow."""
    address = any(w == "dot" for w, _, _ in line["words"])
    words = [(SHOWN.get(w.lower(), w) if address else w, a, b) for w, a, b in line["words"]]
    words = [w for w in words if w[0]]
    laid = rows(words)
    said = max((i for i, (_, a, _) in enumerate(words) if a <= t), default=0)
    n = 0
    for r, row in enumerate(laid):
        y = 1440 - (len(laid) - 1 - r) * 80
        x = W / 2 - CAPTION.getlength(" ".join(w for w, _, _ in row)) / 2
        for word, _, _ in row:
            text(draw, (x, y), word, CAPTION, YELLOW if n == said else WHITE, "lm")
            x += CAPTION.getlength(word + " ")
            n += 1


def mark(draw: ImageDraw.ImageDraw, m: dict) -> None:
    """A dimension across a narrow gap: arrows from outside, and a leader to its size."""
    a, b = (m["a"][0] * W, m["a"][1] * H), (m["b"][0] * W, m["b"][1] * H)
    length = math.dist(a, b)
    ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    for end, way in ((a, -1), (b, 1)):
        tail = (end[0] + ux * 46 * way, end[1] + uy * 46 * way)
        head = [end, (end[0] + way * (ux * 20 - uy * 11), end[1] + way * (uy * 20 + ux * 11)),
                (end[0] + way * (ux * 20 + uy * 11), end[1] + way * (uy * 20 - ux * 11))]
        draw.line([end, tail], fill=YELLOW, width=6)
        draw.polygon(head, fill=YELLOW)
        draw.line([(end[0] + uy * 24, end[1] - ux * 24), (end[0] - uy * 24, end[1] + ux * 24)], fill=YELLOW, width=5)
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    label = (mid[0] - 210, mid[1] + 130 * m["side"])
    draw.line([(mid[0], mid[1] + 14 * m["side"]), (label[0] + 80, label[1] - 34 * m["side"])], fill=YELLOW, width=4)
    text(draw, label, m["text"], MARK, YELLOW)


def main() -> None:
    """Draws every frame and pipes it to the encoder."""
    frames, sound, out = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    lines = json.loads((sound / "words.json").read_text())
    film = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-framerate", str(FPS), "-i", str(frames / "f%04d.png"), "-vf",
         "nlmeans=s=3.4:p=5:r=9,hqdn3d=3:3:6:6,scale=1080:1920:flags=lanczos,unsharp=5:5:0.4", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        stdout=subprocess.PIPE)
    encode = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-i", str(sound / "mix.wav"), "-af", "acompressor=threshold=-18dB:ratio=3:attack=5:release=80:makeup=4,loudnorm=I=-14:TP=-2:LRA=7,volume=1.6dB,alimiter=limit=0.76:level=false", "-ar", "48000", "-c:a", "aac", "-b:a", "192k",
         "-c:v", "libx264", "-crf", "27", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-shortest", "-movflags", "+faststart", out],
        stdin=subprocess.PIPE)
    for n in range(FRAMES):
        raw = film.stdout.read(W * H * 3)
        assert len(raw) == W * H * 3, f"frame {n} is missing"
        t = n / FPS
        image = Image.frombytes("RGB", (W, H), raw).convert("RGBA")
        over = Image.new("RGBA", (W, H))
        draw = ImageDraw.Draw(over)
        for m in json.loads((frames / f"f{n:04d}.json").read_text()):
            mark(draw, m)
        if t >= CARD:
            text(draw, (W / 2, 330), "Open moody.tools", LINK)
            text(draw, (W / 2, 425), "A drawing and a DXF cutting file", SMALL, YELLOW)
        for i, line in enumerate(lines):
            following = lines[i + 1]["from"] if i + 1 < len(lines) else 99
            if line["from"] <= t < min(line["until"] + 0.35, following) and t < CARD:
                caption(draw, line, t)
        encode.stdin.write(Image.alpha_composite(image, over).convert("RGB").tobytes())
    encode.stdin.close()
    assert encode.wait() == 0 and film.wait() == 0


if __name__ == "__main__":
    main()
