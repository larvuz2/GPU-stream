# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Has the real FilmCraft speed up two slow beans: `python3 beans.py <folder>`.

The folder holds `token`; FilmCraft 0.20.1 must be listening on 127.0.0.1:47821 with it (`src/window/render.sh` of
seat 06 starts it). The clip is a stand-in of 60 s in which two shoots each turn once. For each speed it prints how
many frames the export has, and how far it is from taking every n-th frame.
"""

import subprocess
import sys
import time
from importlib import util
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

spec = util.spec_from_file_location(
    "plates", Path(__file__).parent.parent / "stories-9" / "plates.py"
)
plates = util.module_from_spec(spec)
spec.loader.exec_module(plates)
W, H, FRAMES = 270, 480, 1800


def draw(path: Path) -> None:
    """Two pots; each shoot leans round once in the whole clip, half a turn apart."""
    pipe = subprocess.Popen(
        f"ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s {W}x{H} -r 30 -i - "
        "-c:v libx264 -preset veryfast -crf 12 -pix_fmt yuv420p".split()
        + [str(path)],
        stdin=subprocess.PIPE,
    )
    for n in range(FRAMES):
        im = Image.new("RGB", (W, H), "#f0e4c8")
        d = ImageDraw.Draw(im)
        for x, part in ((75, 0), (195, np.pi)):
            turn = 2 * np.pi * n / FRAMES + part
            tip = (x + 45 * np.cos(turn), 170 + 14 * np.sin(turn))
            d.line([(x, 380), (x, 260), tip], fill="#3c8f4a", width=9)
            d.ellipse([tip[0] - 9, tip[1] - 9, tip[0] + 9, tip[1] + 9], fill="#3c8f4a")
            d.rectangle([x - 28, 380, x + 28, 430], fill="#b5643c")
        pipe.stdin.write(im.tobytes())
    pipe.stdin.close()
    pipe.wait()


def main(folder: Path) -> None:
    def run(command: str, **params: object) -> dict:
        return plates.call(
            folder, "engine.execute", {"command": command, "params": params}
        )

    draw(folder / "beans.mp4")
    slow = plates.frames(folder / "beans.mp4")
    item = run("file.import", paths=[str(folder / "beans.mp4")])["items"][0]
    item = item["id"] if isinstance(item, dict) else item
    for speed in (1000, 2000, 10000):
        run(
            "file.newSequence",
            name=f"beans {speed}",
            width=W,
            height=H,
            fps=30,
            video=1,
            audio=1,
        )
        placed = run(
            "timeline.place",
            item=item,
            track="V1",
            seconds=0,
            insert=False,
            audio=False,
        )
        print(speed, run("clip.speedDuration", clips=[placed["clips"][0]], speed=speed))
        out = folder / f"fast{speed}.mp4"
        run(
            "file.exportMedia",
            path=str(out),
            format="h264",
            crf=12,
            audio=False,
            wait=False,
        )
        while not all(job["finished"] for job in run("jobs.list")):
            time.sleep(0.3)
        fast = plates.frames(out)
        step = speed // 100
        want = slow[::step][: len(fast)]
        off = np.abs(fast[: len(want)] - want).mean()
        print(f"  {len(slow)} frames became {len(fast)}; mean difference {off:.2f}")
    run("view.zoomToSequence")
    time.sleep(2)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
