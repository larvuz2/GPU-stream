# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Give V26 an opening that shows the finished room and takes it apart, its first two seconds alone changed.

    /opt/moody-tools/bin/python undo.py V26.mp4 as-is.mp4 undo.mp4

The lit room holds for `HOLD` seconds, moving, then the film runs backward to
its floor plan by `LEAD` seconds, where the film goes on as it was. The labels
of the borrowed frames are covered with the flat color beside them, and the
film's first label is laid over the whole lead. Both files are encoded alike
and carry the film's own sound, so only the picture before `LEAD` differs.
"""

from __future__ import annotations

import subprocess
import sys

import cv2
import numpy as np

HOLD, LEAD, LIT, RATE = 0.7, 2.0, 14.27, 30
# The band the labels sit in
BAND = slice(285, 445)


def main() -> None:
    """Read the film, write it as it is and with the new lead."""
    source, plain, undone = sys.argv[1:]
    film = cv2.VideoCapture(source)
    frames = []
    while (read := film.read())[0]:
        frames.append(read[1])
    lead, hold = round(LEAD * RATE), round(HOLD * RATE)
    label = frames[RATE][BAND]
    rows, columns = np.nonzero(label.max(2) < 60)
    corners = (int(columns.min()), int(rows.min())), (int(columns.max()), int(rows.max()))
    pill, round_by = np.zeros(label.shape[:2], np.uint8), 18
    cv2.rectangle(pill, (corners[0][0] + round_by, corners[0][1] + round_by), (corners[1][0] - round_by, corners[1][1] - round_by), 1, -1)
    dark = cv2.dilate(pill, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * round_by + 1, 2 * round_by + 1)))[..., None]
    picked = [round(LIT * RATE) + index for index in range(hold)]
    picked += [round(at) for at in np.linspace(picked[-1], lead, lead - hold + 1)[1:]]
    opening = []
    for index in picked:
        frame = frames[index].copy()
        frame[BAND] = np.where(dark, label, np.median(frame[BAND, :12], axis=(0, 1)).astype(np.uint8))
        opening.append(frame)
    for out, cut in ((plain, frames), (undone, opening + frames[lead:])):
        height, width = cut[0].shape[:2]
        pipe = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{width}x{height}", "-r", str(RATE), "-i", "-", "-i", source,
             "-map", "0:v", "-map", "1:a", "-c:a", "copy", "-c:v", "libx264", "-crf", "23", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out],
            stdin=subprocess.PIPE)
        assert pipe.stdin
        for frame in cut:
            pipe.stdin.write(frame.tobytes())
        pipe.stdin.close()
        if pipe.wait():
            raise RuntimeError(f"ffmpeg could not write {out}")


if __name__ == "__main__":
    main()
