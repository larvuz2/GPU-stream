# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V74, "The goldfish and the paw": build `bowl.cpp`, caption its frames, and encode them with the Sound designer's bed.

    /opt/moody-tools/bin/python moody/sprint/work/05-film-maker/v74/make.py [--stills 0,4,8]

20 s at 30 fps, 1080x1920. `bowl.cpp` draws the frames in one process each, as many at once as there are cores. `--stills` writes
`v74-stills.jpg` of those moments, captioned, into the temporary directory instead of the film. The sound is
`media/V74-bed.flac` of `claude/sprint-07-sound-designer`, read from git (fetch that branch first) or from `--bed`.
The captions are drawn with V25's `pill`, from its `make.py`.
"""
import argparse
import importlib.util
import os
import subprocess
import tempfile
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "media" / "V74.mp4"
W, H, FPS, SECONDS, RATE = 1080, 1920, 30, 20.0, 48000
CAPTIONS = [(17.7, SECONDS, "Moody draws films in code", 270, 68), (18.3, SECONDS, "Open moody.tools", 378, 80)]

_spec = importlib.util.spec_from_file_location("v25", HERE.parent / "v25" / "make.py")
v25 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v25)


def caption(t: float) -> Image.Image:
    """The words over the frame at `t`, as a transparent layer."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    for start, end, text, y, size in CAPTIONS:
        if start <= t < end:
            pop = int(20 * max(0.0, 1 - (t - start) / 0.2))
            last = text.startswith("Open")
            v25.pill(draw, text, y - pop, size, "#12101a" if last else "#fffaf0",
                     (255, 209, 102, 255) if last else (18, 16, 26, 215))
    return layer


def main() -> None:
    """Compile the renderer, then encode its captioned frames with the bed, or sheet a few of them."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--stills", help="comma-separated seconds")
    parser.add_argument("--bed", help="the sound bed as a file")
    parser.add_argument("--strip", help="first,last,step in frames: a sheet of every step-th frame, to find things that pop")
    args = parser.parse_args()
    cores = os.cpu_count() or 1
    with tempfile.TemporaryDirectory() as work:
        binary, track = Path(work) / "bowl", Path(work) / "bed.flac"
        subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-std=c++20", str(HERE / "bowl.cpp"),
                        "-o", str(binary)], check=True)

        def frame(number: int) -> Image.Image:
            raw = subprocess.run([str(binary), str(number), "1"], check=True, capture_output=True, env={**os.environ, "OMP_NUM_THREADS": "1"}).stdout
            image = Image.frombytes("RGB", (W, H), raw).convert("RGBA")
            image.alpha_composite(caption(number / FPS))
            return image.convert("RGB")

        with ThreadPoolExecutor(cores) as pool:
            if args.strip:
                first, last, step = (int(n) for n in args.strip.split(","))
                numbers = range(first, last + 1, step)
                sheet = Image.new("RGB", (276 * 8, 486 * ((len(numbers) + 7) // 8)), "gray")
                for index, image in enumerate(pool.map(frame, numbers)):
                    sheet.paste(image.resize((270, 480)), (276 * (index % 8), 486 * (index // 8)))
                sheet.save(Path(tempfile.gettempdir()) / "v74-strip.jpg", quality=89)
                return
            if args.stills:
                numbers = [round(float(t) * FPS) for t in args.stills.split(",")]
                sheet = Image.new("RGB", (366 * 5, 646 * ((len(numbers) + 4) // 5)), "gray")
                for index, image in enumerate(pool.map(frame, numbers)):
                    sheet.paste(image.resize((360, 640)), (366 * (index % 5), 646 * (index // 5)))
                sheet.save(Path(tempfile.gettempdir()) / "v74-stills.jpg", quality=89)
                return
            if args.bed:
                track = Path(args.bed)
            else:
                bed = "origin/claude/sprint-07-sound-designer:moody/sprint/work/07-sound-designer/media/V74-bed.flac"
                track.write_bytes(subprocess.run(["git", "-C", str(HERE), "cat-file", "blob", bed], check=True, capture_output=True).stdout)
            encoder = subprocess.Popen(
                ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                 "-i", str(track), "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-af", "loudnorm=I=-14:TP=-2:LRA=11",
                 "-ar", str(RATE), "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-maxrate", "5200k", "-bufsize", "10400k",
                 "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                 "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(OUT)],
                stdin=subprocess.PIPE)
            pending: deque = deque()
            for number in range(int(SECONDS * FPS)):
                pending.append(pool.submit(frame, number))
                if len(pending) > 2 * cores:
                    encoder.stdin.write(pending.popleft().result().tobytes())
            while pending:
                encoder.stdin.write(pending.popleft().result().tobytes())
            encoder.stdin.close()
            if encoder.wait():
                raise SystemExit("the encode failed")
    print(f"{OUT} {OUT.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
