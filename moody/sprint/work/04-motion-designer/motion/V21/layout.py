# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V21's scene beside this file: three words on three fields, a countdown to guess in, then the old meaning."""

import json
from pathlib import Path

from PIL import ImageFont

BLACK = "/usr/share/fonts/truetype/archivo-black/ArchivoBlack-Regular.ttf"
MID = 505
"""The middle of what a phone shows clear of its side buttons, px."""


def cue(word: str, off: int = 0, nth: int = 0) -> dict:
    """A cue on the `nth` time `word` is said, `off` frames from it."""
    return {"word": word, "off": off, "nth": nth}


def fit(words: str, largest: int, wide: int = 870) -> int:
    """The type size at which the longest line of `words` is no wider than `wide`."""
    font = ImageFont.truetype(BLACK, 100)
    return min(
        largest,
        int(100 * wide / max(font.getlength(line) for line in words.split("\n"))),
    )


def scene() -> dict:
    """The whole scene, every change on the word that calls for it."""
    els: list[dict] = []

    def add(id: str, kind: str, at, until="end", **more) -> None:
        els.append({"id": id, "kind": kind, "at": at, "until": until, **more})

    def text(
        id: str,
        at,
        until,
        words: str,
        y: int,
        size: int,
        color: str = "ink",
        arrive: str = "pop",
        **more,
    ) -> None:
        add(
            id,
            "text",
            at,
            until,
            text=words,
            screen=[MID / 1080, y / 1920],
            size=fit(words, size),
            color=color,
            font="title",
            align="center",
            arrive=arrive,
            leave="cut",
            **more,
        )

    def big(id: str, at, until, word: str, top: int, bottom: int, color: str) -> None:
        add(
            id,
            "phrase",
            at,
            until,
            text=word,
            layout="stack",
            color=color,
            arrive="slam",
            leave="cut",
            box=[95 / 1080, top / 1920, 915 / 1080, bottom / 1920],
        )

    rounds = (
        (
            "TERRIFIC",
            "now: great",
            "TERRIFYING",
            "it caused terror",
            "terrific",
            "egregious",
            "terrifying",
        ),
        (
            "EGREGIOUS",
            "now: awful",
            "OUTSTANDING",
            "standing out\nfrom the flock",
            "egregious",
            "sophisticated",
            "outstanding",
        ),
        (
            "SOPHISTICATED",
            "now: refined",
            "IMPURE",
            "mixed with\ncheaper stuff",
            "sophisticated",
            "which",
            "impure",
        ),
    )
    first = cue("terrific", -4)

    text("h1", "start", first, "USED TO MEAN", 360, 82, arrive="none")
    text("h2", "start", first, "THE OPPOSITE", 480, 96, "accent", arrive="none")
    for i, word in enumerate(("TERRIFIC", "EGREGIOUS", "SOPHISTICATED")):
        y = 800 + i * 260
        text(f"up{i}", i * 7, cue("opposite", -3), word, y, 150, arrive="slam")
        text(
            f"down{i}",
            cue("opposite", -3),
            first,
            word,
            y,
            150,
            "accent",
            arrive="slam",
            angle=180,
        )

    fields = {1: ("sheet", "on-sheet", "accent"), 2: ("accent", "paper", "ink")}
    for i, (word, now, old, note, start, stop, answer) in enumerate(rounds):
        begin, end, told = cue(start, -4), cue(stop, -4), cue(answer, -3)
        back, ink, hot = fields.get(i, (None, "ink", "accent"))
        if back:
            add(
                f"field{i}",
                "backdrop",
                begin,
                end,
                color=back,
                arrive="cut",
                sound="none",
            )
        big(f"w{i}", begin, told, word, 270, 690, ink)
        text(
            f"m{i}",
            (cue(start, 12), cue("awful", 0), cue("high", -3))[i],
            told,
            now,
            750,
            96,
            ink,
        )
        ask = cue(answer, -36)
        text(
            f"q{i}",
            (cue(start, 22), cue("before", -3), cue("and", -3, 1))[i],
            ask,
            "?",
            1160,
            660,
            hot,
        )
        for n, off in enumerate((-36, -25, -14)):
            text(
                f"c{i}{n}",
                cue(answer, off),
                cue(answer, off + 11) if n < 2 else told,
                str(3 - n),
                1160,
                660,
                hot,
            )
        turns = (35, 90, 145)
        for n, angle in enumerate(turns):
            text(
                f"turn{i}{n}",
                cue(answer, -3 + 2 * n),
                cue(answer, -1 + 2 * n),
                word,
                700,
                220,
                ink,
                arrive="none",
                angle=angle,
            )
        text(
            f"over{i}",
            cue(answer, 3),
            end,
            word,
            370,
            120,
            ink,
            arrive="none",
            angle=180,
        )
        text(f"was{i}", cue(answer, 3), end, "it meant", 600, 96, ink)
        big(f"a{i}", cue(answer, 3), end, old, 720, 1300, hot)
        text(
            f"why{i}",
            (cue(answer, 8), cue("standing", -3), cue("mixed", -3))[i],
            end,
            note,
            1420,
            110,
            ink,
        )

    which, make = cue("which", -4), cue("make", -4)
    text("which", which, make, "WHICH ONE\nFOOLED\nYOU?", 660, 200, arrive="slam")
    for i, word in enumerate(("TERRIFIC", "EGREGIOUS", "SOPHISTICATED")):
        text(
            f"again{i}",
            cue("which", 4 + i * 5),
            make,
            word,
            1100 + i * 140,
            130,
            "accent",
        )
    text("cta", make, "end", "MAKE YOUR\nOWN WORD\nVIDEO AT", 660, 170, arrive="slam")
    text(
        "url",
        cue("moody", -3),
        "end",
        "moody.tools",
        1180,
        190,
        "accent",
        arrive="slam",
    )

    def view(at, zoom: float, dur: int = 1) -> dict:
        return {
            "at": at,
            "view": {"at": [540, 960], "zoom": zoom},
            "dur": dur,
            "ease": "linear",
        }

    return {
        "size": "1080x1920",
        "fps": 30,
        "voice": "voice.wav",
        "timing": "timing.json",
        "voice_start": 0,
        "tail": 0.9,
        "music": None,
        "sounds": "synth",
        "style": "words",
        "cast": {},
        "world": {},
        "beats": [
            {"at": "start", "title": "Hook"},
            {"at": cue("terrific"), "title": "One"},
            {"at": cue("egregious"), "title": "Two"},
            {"at": cue("sophisticated"), "title": "Three"},
            {"at": cue("make"), "title": "Make yours"},
        ],
        "camera": [
            view("start", 1.0),
            *(
                move
                for start, *_, answer in rounds
                for move in (
                    view(cue(start, -4), 1.0),
                    view(cue(answer, 8), 1.012, 24),
                    view(cue(answer, 34), 1.028, 40),
                )
            ),
            view(cue("which", -4), 1.0),
            view(cue("make"), 1.04, 60),
        ],
        "elements": els,
    }


if __name__ == "__main__":
    (Path(__file__).parent / "scene.json").write_text(json.dumps(scene(), indent=1))
