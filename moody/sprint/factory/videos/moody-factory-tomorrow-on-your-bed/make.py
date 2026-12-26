# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draw the silent `picture.mp4` of "Tomorrow is sitting on your bed": the pencil's sprites, the renderer, and the encoder.

    /opt/moody-tools/bin/python make.py [width of a pose, 1080 by default] [where to write it]

29.4 s at 30 fps; about twenty-five minutes on two threads. The renderer needs a processor with AVX-512.
"""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FRAMES = 882


def main() -> None:
    """Build in a temporary folder, then pipe the frames into the encoder."""
    width = sys.argv[1] if len(sys.argv) > 1 else "1080"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "picture.mp4"
    with tempfile.TemporaryDirectory() as folder:
        sprites, binary = Path(folder) / "sprites.bin", Path(folder) / "bed"
        subprocess.run([sys.executable, str(HERE / "sprites.py"), str(sprites)], check=True)
        subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-std=c++20", "-Wno-psabi", str(HERE / "bed.cpp"), "-o", str(binary)], check=True)
        renderer = subprocess.Popen([str(binary), str(sprites), "film", width, "0", str(FRAMES)], stdout=subprocess.PIPE,
                                    env={**os.environ, "OMP_NUM_THREADS": os.environ.get("OMP_NUM_THREADS", "2")})
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", "30", "-i", "-",
                        "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-threads", "2",
                        "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", str(out)],
                       stdin=renderer.stdout, check=True)
        if renderer.wait():
            raise SystemExit("the renderer stopped early")


if __name__ == "__main__":
    main()
