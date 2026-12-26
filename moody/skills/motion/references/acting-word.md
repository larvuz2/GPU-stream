<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# A word that does what it means

In a Bold Words video (`words`), a large word can act: "grow" grows, "shrinks" shrinks, "half" breaks in two,
"fall" falls. It is a kind of the project's own style, below, since the ready-made one has only arrivals.

## When

- **Only a word that names a movement or a size**, and only the act it names. A word acting against its
  meaning, or a word with no movement in it ("trust", "money"), stays a `phrase` or a `slam`.
- **On the word a line turns on**, alone on its own line under the rest of the sentence.
- **Not on every line.** Keep at least one line in the video that only stands there: by the fourth act in a row it tires.
- **Whole first.** The word stands complete for half a second before it acts (`wait`, 15 frames at 30 a second), so the
  line has to leave it time: about a second and a half from the word to the next line. Where the voice leaves less,
  shorten `wait` to no less than 10 and `dur` a little, or let the word only stand. (`grow` is the exception: it arrives small, and stands afterwards.)
- **Without a voice**, `cutroom motion time --seconds N` spreads the words evenly and gives the acting ones no room, the last one least of all. Move the times in
  `timing.json` by hand until each has its second and a half.
- **The word is the largest thing on the screen** once it has grown, and before it shrinks. Where the rest of the line comes out as large, make that smaller.
- **In the middle of a sentence** ("say *less* than you can do") the word stands between the two parts of the line, in reading order.
- **Leave `split` between the letters.** A word cut across its middle looks cleverer on a still and cannot be read: a reviewer comparing the two ways could read both halves here, and neither strip there.
- **Never end the video on a shrunk word.** It leaves an empty screen. A fall is a good last picture.

## The kind

Run it in the project folder. `style new` starts a style on `words`; the code replaces its `.py`.

```sh
cutroom motion style new acts --base words --code
cat > motion/styles/acts.py <<'EOF'
import math

import numpy as np

from motionkit import core
from motionkit.elements import Ctx, Element, Impulse, kind

ACTS = {"grow": 30, "shrink": 20, "split": 14, "fall": 24}  # the frames each takes


def word_piece(ctx: Ctx, el: Element) -> np.ndarray:
    """The word cropped to its ink, as wide as `wide`."""
    text, role = str(el["text"]).upper(), ctx.font(el, "title")
    size = int(200 * float(el.get("wide", 840)) / core.text_width(text, role, 200))
    piece = core.text_piece(text, role, min(size, int(el.get("size", 330))), ctx.color(el.get("color", "accent")))
    rows = np.where(piece[..., 3].max(axis=1) > 8)[0]
    return piece[rows[0] : rows[-1] + 1]


def hit(el: Element, scene) -> list[Impulse]:
    """The shake and the punch of a slam."""
    return [Impulse("shake", el.at, 10, 14.0), Impulse("punch", el.at + 2, 30, 1.05)]


@kind(arrive="slam", sound="slap", fixed=False, text=True, required=("text", "act"), impulses=hit, busy=lambda el, scene: [(el.at, el.at + 45)])
def act(ctx: Ctx, el: Element) -> None:
    """A word that slams in at `screen`, stands, and acts. Fields: `text`; `act` (`grow`, `shrink`, `split`, `fall`);
    `wait` (frames it stands first, 15); `dur`; `wide` (px, 840); `size` (the largest type, 330); `color` (`accent`);
    `floor` (how far a falling word drops, px, 520)."""
    word, how, age = ctx.piece(("act", el.id), lambda: word_piece(ctx, el)), str(el["act"]), ctx.f - el.at
    t = core.clamp01((age - int(el.get("wait", 15))) / max(1, int(el.get("dur", ACTS[how]))))
    scale, seen, _, _ = ctx.arrival(el)
    x, y = ctx.screen(el)
    if how == "split":  # broken between two letters, so that every letter stays whole
        width = word.shape[1]
        gaps = [c for c in np.where(word[..., 3].max(axis=0) <= 8)[0] if width / 4 < c < width * 3 / 4]
        cut = int(min(gaps, key=lambda c: abs(c - width / 2), default=width // 2))
        gone = core.ease_out_back(t) if t else 0.0
        for part, side, middle in ((word[:, :cut], -1, (cut - width) / 2), (word[:, cut:], 1, cut / 2)):
            box = core.composite(ctx.canvas, part, x + (middle + side * 34 * gone) * scale, y + side * 16 * gone, scale=scale, angle=5 * gone * side, opacity=seen)
            ctx.mark(el, box, True)
        return
    turn = 0.0
    if how == "grow":  # small from its first frame: growing is its arrival, and it stands afterwards
        scale = 0.16 + 0.84 * core.ease_out_back(core.clamp01(age / int(el.get("dur", ACTS["grow"]))), 1.2)
    elif how == "shrink":
        scale *= 1 - 0.62 * core.smoothstep(t)
    elif t > 0:  # hung by one end, then loose, and one bounce
        swing, drop = core.clamp01(t / 0.45), core.clamp01((t - 0.35) / 0.65)
        turn = 24 * core.ease_in(swing, 2) - 13 * core.smoothstep(drop)
        fallen = min(1.0, (drop / 0.72) ** 2) - (0.09 * math.sin(math.pi * (drop - 0.72) / 0.28) if drop > 0.72 else 0.0)
        y += fallen * float(el.get("floor", 520))
    ctx.mark(el, core.composite(ctx.canvas, word, x, y, scale=scale, angle=turn, opacity=seen), True)


KINDS = {"act": act}
EOF
```

In the scene, the rest of the line is a `phrase` in the upper part of the frame, and the word stands under it:

```json
[
  {"id": "a1", "kind": "phrase", "at": {"word": "now"}, "until": {"word": "do", "off": -3}, "text": "Now break it in",
   "box": [0.075, 0.17, 0.88, 0.35], "size": 150},
  {"id": "a2", "kind": "act", "at": {"word": "half", "off": -2}, "until": {"word": "do", "off": -3}, "text": "half.",
   "act": "split", "screen": [0.478, 0.44], "wide": 740}
]
```

`split` and `fall` turn the word, so give them a `wide` of 740 to stay inside the margins. A falling word needs the
lower half of the frame empty. Then `check`, and look at the word at its cue, 14 frames after it, and 45 after it
(`cutroom motion stills motion/NAME --at ...`): whole, whole, and done.
