# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Give the rendered pairs their drawn letters, and make a wordless sheet of each film for the readers."""

import json
import subprocess
from pathlib import Path

letters = json.loads(Path("letters.json").read_text())  # which letter the marked version got
Path("out").mkdir(exist_ok=True)
Path("read").mkdir(exist_ok=True)
jobs = []
for name, marked in letters.items():
    for letter in "AB":
        source = f"motion/{name}-{2 if letter == marked else 1}"
        film = f"{source}/{Path(source).name}.mp4"
        jobs.append(subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-i", film, "-map_metadata", "-1", "-c:v", "libx264", "-crf", "20", "-threads", "1", "-pix_fmt", "yuv420p",
                                      "-c:a", "copy", "-movflags", "+faststart", f"out/{name}-{letter}.mp4"]))  # fmt: skip
        jobs.append(subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-i", film, "-threads", "1", "-vf", "fps=2,crop=1080:1130:0:420,scale=300:-1,pad=iw+8:ih+8:4:4:black,tile=7x4", "-frames:v", "1", f"read/{name}-{letter}.png"]))
raise SystemExit(max(job.wait() for job in jobs))
