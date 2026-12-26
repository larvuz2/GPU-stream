# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""One word, large, that slams in and then does what it means."""

from __future__ import annotations

import math

import numpy as np

from motionkit import core
from motionkit.elements import Ctx, Element, Impulse, kind

ACTS = {"none": 0, "grow": 30, "shrink": 20, "split": 14, "fall": 24}
"""Every act and the frames it takes, unless the element says otherwise."""


def _word(ctx: Ctx, el: Element) -> np.ndarray:
    """The word cropped to its ink, as wide as `wide`."""
    role = ctx.font(el, "title")
    size = int(200 * float(el.get("wide", 840)) / core.text_width(str(el["text"]).upper(), role, 200))
    piece = core.text_piece(str(el["text"]).upper(), role, min(size, int(el.get("size", 330))), ctx.color(el.get("color", "accent")))
    rows = np.where(piece[..., 3].max(axis=1) > 8)[0]
    return piece[rows[0] : rows[-1] + 1]


def _impulses(el: Element, scene) -> list[Impulse]:
    """The same hit as a slam's, whatever the word goes on to do."""
    return [Impulse("shake", el.at, 10, 14.0), Impulse("punch", el.at + 2, 30, 1.05)]


@kind(arrive="slam", sound="slap", fixed=False, text=True, required=("text",), impulses=_impulses, busy=lambda el, scene: [(el.at, el.at + 45)])
def act(ctx: Ctx, el: Element) -> None:
    """A word that slams in at `screen` and, `wait` frames later, acts.

    Fields: `text`; `act` (`none`, `grow`, `shrink`, `split`, `fall`); `wait` (6); `dur`; `wide` (px, 840); `size` (the
    largest type, 330); `color` (`accent`); `floor` (how far a falling word drops, px, 520).
    """
    word = ctx.piece(("act", el.id), lambda: _word(ctx, el))
    how = str(el.get("act", "none"))
    age = ctx.f - el.at
    t = core.clamp01((age - int(el.get("wait", 6))) / max(1, int(el.get("dur", ACTS[how]))))
    slam, seen, _, _ = ctx.arrival(el)
    x, y = ctx.screen(el)
    h, w = word.shape[:2]
    if how == "split":
        half, gone = h // 2, core.ease_out_back(t) if t else 0.0
        for part, side in ((word[:half], -1), (word[half:], 1)):
            at = y + side * (half / 2 + 62 * gone) * slam
            box = core.composite(ctx.canvas, part, x + side * 46 * gone, at, scale=slam, angle=-3.5 * gone * side, opacity=seen)
            ctx.mark(el, box, True)
        return
    turn, scale, anchor = 0.0, slam, (0.5, 0.5)
    if how == "grow":
        # It is small from its first frame, so it comes in quietly and the slam's own scale is not used.
        scale = 0.16 + 0.84 * core.ease_out_back(core.clamp01(age / ACTS["grow"]), 1.2)
    elif how == "shrink":
        scale = slam * (1 - 0.8 * core.smoothstep(t))
    elif how == "fall" and t > 0:
        # Hung by its left end first, then loose: the drop goes with the square of time and bounces once.
        swing, drop = core.clamp01(t / 0.45), core.clamp01((t - 0.35) / 0.65)
        turn = 24 * core.ease_in(swing, 2) - 13 * core.smoothstep(drop)
        fallen = min(1.0, (drop / 0.72) ** 2) - (0.09 * math.sin(math.pi * (drop - 0.72) / 0.28) if drop > 0.72 else 0.0)
        y += fallen * float(el.get("floor", 520))
    ctx.mark(el, core.composite(ctx.canvas, word, x, y, scale=scale, angle=turn, opacity=seen, anchor=anchor), True)


KINDS = {"act": act}
