# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Render V07: the shader, its words, and the Sound designer's track "Neon", into one video.

    /opt/moody-tools/bin/python moody/sprint/work/03-shader-artist/v07/make.py [--clip c.mp4] [--scale 1]

The track is read from the Sound designer's branch, so fetch `claude/sprint-07-sound-designer` first. Run
`table.py` after a change of track.
"""

from __future__ import annotations

import argparse
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
MEDIA = HERE.parent / "media"
SHADE = ROOT / "moody/marketing/ads/split-chat/shade.ts"
TRACK = "origin/claude/sprint-07-sound-designer:moody/sprint/work/07-sound-designer/media/V07-track.flac"
FPS, SECONDS = 30, 30.0
CENTER_X = 515
WHITE, DIM, LIME = (255, 255, 255), (168, 172, 200), (198, 255, 61)
CAPTIONS = (
    (3.75, 7.45, "every ring is|a kick drum"),
    (7.6, 13.0, "the walls are|the track itself"),
    (13.2, 18.6, "what you see ahead|you hear next"),
    (18.9, 22.4, "up ahead,|the drums stop"),
    (22.6, 26.0, "they come back|at that light"),
)


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    """The installed font that fontconfig gives for `name`."""
    path = subprocess.run(["fc-match", "-f", "%{file}", name], capture_output=True, text=True, check=True).stdout
    return ImageFont.truetype(path, size)


TITLE, CAPTION, ADDRESS = font("Archivo Black", 62), font("Archivo Black", 64), font("Archivo Black", 76)
NOTE = font("IBM Plex Mono", 36)


def ramp(t: float, on: float, off: float, fade: float = 0.25) -> float:
    """Opacity of something shown from `on` to `off` seconds."""
    return max(0.0, min(1.0, (t - on) / fade, (off - t) / fade))


def veil() -> Image.Image:
    """A soft dark ground behind the words, so that they stay readable over the brightest wall."""
    shade = Image.new("L", (1080, 1920), 0)
    ImageDraw.Draw(shade).rounded_rectangle((90, 1285, 940, 1540), radius=120, fill=170)
    ground = Image.new("RGBA", (1080, 1920), (3, 2, 10, 0))
    ground.putalpha(shade.filter(ImageFilter.GaussianBlur(60)))
    return ground


VEIL = veil()


def overlay(t: float) -> Image.Image:
    """The words of the frame at `t`, on a clear ground."""
    words = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(words)
    shown = 0.0

    def word(y: float, text: str, face: ImageFont.FreeTypeFont, color: tuple[int, int, int], alpha: float) -> None:
        nonlocal shown
        shown = max(shown, alpha)
        if alpha > 0:
            a = int(255 * alpha)
            draw.text((CENTER_X, y), text, font=face, fill=(*color, a), anchor="mm", stroke_width=4, stroke_fill=(4, 3, 12, a))

    title = ramp(t, -1.0, 3.55)
    word(1365, "SEE THE BEAT", TITLE, WHITE, title)
    word(1445, "COMING", TITLE, WHITE, title)
    for on, off, text in CAPTIONS:
        for index, line in enumerate(text.split("|")):
            word(1370 + 80 * index, line, CAPTION, WHITE, ramp(t, on, off))
    end = ramp(t, 27.2, 31.0)
    word(1345, "This video was drawn in code.", NOTE, WHITE, end)
    word(1430, "open moody.tools", ADDRESS, LIME, end)
    ground = VEIL.copy()
    ground.putalpha(VEIL.getchannel("A").point(lambda value: int(value * shown)))
    return Image.alpha_composite(ground, words)


def main() -> None:
    """Render the whole video."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scale", default="1")
    parser.add_argument("--clip", help="a shader clip already rendered, to redo only words and sound")
    arguments = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        (work / "track.flac").write_bytes(subprocess.run(["git", "-C", ROOT, "show", TRACK], capture_output=True, check=True).stdout)
        clip = Path(arguments.clip) if arguments.clip else work / "clip.mp4"
        if not arguments.clip:
            subprocess.run(["node", SHADE, HERE / "v07.glsl", "--seconds", str(SECONDS), "--out", clip, "--scale", arguments.scale], check=True)
        MEDIA.mkdir(exist_ok=True)
        encoder = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-i", clip, "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", work / "track.flac",
             "-filter_complex", "[0:v]scale=1080:1920:flags=lanczos:in_color_matrix=bt709:out_color_matrix=bt709[bg];[bg][1:v]overlay=format=auto,format=yuv420p[v]",
             "-map", "[v]", "-map", "2:a", "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-maxrate", "2700k", "-bufsize", "5400k",
             "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-t", str(SECONDS), "-movflags", "+faststart", MEDIA / "V07.mp4"],
            stdin=subprocess.PIPE,
        )
        assert encoder.stdin is not None
        for index in range(int(SECONDS * FPS)):
            encoder.stdin.write(overlay(index / FPS).tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise SystemExit("ffmpeg failed")


if __name__ == "__main__":
    main()
