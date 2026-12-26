"""Writes V95's effects, the film's description for `assemble.py`, and CADCraft's picture with lines a phone shows.

    /opt/moody-tools/bin/python film.py <work folder holding cadcraft.png>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import soundfile
from PIL import Image, ImageFilter

RATE, END = 48000, 27.4

LINES = [
    (0.1, "This phone does not fit.", "this phone|does *not* fit"),
    (2.2, "The slot is seventy one. The phone is seventy eight.", "the slot is *71*.|the phone is *78*."),
    (5.5, "Change that one number.", "change that|*one number*"),
    (7.0, "The walls move. The feet move. So do the screw holes.", "*walls*. *feet*.|even the *screw holes*"),
    (10.4, "It was drawn with a rule, not just lines.", "drawn with a *rule*,|not just lines"),
    (12.95, "Here it is in CADCraft.", "here it is|in *CADCraft*"),
    (15.0, "A tablet? A hundred and sixty eight.", "a tablet?|*168*"),
    (18.6, "A cat? Two hundred and forty.", "a cat?|*240*"),
    (21.3, "What never fits at home? Type it in a chat, get a film like this.",
     "what never fits at home?|type it in a chat,|get a *film like this*"),
    (25.4, "moody dot tools.", "*moody.tools*"),
]
"""Each line's second, what is said, and what is shown."""


def effects(folder: Path) -> None:
    """A clunk, clicks, one ratchet tick for each millimeter the slot grows, a landing, and a purr."""
    rng = np.random.default_rng(95)
    sound = np.zeros(round(END * RATE))

    def add(at: float, wave: np.ndarray, level: float) -> None:
        start = round(at * RATE)
        part = sound[start:start + len(wave)]
        part += level * wave[:len(part)]

    def knock(at: float, pitch: float, level: float, ring: float = 30) -> None:
        tick = np.arange(round(0.25 * RATE)) / RATE
        add(at, np.sin(2 * np.pi * pitch * tick) * np.exp(-tick * ring)
            + 0.4 * rng.standard_normal(len(tick)) * np.exp(-tick * 200), level)

    for at, pitch, level in ((0.75, 150, 0.35), (0.95, 180, 0.12), (10.65, 420, 0.25), (10.72, 900, 0.12),
                             (17.6, 300, 0.3), (20.5, 95, 0.3)):
        knock(at, pitch, level)
    for start, stop, steps in ((6.9, 9.7, 8), (15.5, 17.2, 30), (18.7, 19.9, 24)):
        for i in range(steps):
            x = (i + 0.5) / steps
            # The inverse of smoothstep, so that a tick falls where the drawing steps.
            at = start + (stop - start) * (0.5 - np.sin(np.arcsin(1 - 2 * x) / 3))
            knock(at, 1400 + 500 * x, 0.07, 160)
    for at in (5.4, 12.9, 15.15, 18.3, 19.8):
        swoosh = np.convolve(rng.standard_normal(round(0.4 * RATE)), np.ones(24) / 24, "same")
        add(at, swoosh * np.sin(np.linspace(0, np.pi, len(swoosh))) ** 2, 0.18)
    time = np.arange(round((END - 20.8) * RATE)) / RATE
    purr = np.convolve(rng.standard_normal(len(time)), np.ones(160) / 160, "same")
    purr *= (0.5 + 0.5 * np.sin(2 * np.pi * 25 * time)) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * time))
    add(20.8, purr * np.minimum(1, time), 0.3)
    add(0, np.convolve(rng.standard_normal(len(sound)), np.ones(60) / 60, "same"), 0.012)
    soundfile.write(folder / "effects.wav", np.column_stack([sound, sound]), RATE, subtype="FLOAT")


def lines(folder: Path) -> None:
    """CADCraft's picture with each line made wider, which a phone's screen would otherwise lose."""
    Image.open(folder / "cadcraft.png").convert("RGB").filter(ImageFilter.MaxFilter(7)).resize(
        (1200, 800), Image.Resampling.LANCZOS).save(folder / "lines.png")


def main(folder: Path) -> None:
    """Writes the three files beside the solved shapes."""
    effects(folder)
    lines(folder)
    (folder / "film.json").write_text(json.dumps({
        "picture": "picture.mp4", "effects": "effects.wav", "voice": "af_heart", "speed": 1.08,
        "caption": {"font": "Archivo Black", "size": 58, "y": 1385},
        "lines": [{"at": at, "say": say, "show": show, **({"y": 1370, "size": 44} if show.count("|") > 1 else {})}
                  for at, say, show in LINES],
    }, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
