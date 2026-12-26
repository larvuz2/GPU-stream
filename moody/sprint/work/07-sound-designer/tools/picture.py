# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Puts a card's final sound, unchanged, onto its maker's redrawn picture.

    python3 picture.py CARD SEAT

For a change of picture that moves nothing in time: both streams are copied. The `.json` takes the maker's claims
and keeps this seat's credits and remake command. A picture of another length raises.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

MEDIA = Path(__file__).resolve().parent.parent / "media"


def shown(spec: str) -> bytes:
    """A file as it stands on a fetched branch."""
    return subprocess.run(["git", "show", spec], check=True, capture_output=True, cwd=MEDIA).stdout


def length(video: Path) -> float:
    """The picture's seconds."""
    return float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration",
                                 "-of", "csv=p=0", str(video)], check=True, capture_output=True, text=True).stdout)


def main() -> None:
    """Copies the sound across and writes the `.json`."""
    card, seat = sys.argv[1:3]
    source = f"origin/claude/sprint-{seat}:moody/sprint/work/{seat}/media/{card}"
    out, record = MEDIA / f"{card}.mp4", MEDIA / f"{card}.json"
    with tempfile.TemporaryDirectory() as folder:
        picture, mixed = Path(folder) / "picture.mp4", Path(folder) / "mixed.mp4"
        picture.write_bytes(shown(f"{source}.mp4"))
        if abs(length(picture) - length(out)) > 0.05:
            raise SystemExit(f"{card}: the new picture has another length, so it needs a new mix")
        subprocess.run(["ffmpeg", "-v", "error", "-i", str(picture), "-i", str(out), "-map", "0:v:0", "-map", "1:a:0",
                        "-c", "copy", "-movflags", "+faststart", str(mixed)], check=True)
        out.write_bytes(mixed.read_bytes())
    new, old = json.loads(shown(f"{source}.json")), json.loads(record.read_text(encoding="utf-8"))
    new.update({key: old[key] for key in ("credits", "remake", "sound") if key in old})
    record.write_text(json.dumps(new, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
