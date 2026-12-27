# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Has the real FilmCraft play a crash of plates backward: `python3 plates.py <folder>`.

The folder holds `token`; FilmCraft 0.20.1 must be listening on 127.0.0.1:47821 with it (`src/window/render.sh` of
seat 06 starts it). The clip is a stand-in: ninety frames, a stack that falls and breaks. Writes the export before and
after, and pictures of the Timeline and the Program panel.
"""

import base64
import json
import random
import socket
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

W, H, FRAMES = 540, 960, 90


def call(folder: Path, method: str, params: dict | None = None) -> dict:
    token = (folder / "token").read_text().strip()
    with socket.create_connection(("127.0.0.1", 47821), timeout=60) as link:
        link.sendall(
            (
                json.dumps(
                    {"id": 1, "method": method, "params": params or {}, "token": token}
                )
                + "\n"
            ).encode()
        )
        reply = json.loads(link.makefile().readline())
    if not reply.get("ok"):
        raise RuntimeError(f"{method} {params}: {reply.get('error')}")
    return reply["result"]


def draw(folder: Path) -> None:
    """A man, six plates that slide off his arm, and the pieces on the floor."""
    chance = random.Random(4)
    bits = [
        (chance.uniform(-220, 200), chance.uniform(8, 60), chance.uniform(9, 22))
        for _ in range(48)
    ]
    pipe = subprocess.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{W}x{H}",
            "-r",
            "30",
            "-i",
            "-",
            "-c:v",
            "libx264",
            "-crf",
            "12",
            "-pix_fmt",
            "yuv420p",
            str(folder / "crash.mp4"),
        ],
        stdin=subprocess.PIPE,
    )
    for n in range(FRAMES):
        im = Image.new("RGB", (W, H), "#f0d8b0")
        d = ImageDraw.Draw(im)
        d.rectangle([0, 780, W, H], fill="#a8683c")
        lean = min(1, n / 25) * 26
        d.rounded_rectangle([170 + lean, 420, 290 + lean, 700], 30, fill="#23242e")
        d.ellipse([175 + lean, 300, 285 + lean, 420], fill="#f0c09a")
        for x in (200, 260):
            d.line([(x + lean / 2, 690), (x, 800)], fill="#23242e", width=24)
        d.line([(280 + lean, 460), (380 + lean, 470 + lean)], fill="#23242e", width=26)
        for k in range(6):
            t = max(0, n - 20 - 3 * k) / 30
            x, y = 390 + lean + 60 * t, 460 - 18 * k + lean + 900 * t * t
            if y < 790:
                d.ellipse(
                    [x - 62, y - 10, x + 62, y + 10],
                    fill="#ffffff",
                    outline="#7a8ca0",
                    width=3,
                )
            else:
                for bx, up, r in bits[8 * k : 8 * k + 8]:
                    s = min(1, t - 0.6) if t > 0.6 else 0
                    s = min(1, 3 * s)
                    bounce = 60 * s * (1 - s) * 4
                    px, py = 420 + bx * s, 800 + up - bounce
                    d.polygon(
                        [(px - r, py), (px + r, py - r / 2), (px + r / 3, py + r)],
                        fill="#ffffff",
                        outline="#7a8ca0",
                    )
        pipe.stdin.write(im.tobytes())
    pipe.stdin.close()
    pipe.wait()


def frames(path: Path) -> np.ndarray:
    raw = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(path),
            "-vf",
            "scale=135:240",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-",
        ],
        capture_output=True,
        check=True,
    ).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, 240, 135, 3).astype(int)


def main(folder: Path) -> None:
    def run(command: str, **params: object) -> dict:
        return call(folder, "engine.execute", {"command": command, "params": params})

    def export(name: str) -> np.ndarray:
        run(
            "file.exportMedia",
            path=str(folder / name),
            format="h264",
            crf=12,
            audio=False,
            wait=False,
        )
        while not all(job["finished"] for job in run("jobs.list")):
            time.sleep(0.5)
        return frames(folder / name)

    def shoot(name: str, seconds: float) -> None:
        run("view.zoomToSequence")
        run("playhead.set", seconds=seconds)
        time.sleep(3)
        for panel in ("Timeline", "Program"):
            shot = call(folder, "ui.screenshot", {"panel": panel})
            picture = (
                Path(shot["path"]).read_bytes()
                if "path" in shot
                else base64.b64decode(shot["pngBase64"])
            )
            (folder / f"{name}-{panel}.png").write_bytes(picture)

    draw(folder)
    item = run("file.import", paths=[str(folder / "crash.mp4")])["items"][0]
    item = item["id"] if isinstance(item, dict) else item
    run(
        "file.newSequence", name="take one", width=W, height=H, fps=30, video=1, audio=1
    )
    placed = run(
        "timeline.place", item=item, track="V1", seconds=0, insert=False, audio=False
    )
    before = export("before.mp4")
    shoot("before", 2.6)
    print(
        json.dumps(
            run(
                "clip.speedDuration",
                clips=[placed["clips"][0]],
                speed=100,
                reverse=True,
            )
        )[:300]
    )
    after = export("after.mp4")
    shoot("after", 2.6)
    n = min(len(before), len(after))
    print("frames", len(before), len(after))
    for shift in (-1, 0, 1):
        pairs = [(k, n - 1 - k + shift) for k in range(n) if 0 <= n - 1 - k + shift < n]
        off = [np.abs(after[a] - before[b]).mean() for a, b in pairs]
        print(
            "shift",
            shift,
            "mean difference of 255:",
            round(float(np.mean(off)), 3),
            "worst frame",
            round(float(max(off)), 3),
        )


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
