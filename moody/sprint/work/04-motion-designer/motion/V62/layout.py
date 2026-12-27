# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V62's scene beside this file: the fable, then the rooks, every picture on the word that names it."""

import json
from pathlib import Path

HERE = Path(__file__).parent
WORDS = json.loads((HERE / "timing.json").read_text())["words"]


def at(word: str, nth: int = 0) -> float:
    """The second at which the `nth` `word` is said, punctuation aside."""
    return [w["s"] for w in WORDS if w["w"].strip(".,?").lower() == word][nth]


def scene() -> dict:
    k = {
        "lab": at("in", 1) - 0.14,
        "drops": [
            at("rooks") - 0.05,
            at("family") - 0.2,
            at("did") + 0.05,
            at("lab") + 0.2,
        ],
        "grab": at("worm"),
        "four": at("two") - 0.16,
        "take1": at("first") + 0.05,
        "take2": at("second"),
        "ch": at("and", 1) - 0.14,
        "pick": at("water", 1),
        "mark": at("over") + 0.05,
        "cross": at("sawdust") + 0.15,
        "end": at("open") - 0.18,
        "hop": at("tools"),
    }
    els: list[dict] = [
        {"id": "story", "kind": "rooks", "at": "start", "until": "end", "k": k}
    ]

    def say(
        start: float, stop: float | str, text: str, size: int = 92, em: str = "accent"
    ) -> None:
        els.append(
            {
                "id": f"c{len(els)}",
                "kind": "phrase",
                "at": {"time": round(start, 3)} if start else "start",
                "until": {"time": round(stop, 3)} if isinstance(stop, float) else stop,
                "text": text,
                "box": [0.075, 0.14, 0.80, 0.29],
                "case": "keep",
                "arrive": "rise",
                "em_arrive": "pop",
                "em_color": em,
                "sound": "none",
                "size": size,
                "pos": "middle",
            }
        )

    say(0, at("so") - 0.08, "A thirsty *crow*|can't reach the water.")
    say(
        at("so") - 0.04,
        at("could") - 0.08,
        "So she drops in *stones*,|and it *climbs*.",
    )
    say(at("could") - 0.04, k["lab"], "Could a *real* bird|do that?", 112)
    say(
        k["lab"] + 0.12,
        at("did") - 0.08,
        "In 2009, *rooks*,|birds of the crow family,",
        84,
    )
    say(at("did") - 0.04, k["four"], "did it in a lab, to reach|a floating *worm*.", 84)
    say(k["four"] + 0.12, at("the", 2) - 0.08, "Two managed on|their *first* try,")
    say(at("the", 2) - 0.04, k["ch"], "the other two|on their *second*.")
    say(k["ch"] + 0.12, k["end"], "And they picked *water*|over sawdust.", 88, "water")
    say(k["end"] + 0.12, "end", "Open|*moody.tools*", 128)
    return {
        "style": "rooks",
        "size": "1080x1920",
        "fps": 30,
        "voice": "voice.wav",
        "voice_start": 0,
        "tail": 1.6,
        "timing": "timing.json",
        "sounds": "synth",
        "elements": els,
    }


if __name__ == "__main__":
    (HERE / "scene.json").write_text(json.dumps(scene(), indent=1) + "\n")
