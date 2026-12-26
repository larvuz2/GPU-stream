# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V29, "One paper bird": build `paper.cpp`, caption its frames, lay the track written for it, and encode.

    git fetch origin claude/sprint-07-sound-designer
    /opt/moody-tools/bin/python moody/sprint/work/05-film-maker/v29/make.py

20 s at 30 fps. The captions are drawn with V25's `pill`, from its `make.py`. The track is the Sound designer's
`V29-track.flac`, read from its branch, so that it is not copied into this one; `CUT` takes two seconds out of it.
"""

import importlib.util
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "media" / "V29.mp4"
TRACK = "origin/claude/sprint-07-sound-designer:moody/sprint/work/07-sound-designer/media/V29-track.flac"
W, H, FPS, SECONDS = 1080, 1920, 30, 20
CAPTIONS = [(0.0, 3.4, "One paper bird", 290, 92), (0.0, 3.4, "wants out.", 430, 92), (5.2, 7.2, "Almost...", 290, 84), (8.3, 10.2, "There it goes.", 290, 84),
            (14.2, 16.4, "Now they all want out.", 290, 72), (16.8, 20.0, "Moody draws films", 280, 84),
            (17.2, 20.0, "in code", 430, 84), (17.6, 20.0, "Open moody.tools", 1390, 70)]
# Two seconds of the climb, a whole bar of the track, are left out of it: the beat and the gust stay where the picture is.
CUT = ("[1:a]asplit[a][b];[a]atrim=0:11.015[head];[b]atrim=12.985,asetpts=PTS-STARTPTS[tail];"
       "[head][tail]acrossfade=d=0.03[sound]")

_spec = importlib.util.spec_from_file_location("v25", HERE.parent / "v25" / "make.py")
v25 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v25)


def caption(t: float) -> Image.Image:
    """The words over the frame at `t`, as a transparent layer."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    for start, end, text, y, size in CAPTIONS:
        if start <= t < end:
            pop = int(20 * max(0.0, 1 - (t - start) / 0.2)) if start else 0
            last = text.startswith("Open")
            v25.pill(draw, text, y + pop, size, "#12101a" if last else "#fffaf0",
                     (255, 209, 102, 255) if last else (18, 16, 26, 225))
    return layer


def main() -> None:
    """Compile the renderer and encode its captioned frames with the track."""
    with tempfile.TemporaryDirectory() as work:
        binary, track = Path(work) / "paper", Path(work) / "track.flac"
        subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-std=c++20", str(HERE / "paper.cpp"), "-o",
                        str(binary)], check=True)
        track.write_bytes(subprocess.run(["git", "-C", str(HERE), "show", TRACK], check=True, capture_output=True).stdout)
        renderer = subprocess.Popen([str(binary), "0", str(SECONDS * FPS)], stdout=subprocess.PIPE)
        encoder = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
             "-i", str(track), "-filter_complex", CUT, "-map", "0:v", "-map", "[sound]", "-vf",
             "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "slow", "-crf",
             "22", "-maxrate", "3900k", "-bufsize", "7800k", "-pix_fmt", "yuv420p", "-colorspace", "bt709",
             "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags",
             "+faststart", str(OUT)],
            stdin=subprocess.PIPE)
        for number in range(SECONDS * FPS):
            raw = renderer.stdout.read(W * H * 3)
            if len(raw) != W * H * 3:
                raise SystemExit(f"the renderer stopped at frame {number}")
            image = Image.frombytes("RGB", (W, H), raw).convert("RGBA")
            image.alpha_composite(caption(number / FPS))
            encoder.stdin.write(image.convert("RGB").tobytes())
        encoder.stdin.close()
        if encoder.wait() or renderer.wait():
            raise SystemExit("the render or the encode failed")
    print(f"{OUT} {OUT.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
