# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Bold Words: heavy type on a dark field, each word landing as it is said, the strong ones bigger and in the accent.

The world is the frame itself, a near-black field lit a little at its
center, with film grain and light dust; the camera breathes over it, and
punches and shakes on the strong words. Everything else is type:

- `phrase`: a few words laid out to fill the safe area, each arriving on
  the frame it is spoken. Its words find their own cues: the phrase's `at`
  names the first, and each next word of its text is looked for in the
  timing a few words on (a word not found is placed between its
  neighbors). `*word*` marks emphasis (the accent, bigger, slammed rather
  than popped) and `|` breaks a line. Three layouts: `fill` (balanced lines
  at one size, the largest that fits), `stack` (each line sized to the full
  width, in the condensed display face), and `line`.
- `slam`: a short line hitting the screen full width with a shake and a
  flash of the accent.
- `typed`: a line typed in the typewriter face as it is said, with a caret.
- `counter`: a big number counting up to its value, with a line under it.
- `label`: a small accent tag ("HOT TAKE", "PART 2").

A layout is found by trying every number of lines and every place to break
them (every split up to twelve words, the narrowest per line count beyond),
at a reference size, and scaling the best to the box: few words make very
large type and many words smaller, never a size the box does not hold. A
`fill` split is scored by the size it allows and by how it reads: a short
word left alone on a line ("UP", "OF"), a line ending on an article or a
preposition that belongs to the next, and lines of very different lengths
each cost a little, and an emphasized word on a line of its own gains a
little. Lines are spaced by the cap height, since the type is in capitals,
so stacks sit tight as print does. A stack, and typed lines, align as a
`block`: the lines flush left, the block centered in the box (in a
horizontal frame a stack's block sits in the middle, not against the left
margin).

Every block keeps inside the frame's one safe margin (`core.safe_box`:
`core.SAFE_MARGIN` of the short side from each edge, and a vertical frame's
platform bands): the box a block lays out in is the safe area drawn toward
the frame's center (`ROOM`), so a punch or the breathing camera does not
carry it over, and below any label shown at the same time. What a settled
word reaches with its mark (`reach`: a highlight block with its tilt, an
underline, a caret) is measured after the layout, and the layout is made
again in a box made smaller by what crossed, until nothing does; the block
scales down rather than crossing the margin. Each word, highlight, and
underline is marked by the ink it covers, which is what `check` holds to
the margin.

Motion is smooth (on ones, no boil): kinetic type reads as a designed piece,
not a hand-made one, and the breathing camera keeps every frame moving.

`draft(timing, size, name)` makes a whole scene from the timing alone:
phrases split at pauses and punctuation, the strongest word of each
emphasized, layouts and marks varied, slams for one-word punches, counters
for numbers, and beats at sentences.
"""

from __future__ import annotations

import functools
import re
from typing import Any, NamedTuple, Sequence

import numpy as np

from .. import core
from ..core import Box, Palette, Style
from ..elements import Ctx, Element, Impulse, SoundEvent, kind, turned_half
from ..spec import DEFAULTS, norm
from ..timing import fake_timing

PALETTE = Palette(
    {
        "paper": "#141414",
        "ink": "#F3F0E8",
        "accent": "#FF4F79",
        "muted": "#7A766E",
        "sheet": "#F3F0E8",
        "on-sheet": "#141414",
    }
)
REF = 100
EM = 1.3
GAP = 0.2
# Typed lines are in lowercase, whose ascenders and descenders need more room between lines
TYPED_GAP = 0.5
STOPWORDS = set(
    """a an the and or but so of to in on at by for with from as is are was were be been being it its it's this that these
    those i you he she we they me him her us them my your his our their not no do does did have has had will would can could
    should just than then there here what when where who how why which if into out up down over about very really all any
    some more most such only own same too also yet still even one i'm you're we're they're don't doesn't didn't isn't aren't
    wasn't weren't won't can't let's that's there's here's what's""".split()
)
# Words that lean on the word after them, so a line ending on one reads broken
LEANING = {"a", "an", "the", "of", "to", "for", "and", "or", "in", "on", "at", "by", "with", "from", "into", "my", "your", "our", "their", "his", "her", "its"}
ORPHAN = 0.85
LEAN = 0.93
EM_ALONE = 1.04
EXHAUSTIVE = 12
# What each line past the first costs a `fill` split, as a share of its size
LINE_COST = 0.04
# The share of the safe area a block lays out in, toward the frame's center: room for a punch and the camera's breathing
ROOM = 0.92
# A highlight block's padding round its word, in sizes, its tilt in degrees, and its rough edge in px
BOX_PAD = (0.12, 0.14)
BOX_TILT = 1.5
BOX_ROUGH = 3.0
# A typed line's caret: its gap after the last letter and its width, in sizes
CARET = (0.08, 0.5)


class Token(NamedTuple):
    """A word of a phrase as drawn: its text, whether it is emphasized, and whether a line breaks before it."""

    text: str
    em: bool
    brk: bool = False


class Placed(NamedTuple):
    """A laid-out word: its text, size, face, left edge, baseline, width, cap height, and whether it is emphasized."""

    text: str
    size: int
    role: str
    x: float
    baseline: float
    width: float
    cap: float
    em: bool
    line: int


def parse(text: str, case: str = "upper") -> list[Token]:
    """A phrase's words: `*a b*` emphasizes, `|` breaks a line; capitals unless `case` is `keep`.

    Punctuation outside a mark stays with its word and the mark is still
    read (`*shifts*.` is an emphasized `SHIFTS.`), so no asterisk is drawn.
    """
    out: list[Token] = []
    em = False
    brk = False
    for raw in re.findall(r"\||[^\s|]+", str(text)):
        if raw == "|":
            brk = True
            continue
        # Punctuation may stand outside the marks ("*shifts*.", "(*really*)"); the marks are found inside it
        lead, star_in, body, star_out, trail = re.fullmatch(r"([^\w*]*)(\*?)(.*?)(\*?)([^\w*]*)", raw, re.S).groups()
        starts, ends = bool(star_in), bool(star_out) and bool(body or star_in)
        word = lead + body.strip("*") + trail
        if not word.strip():
            continue
        this_em = em or starts
        if starts and not ends:
            em = True
        if ends and not starts:
            em = False
        out.append(Token(word.upper() if case == "upper" else word, this_em or (starts and ends), brk))
        brk = False
    return out


@functools.lru_cache(maxsize=4096)
def measure(text: str, role: str, size: int) -> float:
    """A word's advance width at a size."""
    return core.text_width(text, role, size)


@functools.lru_cache(maxsize=64)
def cap_ratio(role: str) -> float:
    """A face's cap height as a fraction of its size."""
    f = core.font(role, 200)
    left, top, right, bottom = f.getbbox("H", anchor="ls")
    return max(0.4, -top / 200)


def _breaks(widths: Sequence[float], space: float, lines: int, forced: set[int]) -> list[list[int]] | None:
    """The split of words into `lines` lines whose widest is narrowest, keeping every forced break."""
    n = len(widths)
    if lines > n:
        return None
    best: dict[tuple[int, int], tuple[float, list[list[int]]]] = {}

    def width(i: int, j: int) -> float:
        return sum(widths[i:j]) + space * (j - i - 1)

    def solve(i: int, k: int) -> tuple[float, list[list[int]]] | None:
        if (i, k) in best:
            return best[(i, k)]
        if k == 1:
            if any(b > i and b < n for b in forced):
                return None
            res = (width(i, n), [list(range(i, n))])
            best[(i, k)] = res
            return res
        result = None
        for j in range(i + 1, n - k + 2):
            if any(b > i and b < j for b in forced):
                break
            rest = solve(j, k - 1)
            if rest is None:
                continue
            w = max(width(i, j), rest[0])
            if result is None or w < result[0] - 1e-6:
                result = (w, [list(range(i, j))] + rest[1])
        if result is not None:
            best[(i, k)] = result
        return result

    found = solve(0, lines)
    return found[1] if found else None


def _every_split(n: int, forced: set[int], most: int) -> list[list[list[int]]]:
    """Every way to break `n` words into at most `most` lines that keeps the forced breaks; for short phrases only."""
    optional = [i for i in range(1, n) if i not in forced]
    out = []
    for bits in range(1 << len(optional)):
        cuts = sorted(forced | {b for k, b in enumerate(optional) if bits >> k & 1})
        if len(cuts) + 1 > most:
            continue
        bounds = [0, *cuts, n]
        out.append([list(range(bounds[i], bounds[i + 1])) for i in range(len(bounds) - 1)])
    return out


def reading(groups: Sequence[Sequence[int]], tokens_: Sequence[Token], widths: Sequence[float], space: float) -> float:
    """How well a split of words into lines reads, as a factor on its size: orphans, leaning ends, and ragged lines cost; an emphasized word alone gains."""
    if len(groups) < 2:
        return 1.0
    factor = 1.0
    for k, g in enumerate(groups):
        if len(g) == 1:
            t = tokens_[g[0]]
            if t.em:
                factor *= EM_ALONE
            elif len(norm(t.text)) <= 3:
                factor *= ORPHAN
        if k < len(groups) - 1 and norm(tokens_[g[-1]].text) in LEANING and not tokens_[g[-1] + 1].brk:
            factor *= LEAN
    line_w = [sum(widths[i] for i in g) + space * (len(g) - 1) for g in groups]
    ratio = min(line_w) / max(max(line_w), 1e-6)
    return factor * (0.9 + 0.1 * min(1.0, ratio / 0.45))


def layout(
    tokens_: Sequence[Token],
    role: str,
    box: Box,
    mode: str = "fill",
    align: str = "center",
    largest: float = 190,
    pos: float = 0.5,
    em_scale: float = EM,
    readable: bool = True,
    tail: float = 0.0,
    gap: float = GAP,
    em_pad: float = 0.0,
) -> list[Placed]:
    """Words placed to fill a box: the line count and breaks that let the type be largest and read best, at `pos` of the box's height.

    `align` is `center`, `left`, `right`, or `block` (lines flush left,
    the block centered). `readable=False` scores a split by its size alone,
    for a slam, where the biggest type is the point. `tail` is room kept
    after every line, in sizes (a typed line's caret, which ends each line
    while it is typed); `gap` the space
    between lines, in sizes (capitals sit tight; lowercase needs more);
    `em_pad` the room kept each side of an emphasized word, in sizes (for a
    highlight block, which would otherwise touch its neighbors).

    The split is chosen from widths measured once at a reference size and
    scaled, but a word is set at a whole pixel size, and hinted advances do
    not scale evenly: set, a row can run a pixel or two past the width its
    planned size fit, in any face. The set rows are measured again and the
    type shrunk until every row, its caret room included, fits the box.
    """
    if not tokens_:
        return []
    n = len(tokens_)
    forced = {i for i, t in enumerate(tokens_) if t.brk and i > 0}
    scales = [em_scale if t.em else 1.0 for t in tokens_]
    widths = [measure(t.text, role, REF) * s for t, s in zip(tokens_, scales)]
    pads = [em_pad * REF * s if t.em else 0.0 for t, s in zip(tokens_, scales)]
    widths = [w + 2 * pad for w, pad in zip(widths, pads)]
    space = measure(" ", role, REF) * 0.95
    cap = cap_ratio(role)
    candidates = []
    if mode == "line":
        splits = [[list(range(n))]]
    elif n <= EXHAUSTIVE:
        splits = _every_split(n, forced, 8)
    else:
        splits = [g for g in (_breaks(widths, space, lines, forced) for lines in range(1, min(n, 8) + 1)) if g is not None]
    for groups in splits:
        lines = len(groups)
        if mode == "stack":
            sizes = []
            for g in groups:
                w = sum(widths[i] for i in g) + space * (len(g) - 1) + tail * REF
                sizes.append(min(largest * 1.9, REF * box.w / max(w, 1)))
            total = sum(s * cap for s in sizes) + sum(s * gap for s in sizes[1:])
            k = min(1.0, box.h / max(total, 1))
            sizes = [s * k for s in sizes]
            score = min(sizes) * (1 - 0.06 * abs(lines - 3)) if lines > 1 else min(sizes) * 0.8
            candidates.append((score, lines, groups, sizes))
        else:
            line_w = max(sum(widths[i] for i in g) + space * (len(g) - 1) for g in groups) + tail * REF
            line_h = [cap * REF * max(scales[i] for i in g) for g in groups]
            total_h = sum(line_h) + gap * REF * (len(groups) - 1)
            size = min(largest, REF * min(box.w / line_w, box.h / total_h))
            score = size * (1 - LINE_COST * (lines - 1)) * (reading(groups, tokens_, widths, space) if readable else 1.0)
            candidates.append((score, lines, groups, [size] * len(groups)))
    if not candidates:
        return []
    _, _, groups, sizes = max(candidates, key=lambda c: (c[0], -c[1]))
    for _ in range(8):
        rows = []
        for g, size in zip(groups, sizes):
            sz = [max(8, int(round(size * scales[i]))) for i in g]
            ws = [measure(tokens_[i].text, role, s) for i, s in zip(g, sz)]
            ps = [em_pad * s if tokens_[i].em else 0.0 for i, s in zip(g, sz)]
            sp = measure(" ", role, int(size)) * 0.95
            rows.append((g, sz, ws, sp, cap * max(sz), ps))
        total = sum(r[4] for r in rows) + sum(gap * max(r[1]) for r in rows[1:])
        # Each row's advance: its words, their emphasis room, and its spaces
        advances = [sum(ws) + 2 * sum(ps) + sp * (len(g) - 1) for g, _, ws, sp, _, ps in rows]
        over = max(total / max(box.h, 1.0), *((adv + tail * max(r[1])) / max(box.w, 1.0) for adv, r in zip(advances, rows)))
        if over <= 1:
            break
        sizes = [min(size / over, size - 1) for size in sizes]
    placed: list[Placed] = []
    y = box.y0 + (box.h - total) * pos
    block_w = max(advances)
    for line, (g, sz, ws, sp, row_cap, ps) in enumerate(rows):
        if line:
            y += gap * max(sz)
        y += row_cap
        row_w = advances[line]
        if align == "block":
            x = box.cx - block_w / 2
        else:
            x = box.x0 if align == "left" else box.x1 - row_w if align == "right" else box.cx - row_w / 2
        for i, s, w, pad in zip(g, sz, ws, ps):
            x += pad
            placed.append(Placed(tokens_[i].text, s, role, x, y, w, cap * s, tokens_[i].em, line))
            x += w + pad + sp
    return placed


def _label_height(size: float, role: str) -> float:
    """A label's height at a size in a font role, its padding included."""
    return cap_ratio(role) * size + 2 * int(size * 0.16) + size * 0.18


def label_room(ctx: Ctx, el: Element) -> float:
    """The height kept free at the top of an element's box for a label shown at the same time in its default place."""
    if el.kind == "label":
        return 0.0
    room = 0.0
    for other in ctx.scene.elements:
        if other.kind != "label" or other.get("place") is not None or other.get("screen") is not None:
            continue
        if other.at < el.until and el.at < other.until:
            size = float(other.get("size", 46))
            room = max(room, _label_height(size, ctx.font(other, "label")) + size * 0.7)
    return room


def text_box(ctx: Ctx, el: Element) -> Box:
    """The box a block of words lays out in: the safe area drawn toward the frame's center by `ROOM`, below any label shown with it.

    `box` (fractions of the frame) replaces the safe area, clipped to it.
    Where the camera drifts further than the margin absorbs
    (`core.breath_split`), the safe area is taken in by the rest first.
    """
    _, (in_x, in_y) = core.breath_split(ctx.scene.camera.breath(ctx.size), ctx.size)
    safe = Box(ctx.safe.x0 + in_x, ctx.safe.y0 + in_y, ctx.safe.x1 - in_x, ctx.safe.y1 - in_y) if in_x or in_y else ctx.safe
    if el.get("box"):
        fx0, fy0, fx1, fy1 = (float(v) for v in el.get("box"))
        base = Box(max(safe.x0, fx0 * ctx.W), max(safe.y0, fy0 * ctx.H), min(safe.x1, fx1 * ctx.W), min(safe.y1, fy1 * ctx.H))
    else:
        cx, cy = ctx.W / 2, ctx.H / 2
        base = Box(cx + (safe.x0 - cx) * ROOM, cy + (safe.y0 - cy) * ROOM, cx + (safe.x1 - cx) * ROOM, cy + (safe.y1 - cy) * ROOM)
    room = label_room(ctx, el)
    return Box(base.x0, base.y0 + room, base.x1, base.y1) if room and room < base.h * 0.5 else base


def reach(p: Placed, mark: str, caret: bool = False) -> Box:
    """What a settled word covers in layout px: its capitals, and its highlight block (with the block's tilt), underline, or caret."""
    descends = p.size * 0.1 if any(c in p.text for c in ",;QJ") else 0.0
    x0, y0, x1, y1 = p.x, p.baseline - p.cap, p.x + p.width, p.baseline + descends
    if p.em and mark == "box":
        hw, hh = turned_half(p.width + 2 * BOX_PAD[0] * p.size, p.cap + 2 * BOX_PAD[1] * p.size, BOX_TILT)
        hw, hh = hw + BOX_ROUGH, hh + BOX_ROUGH
        cx, cy = p.x + p.width / 2, p.baseline - p.cap / 2
        x0, y0, x1, y1 = min(x0, cx - hw), min(y0, cy - hh), max(x1, cx + hw), max(y1, cy + hh)
    elif p.em and mark == "under":
        weight = max(3.0, p.size * 0.085)
        x0, x1 = x0 - p.size * 0.04 - weight, x1 + p.size * 0.04 + weight
        y1 = max(y1, p.baseline + p.size * 0.15 + weight)
    if caret:
        x1 = max(x1, p.x + p.width + (CARET[0] + CARET[1]) * p.size)
    return Box(x0, y0, x1, y1)


def fitted(
    tokens_: Sequence[Token],
    role: str,
    box: Box,
    mode: str = "fill",
    align: str = "center",
    largest: float = 190,
    pos: float = 0.5,
    mark: str = "color",
    caret: bool = False,
    readable: bool = True,
    gap: float = GAP,
) -> list[Placed]:
    """`layout`, made again in a smaller box until every word with its mark (and a caret after each line) reaches no further than `box`."""
    inner = box
    tail = sum(CARET) if caret else 0.0
    em_pad = BOX_PAD[0] + 0.06 if mark == "box" else 0.0
    placed = layout(tokens_, role, inner, mode, align, largest, pos, readable=readable, tail=tail, gap=gap, em_pad=em_pad)
    for _ in range(6):
        if not placed:
            return placed
        ext = None
        for i, p in enumerate(placed):
            line_end = i == len(placed) - 1 or placed[i + 1].line != p.line
            ext = reach(p, mark, caret and line_end).union(ext)
        over = (box.x0 - ext.x0, box.y0 - ext.y0, ext.x1 - box.x1, ext.y1 - box.y1)
        if max(over) <= 0.25:
            break
        left, top, right, bottom = (max(0.0, v) + (0.5 if v > 0.25 else 0.0) for v in over)
        inner = Box(inner.x0 + left, inner.y0 + top, inner.x1 - right, inner.y1 - bottom)
        if inner.w < 8 or inner.h < 8:
            break
        placed = layout(tokens_, role, inner, mode, align, largest, pos, readable=readable, tail=tail, gap=gap, em_pad=em_pad)
    return placed


def overshoot_room(ctx: Ctx, el: Element, p: Placed, mark: str) -> float:
    """The largest scale a word may arrive at, about its center, before its ink and mark would cross the safe area or its element's own `box`."""
    r = reach(p, mark)
    cx, cy = p.x + p.width / 2, p.baseline - p.cap / 2
    (x0, y0), (x1, y1), (sx, sy) = ctx.to_screen((r.x0, r.y0)), ctx.to_screen((r.x1, r.y1)), ctx.to_screen((cx, cy))
    safe = ctx.safe
    if el.get("box"):
        fx0, fy0, fx1, fy1 = (float(v) for v in el.get("box"))
        (bx0, by0), (bx1, by1) = ctx.to_screen((fx0 * ctx.W, fy0 * ctx.H)), ctx.to_screen((fx1 * ctx.W, fy1 * ctx.H))
        safe = Box(max(safe.x0, bx0), max(safe.y0, by0), min(safe.x1, bx1), min(safe.y1, by1))
    room = []
    if sx - x0 > 0:
        room.append((sx - safe.x0) / (sx - x0))
    if x1 - sx > 0:
        room.append((safe.x1 - sx) / (x1 - sx))
    if sy - y0 > 0:
        room.append((sy - safe.y0) / (sy - y0))
    if y1 - sy > 0:
        room.append((safe.y1 - sy) / (y1 - sy))
    return min(room) if room else 1.0


def ink_box(ctx: Ctx, box: Box, center: tuple[float, float], scale: float, dy: float = 0.0) -> Box:
    """A box in layout px as it stands on screen: scaled about `center` by a word's own `scale`, moved down `dy`, through the camera."""
    cx, cy = center
    corners = [ctx.to_screen((cx + (x - cx) * scale, cy + (y - cy) * scale + dy)) for x, y in ((box.x0, box.y0), (box.x1, box.y1))]
    (sx0, sy0), (sx1, sy1) = corners
    return Box(min(sx0, sx1), min(sy0, sy1), max(sx0, sx1), max(sy0, sy1))


def word_frames(el: Element, scene: Any, toks: Sequence[Token]) -> list[int]:
    """The frame each word of a phrase lands on: its own cue, else where it is said after the phrase's first word, else between its neighbors."""
    timing = scene.timing
    explicit = el.get("words")
    frames: list[int | None] = [None] * len(toks)
    if isinstance(explicit, list):
        for i, w in enumerate(explicit[: len(toks)]):
            if isinstance(w, dict) and "at" in w:
                frames[i] = scene.cue(w["at"])
    at = el.get("at")
    off = int(at.get("off", 0)) if isinstance(at, dict) else 0
    start = None
    if isinstance(at, dict) and "word" in at:
        start = timing.find(str(at["word"]), int(at.get("nth", 0)))
    if start is None:
        start = next((i for i in range(len(timing.words)) if scene.word_frame(i) >= el.at - 2), len(timing.words))
    cursor = start
    for k, t in enumerate(toks):
        if frames[k] is not None:
            continue
        if k == 0:
            frames[0] = el.at
            if cursor < len(timing.norms) and timing.norms[cursor] == norm(t.text):
                cursor += 1
            continue
        want = norm(t.text)
        for j in range(cursor, min(len(timing.norms), cursor + 6)):
            if timing.norms[j] == want:
                frames[k] = scene.word_frame(j) + off
                cursor = j + 1
                break
    known = [(i, f) for i, f in enumerate(frames) if f is not None]
    out: list[int] = []
    for i, f in enumerate(frames):
        if f is None:
            before = max(((j, g) for j, g in known if j < i), default=(0, el.at))
            after = min(((j, g) for j, g in known if j > i), default=None)
            if after is None:
                f = before[1] + 5 * (i - before[0])
            else:
                f = before[1] + (after[1] - before[1]) * (i - before[0]) / (after[0] - before[0])
        out.append(int(round(min(max(f, el.at), max(el.at, el.until - 2)))))
    for i in range(1, len(out)):
        out[i] = max(out[i], out[i - 1])
    return out


def phrase_tokens(el: Element) -> list[Token]:
    """A phrase's tokens, from `text` or from `words` (`[{"text", "em"}]`)."""
    case = str(el.get("case", "upper"))
    if el.get("words"):
        out = []
        for w in el.get("words"):
            w = w if isinstance(w, dict) else {"text": str(w)}
            txt = str(w.get("text", ""))
            out.append(Token(txt.upper() if case == "upper" else txt, bool(w.get("em")), bool(w.get("break"))))
        return out
    return parse(str(el.get("text", "")), case)


# ---------------------------------------------------------------- arrivals

SLAM = (1.85, 1.3, 1.06, 0.97, 1.0)


def word_motion(arrive: str, age: float, size: float) -> tuple[float, float, float]:
    """A word's `(scale, opacity, dy)` `age` frames after it lands."""
    if age < 0:
        return 0.0, 0.0, 0.0
    if arrive == "slam":
        i = int(age)
        return (SLAM[i] if i < len(SLAM) else 1.0), (0.6 if i == 0 else 1.0), 0.0
    if arrive == "rise":
        t = core.ease_out(age / 7, 4)
        return 1.0, core.clamp01((age + 1) / 3), (1 - t) * size * 0.55
    if arrive == "drop":
        t = core.ease_out(age / 6, 3)
        return 1.0 + 0.15 * (1 - t), core.clamp01((age + 1) / 2), -(1 - t) * size * 0.5
    if arrive == "none" or arrive == "type":
        return 1.0, 1.0, 0.0
    t = age / 6
    return 0.7 + 0.3 * core.ease_out_back(t, 2.4), core.clamp01((age + 1) / 2.5), (1 - core.ease_out(t)) * size * 0.16


def _word_piece(ctx: Ctx, el: Element, p: Placed, color: core.Color, i: int, shown: str | None = None) -> np.ndarray:
    text = p.text if shown is None else shown
    return ctx.piece(("w", el.id, i, text, color, p.size, p.role), lambda: core.text_piece(text, p.role, p.size, color))


def draw_words(ctx: Ctx, el: Element, placed: Sequence[Placed], frames: Sequence[int], *, color: core.Color, em_color: core.Color, arrive: str, em_arrive: str, mark: str) -> None:
    """Draw laid-out words that have landed, each with its arrival, its emphasis mark, and the phrase's leaving."""
    s_out, o_out, dy_out = ctx.leaving(el)
    paper = ctx.color("paper")
    for i, (p, f0) in enumerate(zip(placed, frames)):
        age = ctx.f - f0
        if age < 0:
            continue
        mode = em_arrive if p.em else arrive
        scale, opacity, dy = word_motion(mode, age, p.size)
        if scale <= 0 or opacity <= 0:
            continue
        if scale > 1:
            scale = min(scale, max(1.0, overshoot_room(ctx, el, p, mark)))
        boxed = p.em and mark == "box"
        fill = paper if boxed else em_color if (p.em and mark in ("color", "under", "strike")) else color
        shown = None
        if mode == "type":
            shown = core.typed(p.text, age, 1.0)
        piece = _word_piece(ctx, el, p, fill, i, shown)
        ascent, descent = core.line_metrics(p.role, p.size)
        cx = p.x + p.width / 2
        cy = p.baseline - p.cap / 2
        sx, sy = ctx.to_screen((cx, cy + dy + dy_out))
        k = ctx.zoom * s_out
        if boxed:
            reveal = core.ease_out(core.clamp01((age + 1) / 5))
            padx, pady = p.size * 0.12, p.size * 0.14
            bw, bh = p.width + 2 * padx, p.cap + 2 * pady
            block = ctx.piece(("box", el.id, i, int(bw), int(bh)), lambda bw=bw, bh=bh, i=i: core.paint_block(int(bw), int(bh), em_color, seed=(el.seed, i), rough=2.0, streaks=0.0))
            if reveal < 1:
                part = block.copy()
                part[:, max(1, int(part.shape[1] * reveal)) :, 3] = 0
            else:
                part = block
            tilt = core.signed(el.seed, i, "tilt") * BOX_TILT
            core.composite(ctx.canvas, part, sx, sy, angle=tilt, scale=k, opacity=o_out)
            ctx.mark(el, ink_box(ctx, reach(p, "box"), (cx, cy), s_out, dy + dy_out), True)
        # The piece's anchor is the cap center: its top is the face's ascent above the baseline, plus its margin
        ay = (2 + ascent - p.cap / 2) / piece.shape[0]
        ax = 0.5 if shown is None else (2 + p.width / 2) / piece.shape[1]
        core.composite(ctx.canvas, piece, sx, sy, scale=scale * k, opacity=opacity * o_out, anchor=(ax, ay))
        ctx.mark(el, ink_box(ctx, reach(p, "color"), (cx, cy), scale * s_out, dy + dy_out), True)
        if p.em and mark in ("under", "strike") and age >= 2:
            reveal = core.clamp01((age - 1) / 7)
            y = p.baseline + p.size * 0.13 if mark == "under" else p.baseline - p.cap * 0.45
            x0, x1 = p.x - p.size * 0.04, p.x + p.width + p.size * 0.04
            path = ctx.to_screen(core.underline_path(x0, x1, y, seed=(el.seed, i), sag=p.size * 0.02))
            line = core.ink(ctx.canvas, path, em_color if mark == "under" else color, max(3.0, p.size * 0.085 * ctx.zoom), reveal=reveal, seed=(el.seed, i), variant=0, wobble=0.3, opacity=o_out)
            ctx.mark(el, line, True)


def _phrase_layout(ctx: Ctx, el: Element) -> list[Placed]:
    toks = phrase_tokens(el)
    mode = str(el.get("layout", "fill"))
    role = ctx.font(el, "label" if mode == "stack" else "title")
    align = str(el.get("align", "block" if mode == "stack" else "center"))
    box = text_box(ctx, el)
    pos = el.get("pos", 0.5)
    pos = {"top": 0.0, "middle": 0.5, "bottom": 1.0}.get(pos, pos) if isinstance(pos, str) else float(pos)
    largest = float(el.get("size", 200 if ctx.vertical else 190))
    if el.get("quote") or el.get("cite"):
        box = Box(box.x0, box.y0 + box.h * 0.14, box.x1, box.y1 - box.h * 0.12)
    return fitted(toks, role, box, mode, align, largest, pos, str(el.get("mark", "color")))


def _phrase_frames(ctx: Ctx, el: Element) -> list[int]:
    return word_frames(el, ctx.scene, phrase_tokens(el))


def _phrase_events(el: Element, scene: Any) -> list[SoundEvent]:
    toks = phrase_tokens(el)
    frames = word_frames(el, scene, toks)
    out = [SoundEvent("whoosh", el.at, 6, 0.55)]
    arrive = str(el.get("arrive", "pop"))
    for t, f in zip(toks, frames):
        if t.em:
            out.append(SoundEvent("slap", f, 0, 0.9))
        elif arrive == "type":
            out.append(SoundEvent("type", f, max(2, len(t.text)), 0.6))
    return out


def _phrase_impulses(el: Element, scene: Any) -> list[Impulse]:
    out = []
    punch, shake = el.get("punch"), el.get("shake")
    if not punch and not shake:
        return out
    toks = phrase_tokens(el)
    frames = word_frames(el, scene, toks)
    hits = [f for t, f in zip(toks, frames) if t.em] or [el.at]
    for f in hits:
        if punch:
            out.append(Impulse("punch", f, int(el.get("punch_dur", max(10, el.until - f))), 1.07 if punch is True else float(punch)))
        if shake:
            out.append(Impulse("shake", f, 9, 9.0 if shake is True else float(shake)))
    return out


def _phrase_busy(el: Element, scene: Any) -> list[tuple[int, int]]:
    frames = word_frames(el, scene, phrase_tokens(el))
    return [(f, f + 6) for f in frames] + ([(el.until, el.until + 4)] if el.until < scene.frames else [])


def _phrase_inks(el: Element) -> list[str]:
    """A phrase's letters, and its emphasized words where emphasis shows as their color."""
    emphasized = "*" in str(el.get("text", "")) and el.get("mark", "color") == "color"
    return [str(el.get("color", "ink"))] + ([str(el.get("em_color", "accent"))] if emphasized else [])


@kind(arrive="pop", sound="whoosh", fixed=False, text=True, required=("text",), events=_phrase_events, impulses=_phrase_impulses, busy=_phrase_busy, inks=_phrase_inks)
def phrase(ctx: Ctx, el: Element) -> None:
    """A few words laid out to fill the safe area, each landing on the frame it is said.

    Fields:
    - `text`: the words as written; `*word*` (or `*a few words*`) emphasizes,
      `|` breaks a line. Each word finds its own cue after the first (the
      phrase's `at`); `words` (`[{"text", "at", "em"}]`) gives them by hand.
    - `layout`: `fill` (balanced lines at one size), `stack` (each line as
      wide as the box, in the condensed face), or `line`.
    - `mark`: how emphasis shows: `color` (the accent; default), `box` (an
      accent block behind the word), `under` (an accent underline drawn on),
      `strike` (a line through it).
    - `arrive`: each word's arrival: `pop` (default), `rise`, `drop`, `slam`,
      `type`, `none`; `em_arrive` for emphasized words (`slam`).
    - `font` (the style's `title` face; its `label` face for a stack), `align` (`center`, `left`,
      `right`, or `block`: lines flush left, the block centered; `block` for
      a stack), `case` (`upper` or `keep`), `size` (the largest px allowed),
      `pos` (`top`, `middle`, `bottom`, or 0 to 1 of the box; `middle`, the
      default, centers the block in the safe area, which in a vertical frame
      sits above the frame's center, clear of the captions below), `box`
      (`[x0, y0, x1, y1]` fractions of the frame instead of the safe area;
      with `pos`, the way to put a block anywhere).
    - `color`, `em_color`: roles (`ink`, `accent`).
    - `punch` (true or a zoom such as 1.08) and `shake` (true or px): on
      each emphasized word.
    - `quote` (true: a large accent quotation mark above) and `cite` (a
      line under the words, such as "AN OLD PROVERB").
    - `leave`: `cut` (default), `pop`, `fade`, `slide`.
    Example: `{"id": "p3", "kind": "phrase", "at": {"word": "you", "nth": 1, "off": -2},
    "until": {"word": "start", "off": -3}, "text": "You *make* it.", "layout": "stack", "mark": "box", "punch": true}`
    """
    placed = ctx.piece(("layout", el.id, ctx.size), lambda: _phrase_layout(ctx, el))
    frames = ctx.piece(("frames", el.id), lambda: _phrase_frames(ctx, el))
    draw_words(
        ctx,
        el,
        placed,
        frames,
        color=ctx.color(el.get("color", "ink")),
        em_color=ctx.color(el.get("em_color", "accent")),
        arrive=str(el.get("arrive", "pop")),
        em_arrive=str(el.get("em_arrive", "slam")),
        mark=str(el.get("mark", "color")),
    )
    if (el.get("quote") or el.get("cite")) and placed:
        _quote_parts(ctx, el, placed)


def _quote_parts(ctx: Ctx, el: Element, placed: Sequence[Placed]) -> None:
    """A quotation's large accent mark above the words and its source under them.

    Where the box's middle is and when the last word lands are measured on
    the first frame and kept (`ctx.piece`), as the layout is.
    """
    top = min(p.baseline - p.cap for p in placed)
    bottom = max(p.baseline for p in placed)
    left = min(p.x for p in placed)
    middle, last = ctx.piece(("quote-parts", el.id, ctx.size), lambda: (text_box(ctx, el).cx, max(word_frames(el, ctx.scene, phrase_tokens(el)))))
    s_out, o_out, dy_out = ctx.leaving(el)
    if el.get("quote"):
        size = int(max(p.size for p in placed) * 1.6)
        mark = ctx.piece(("quote", el.id, size), lambda: core.text_piece("“", ctx.font(el, "title"), size, ctx.color("accent")))
        x = left if str(el.get("align", "center")) in ("left", "block") else middle
        sc, op, _ = word_motion("slam", ctx.f - el.at, size)
        sx, sy = ctx.to_screen((x, top - size * 0.08 + dy_out))
        box = core.composite(ctx.canvas, mark, sx, sy, scale=sc * ctx.zoom * s_out, opacity=op * o_out, anchor=(0.5 if x != left else 0.0, 0.72))
        ctx.mark(el, box, True)
    if el.get("cite"):
        size = int(max(30, min(56, max(p.size for p in placed) * 0.32)))
        cite = "— " + str(el.get("cite")).upper()
        age = ctx.f - last - 8
        if age >= 0:
            piece = ctx.piece(("cite", el.id, size), lambda: core.text_piece(cite, ctx.style.font_role("label"), size, ctx.color("muted", "ink"), tracking=size * 0.06))
            sc, op, dy = word_motion("rise", age, size)
            sx, sy = ctx.to_screen((middle, bottom + size * 1.4 + dy + dy_out))
            box = core.composite(ctx.canvas, piece, sx, sy, scale=ctx.zoom * s_out, opacity=op * o_out)
            ctx.mark(el, box, True)


# ---------------------------------------------------------------- slam, typed, counter, label


def _slam_events(el: Element, scene: Any) -> list[SoundEvent]:
    return [SoundEvent("whoosh", max(0, el.at - 5), 5, 0.7), SoundEvent("slap", el.at, 0, 1.0)]


def _slam_impulses(el: Element, scene: Any) -> list[Impulse]:
    out = []
    if el.get("shake", True):
        amount = el.get("shake", True)
        out.append(Impulse("shake", el.at, 10, 14.0 if amount is True else float(amount)))
    if el.get("punch", True):
        amount = el.get("punch", True)
        out.append(Impulse("punch", el.at + 2, max(10, min(40, el.until - el.at - 2)), 1.05 if amount is True else float(amount)))
    return out


def _slam_layout(ctx: Ctx, el: Element) -> list[Placed]:
    toks = [Token(t.text, False, t.brk) for t in parse(str(el.get("text", "")), str(el.get("case", "upper")))]
    box = text_box(ctx, el)
    largest = float(el.get("size", 330 if ctx.vertical else 260))
    return fitted(toks, ctx.font(el, "title"), box, str(el.get("layout", "fill")), "center", largest, 0.5, readable=False)


@kind(arrive="slam", sound="slap", fixed=False, text=True, required=("text",), events=_slam_events, impulses=_slam_impulses, inks=lambda el: [str(el.get("color", "accent"))])
def slam(ctx: Ctx, el: Element) -> None:
    """A short line hitting the screen as wide as it will go, with a shake and a flash of the accent: the hook, the turn, the punchline.

    Fields: `text` (`|` breaks a line); `color` (role, `accent`); `font`
    (the style's `title` face); `size` (the largest px allowed); `layout` (`fill` or `stack`);
    `shake` (px, 14; false for none); `punch` (a zoom, 1.05; false for none);
    `flash` (false for none); `stagger` (frames between words, 0: all at once).
    Example: `{"id": "s1", "kind": "slam", "at": {"word": "never", "off": -2}, "until": {"word": "you"}, "text": "IT NEVER|COMES."}`
    """
    placed = ctx.piece(("slam", el.id, ctx.size), lambda: _slam_layout(ctx, el))
    stagger = int(el.get("stagger", 0))
    frames = [el.at + stagger * i for i in range(len(placed))]
    age = ctx.f - el.at
    if el.get("flash", True) and 0 <= age < 2:
        accent = np.array(ctx.color("accent"), np.float32)
        ctx.canvas += (accent - ctx.canvas) * (0.16 if age == 0 else 0.07)
    color = ctx.color(el.get("color", "accent"))
    draw_words(ctx, el, placed, frames, color=color, em_color=color, arrive="slam", em_arrive="slam", mark="color")


def _typed_layout(ctx: Ctx, el: Element) -> tuple[list[Placed], list[int]]:
    toks = [Token(t.text, False, t.brk) for t in parse(str(el.get("text", "")), str(el.get("case", "keep")))]
    role = str(el.get("font", "type-bold"))
    box = text_box(ctx, el)
    largest = float(el.get("size", 100 if ctx.vertical else 120))
    pos = el.get("pos", 0.5)
    pos = {"top": 0.0, "middle": 0.5, "bottom": 1.0}.get(pos, 0.5) if isinstance(pos, str) else float(pos)
    placed = fitted(toks, role, box, "fill", str(el.get("align", "block")), largest, pos, caret=el.get("caret", True) is not False, gap=TYPED_GAP)
    frames = word_frames(el, ctx.scene, toks)
    return placed, frames


@kind(arrive="type", sound="type", fixed=False, text=True, required=("text",), inks=lambda el: [str(el.get("color", "ink"))])
def typed(ctx: Ctx, el: Element) -> None:
    """A line typed as it is said, in the typewriter face, a caret blinking at its end.

    Each word types on from the frame it is spoken, a letter a frame.
    Fields: `text`; `font` (`type-bold`, a typewriter whatever the style's
    `fonts` say, since the line is typed); `size` (the largest px allowed,
    100 vertical, 120 horizontal); `color` (role, `ink`); `align` (`block`:
    flush left, centered as a block; `left`, `center`); `case` (`keep` or `upper`);
    `pos`; `box`; `caret` (false for none).
    Example: `{"id": "t1", "kind": "typed", "at": {"word": "start"}, "until": {"word": "ninety"}, "text": "Start before you're ready."}`
    """
    placed, frames = ctx.piece(("typed", el.id, ctx.size), lambda: _typed_layout(ctx, el))
    if not placed:
        return
    color = ctx.color(el.get("color", "ink"))
    s_out, o_out, dy_out = ctx.leaving(el)
    caret_at = None
    for i, (p, f0) in enumerate(zip(placed, frames)):
        age = ctx.f - f0
        if age < 0:
            break
        shown = core.typed(p.text, age, 1.0)
        piece = _word_piece(ctx, el, p, color, i, shown)
        ascent, _ = core.line_metrics(p.role, p.size)
        sx, sy = ctx.to_screen((p.x, p.baseline + dy_out))
        core.composite(ctx.canvas, piece, sx - 2 * ctx.zoom, sy, scale=ctx.zoom * s_out, opacity=o_out, anchor=(0.0, (2 + ascent) / piece.shape[0]))
        ctx.mark(el, ink_box(ctx, reach(p, "color"), (p.x, p.baseline), s_out, dy_out), True)
        caret_at = (p.x + measure(shown, p.role, p.size) + p.size * CARET[0], p.baseline, p.size, len(shown) == len(p.text) and i == len(placed) - 1)
    if caret_at and el.get("caret", True):
        x, base, size, done = caret_at
        if not done or (ctx.f // 12) % 2 == 0:
            cw, ch = size * CARET[1], size * 0.78
            sx, sy = ctx.to_screen((x + cw / 2, base - ch / 2 + dy_out))
            block = ctx.piece(("caret", el.id, int(cw), int(ch)), lambda: core.rgba(np.full((int(ch), int(cw)), 255, np.uint8), ctx.color("accent")))
            ctx.mark(el, core.composite(ctx.canvas, block, sx, sy, scale=ctx.zoom * s_out, opacity=o_out), True)


def _counter_end(el: Element, scene: Any) -> int:
    return scene.cue(el.get("end")) if el.get("end") is not None else el.at + 30


def _counter_events(el: Element, scene: Any) -> list[SoundEvent]:
    end = _counter_end(el, scene)
    return [SoundEvent("type", el.at, max(2, end - el.at), 0.5), SoundEvent("slap", end, 0, 1.0)]


def _counter_impulses(el: Element, scene: Any) -> list[Impulse]:
    end = _counter_end(el, scene)
    return [Impulse("punch", end, max(8, min(30, el.until - end)), float(el.get("punch", 1.06)))] if el.get("punch", True) else []


def _counter_busy(el: Element, scene: Any) -> list[tuple[int, int]]:
    end = _counter_end(el, scene)
    spans = [(el.at, end + 6)]
    if el.get("label"):
        f = scene.cue(el.get("label_at")) if el.get("label_at") is not None else end
        spans.append((f, f + 8))
    return spans


@kind(arrive="pop", sound="type", fixed=False, text=True, required=("to",), cues=("label_at",), places=("place",), events=_counter_events, impulses=_counter_impulses, busy=_counter_busy)
def counter(ctx: Ctx, el: Element) -> None:
    """A big number counting up to its value, with a line of words under it once it lands.

    Fields: `to` (the value); `from` (0); `end` (the cue it lands on, 30
    frames after `at` by default); `decimals` (0); `prefix` ("$") and
    `suffix` ("%", "M"); `separator` (",", between thousands; "" for a
    year); `label` (words under it) and `label_at` (their
    cue, the landing by default); `color` (role, `accent`); `font`
    (the style's `label` face); `size` (the largest px allowed); `punch` (a zoom on the
    landing, 1.06; false for none).
    Example: `{"id": "c1", "kind": "counter", "at": {"word": "ninety"}, "end": {"word": "percent"}, "until": {"word": "so"}, "to": 90, "suffix": "%", "label": "of success is showing up"}`
    """
    start, end = el.at, _counter_end(el, ctx.scene)
    value_to, value_from = float(el.get("to")), float(el.get("from", 0))
    decimals = int(el.get("decimals", 0))
    written = {"prefix": str(el.get("prefix", "")), "suffix": str(el.get("suffix", "")), "separator": str(el.get("separator", ","))}
    role = ctx.font(el, "label")
    box = text_box(ctx, el)
    widest = core.format_number(value_to, decimals, **written)

    def size_of() -> int:
        largest = float(el.get("size", 560 if ctx.vertical else 420))
        has_label = bool(el.get("label"))
        room_h = box.h * (0.55 if has_label else 0.8)
        cell = max(measure(d, role, REF) for d in "0123456789")
        w = sum(cell if ch.isdigit() else measure(ch, role, REF) for ch in widest)
        return int(min(largest, REF * box.w * 0.92 / max(1, w), REF * room_h / (cap_ratio(role) * REF)))

    size = ctx.piece(("counter-size", el.id, ctx.size), size_of)
    t = core.ease_out(core.progress(ctx.f, start, max(1, end - start)), 3)
    value = value_from + (value_to - value_from) * t
    shown = core.format_number(value, decimals, **written)
    color = ctx.color(el.get("color", "accent"))
    s_out, o_out, dy_out = ctx.leaving(el)
    cell = max(measure(d, role, size) for d in "0123456789")
    widths = [cell if ch.isdigit() else measure(ch, role, size) for ch in shown]
    total = sum(widths)
    cap = cap_ratio(role) * size
    has_label = bool(el.get("label"))
    cy = box.y0 + box.h * (0.42 if has_label else 0.5)
    sc, op, dy = word_motion("pop", ctx.f - start, size)
    landed = ctx.f - end
    if 0 <= landed < 5:
        sc *= (1.08, 1.04, 0.99, 1.0, 1.0)[landed]
    x = box.cx - total / 2
    ascent, _ = core.line_metrics(role, size)
    for ch, w in zip(shown, widths):
        piece = ctx.piece(("digit", role, size, ch, color), lambda ch=ch: core.text_piece(ch, role, size, color))
        cx = x + w / 2
        # Each figure is scaled about the number's center, so the whole number pops as one
        gx = box.cx + (cx - box.cx) * sc
        sx, sy = ctx.to_screen((gx, cy + dy + dy_out))
        core.composite(ctx.canvas, piece, sx, sy, scale=sc * ctx.zoom * s_out, opacity=op * o_out, anchor=(0.5, (2 + ascent - cap / 2) / piece.shape[0]))
        ctx.mark(el, ink_box(ctx, Box(gx - w / 2, cy - cap / 2, gx + w / 2, cy + cap / 2), (gx, cy), sc * s_out, dy + dy_out), True)
        x += w
    if has_label:
        label_frame = ctx.cue(el.get("label_at")) if el.get("label_at") is not None else end
        age = ctx.f - label_frame
        if age >= 0:
            lab_box = Box(box.x0, cy + cap / 2 + size * 0.12, box.x1, box.y1)
            placed = ctx.piece(("counter-label", el.id, ctx.size), lambda: fitted(parse(str(el.get("label"))), ctx.style.font_role("title"), lab_box, "fill", "center", min(110, size * 0.24), 0.0))
            frames = [label_frame + 2 * i for i in range(len(placed))]
            draw_words(ctx, el, placed, frames, color=ctx.color("ink"), em_color=color, arrive="rise", em_arrive="rise", mark="color")


@kind(arrive="slap", sound="slap", fixed=False, text=True, required=("text",), fills=lambda el: [(str(el.get("ink", "paper")), str(el.get("color", "accent")))])
def label(ctx: Ctx, el: Element) -> None:
    """A small accent tag in tracked capitals: "HOT TAKE", "PART 2", a name over a quote.

    Fields: `text`; `size` (px, 46); `color` (role of the tag, `accent`);
    `ink` (role of its letters, `paper`); `font` (the style's `label`
    face); `place`/`screen` (above the
    middle of the safe area by default), `dx`, `dy`, `angle`.
    Example: `{"id": "l1", "kind": "label", "at": "start", "until": {"word": "truth"}, "text": "HOT TAKE"}`
    """
    size = int(el.get("size", 46))
    body = str(el.get("text", "")).upper()
    fill = ctx.color(el.get("color", "accent"))
    letters_ = ctx.color(el.get("ink", "paper"))

    role = ctx.font(el, "label")

    def make() -> np.ndarray:
        tp = core.text_piece(body, role, size, letters_, tracking=size * 0.08)
        padx, pady = int(size * 0.42), int(size * 0.16)
        h = int(cap_ratio(role) * size + 2 * pady + size * 0.18)
        w = tp.shape[1] + 2 * padx
        block = core.rgba(np.full((h, w), 255, np.uint8), fill)
        ascent, _ = core.line_metrics(role, size)
        top = int(pady + size * 0.09 + cap_ratio(role) * size - ascent - 2)
        return core.over(block, tp, padx, top)

    piece_ = ctx.piece(("label", el.id), make)
    box = text_box(ctx, el)
    fit = min(1.0, box.w / max(1, piece_.shape[1]))
    if el.get("place") is None and el.get("screen") is None:
        x, y = box.cx + float(el.get("dx", 0)), box.y0 + piece_.shape[0] * fit / 2 + float(el.get("dy", 0))
        x, y = ctx.to_screen((x, y))
    else:
        x, y = ctx.screen(el)
    ctx.put(el, piece_, x, y, angle=float(el.get("tilt", -2.0)), scale=fit)


# ---------------------------------------------------------------- world, demo, and draft


def build_world(scene: dict, size: tuple[int, int]) -> core.World:
    """The field: near black, a little lighter at its center, darker at its corners."""
    return core.PlainWorld(size, PALETTE["paper"], vignette=0.4, center=core.mix(PALETTE["paper"], PALETTE["ink"], 0.05))


DEMO_TEXT = (
    "Most people wait for the perfect moment. Here's the truth: it never comes. "
    "You don't find time. You make it. Start before you're ready. "
    "Ninety percent of success is showing up. So start today."
)


def demo() -> tuple[dict, dict]:
    """A short motivational piece with made-up timing: every kind of the style in twenty seconds."""
    timing = fake_timing(DEMO_TEXT)
    scene = {
        "style": "words",
        "beats": [
            {"at": "start", "title": "Hook"},
            {"at": {"word": "here's", "off": -6}, "title": "Turn"},
            {"at": {"word": "start", "off": -6}, "title": "Push"},
            {"at": {"word": "so", "off": -6}, "title": "Close"},
        ],
        "elements": [
            {"id": "tag", "kind": "label", "at": "start", "until": {"word": "here's", "off": -3}, "text": "Hot take"},
            {"id": "p1", "kind": "phrase", "at": {"word": "most", "off": -2}, "until": {"word": "here's", "off": -3}, "text": "Most people *wait* for the perfect moment."},
            {"id": "p2", "kind": "phrase", "at": {"word": "here's", "off": -2}, "until": {"word": "it", "off": -3}, "text": "Here's the *truth*", "layout": "stack", "mark": "under"},
            {"id": "s1", "kind": "slam", "at": {"word": "it", "off": -2}, "until": {"word": "you", "off": -3}, "text": "It never|comes."},
            {"id": "p3", "kind": "phrase", "at": {"word": "you", "off": -2}, "until": {"word": "you", "nth": 1, "off": -3}, "text": "You don't *find* time.", "arrive": "rise"},
            {"id": "p4", "kind": "phrase", "at": {"word": "you", "nth": 1, "off": -2}, "until": {"word": "start", "off": -3}, "text": "You *make* it.", "layout": "stack", "mark": "box", "punch": True},
            {"id": "t1", "kind": "typed", "at": {"word": "start", "off": -2}, "until": {"word": "ninety", "off": -3}, "text": "Start before you're ready."},
            {"id": "c1", "kind": "counter", "at": {"word": "ninety", "off": -2}, "end": {"word": "percent", "edge": "end"}, "until": {"word": "so", "off": -3}, "to": 90, "suffix": "%", "label": "of *success* is showing up"},
            {"id": "p5", "kind": "phrase", "at": {"word": "so", "off": -2}, "until": "end", "text": "So start *today.*", "layout": "stack", "mark": "color", "punch": 1.05},
        ],
    }
    return scene, timing


NUMBER = re.compile(r"^[$€£]?\d[\d,]*(\.\d+)?(%|[kKmMbB])?[.,!?]?$")


def strength(word: str) -> float:
    """How much a word wants emphasis: numbers and exclamations most, then long words that are not filler."""
    w = norm(word)
    if not w:
        return 0.0
    if NUMBER.match(word.strip()):
        return 10.0
    score = 0.0 if w in STOPWORDS else min(8.0, len(w) * 0.8)
    if word.endswith("!"):
        score += 4
    if word.isupper() and len(word) > 1:
        score += 3
    return score


def leans_on_next(words: Sequence[dict], i: int) -> bool:
    """Whether word `i` belongs with the word after it: it leans on it (`LEANING`), or the two are capitalized, as a name is."""
    text = str(words[i]["w"])
    if i + 1 >= len(words) or text[-1:] in ",;:—":
        return False
    nxt = str(words[i + 1]["w"])
    return norm(text) in LEANING or (text[:1].isupper() and nxt[:1].isupper())


def split_phrases(words: Sequence[dict], most: int) -> list[list[int]]:
    """Indexes of timing words grouped into phrases: a break at a full stop, a pause, a comma once a phrase has a few words, or at `most` words.

    A break forced by `most` moves back past the words that belong with the
    next one (`leans_on_next`), which start the next phrase instead, so a
    card never ends on "the" or "at" or splits a name such as "New York".
    """
    phrases: list[list[int]] = []
    current: list[int] = []
    for i, w in enumerate(words):
        current.append(i)
        text = str(w["w"])
        nxt = words[i + 1] if i + 1 < len(words) else None
        pause = float(nxt["s"]) - float(w["e"]) if nxt else 9.0
        if text[-1:] in ".!?;:" or pause > 0.38 or (text[-1:] in ",—" and len(current) >= 3):
            phrases.append(current)
            current = []
        elif len(current) >= most:
            cut = len(current)
            while cut > 1 and leans_on_next(words, current[cut - 1]):
                cut -= 1
            phrases.append(current[:cut])
            current = current[cut:]
    if current:
        phrases.append(current)
    merged: list[list[int]] = []
    for p in phrases:
        if merged and len(p) == 1 and len(merged[-1]) < 3 and strength(str(words[p[0]]["w"])) < 6 and str(words[merged[-1][-1]]["w"])[-1:] not in ".!?":
            merged[-1].extend(p)
        else:
            merged.append(p)
    return merged


def cue_for(words: Sequence[dict], i: int, off: int = -2) -> dict:
    """A word cue for the timing's word `i`: its text and which time it is said."""
    target = norm(words[i]["w"])
    nth = sum(1 for w in words[:i] if norm(w["w"]) == target)
    cue: dict[str, Any] = {"word": str(words[i]["w"]).strip(".,!?;:\"'“”"), "off": off}
    if nth:
        cue["nth"] = nth
    return cue


def draft(timing: dict, size: tuple[int, int], name: str = "draft") -> dict:
    """A whole Bold Words scene from a timing: phrases at pauses and punctuation, emphasis guessed, layouts and marks varied, beats at sentences."""
    words = [w for w in timing.get("words", []) if norm(w.get("w", ""))]
    vertical = size[1] > size[0]
    groups = split_phrases(words, 5 if vertical else 7)
    elements: list[dict] = []
    beats: list[dict] = []
    marks = ["color", "box", "color", "under"]
    sentence_start = True
    em_count = 0
    for k, g in enumerate(groups):
        texts = [str(words[i]["w"]) for i in g]
        at = cue_for(words, g[0])
        until: Any = cue_for(words, groups[k + 1][0], -3) if k + 1 < len(groups) else "end"
        if sentence_start:
            title = " ".join(t.strip(".,!?;:") for t in texts[:3])
            beats.append({"at": "start" if not beats else cue_for(words, g[0], -6), "title": "Hook" if not beats else title.capitalize()})
        sentence_start = texts[-1][-1:] in ".!?"
        scores = [strength(t) for t in texts]
        best = max(range(len(texts)), key=lambda i: scores[i])
        numbers = [i for i, t in enumerate(texts) if NUMBER.match(t.strip())]
        pid = f"p{k + 1}"
        if numbers and len(texts) <= 4:
            raw = texts[numbers[0]].strip(".,!?")
            prefix = raw[0] if raw[0] in "$€£" else ""
            suffix = raw[-1] if raw[-1] in "%kKmMbB" else ""
            value = float(raw.strip("$€£%kKmMbB").replace(",", ""))
            rest = " ".join(t for i, t in enumerate(texts) if i != numbers[0])
            el = {"id": pid, "kind": "counter", "at": at, "until": until, "to": value, "prefix": prefix, "suffix": suffix, "end": cue_for(words, g[numbers[0]], 6)}
            if value >= 1000 and "," not in raw:
                el["separator"] = ""
            if "." in raw.strip("$€£%kKmMbB"):
                el["decimals"] = len(raw.split(".")[-1].rstrip("%kKmMbB"))
            if rest:
                el["label"] = rest
            elements.append(el)
            continue
        if len(texts) == 1 or (len(texts) <= 3 and texts[-1].endswith("!")):
            elements.append({"id": pid, "kind": "slam", "at": at, "until": until, "text": " ".join(texts)})
            continue
        marked = []
        for i, t in enumerate(texts):
            em = i == best and scores[i] >= 3 or (len(texts) >= 6 and scores[i] >= 9)
            marked.append(f"*{t}*" if em else t)
        el = {"id": pid, "kind": "phrase", "at": at, "until": until, "text": " ".join(marked)}
        if len(texts) <= 4 and k % 2 == 1:
            el["layout"] = "stack"
        if any(m.startswith("*") for m in marked):
            el["mark"] = marks[em_count % len(marks)]
            em_count += 1
            if em_count % 3 == 0:
                el["punch"] = True
        if k == 0:
            el["arrive"] = "drop"
        elements.append(el)
    return {
        **{key: DEFAULTS[key] for key in ("fps", "voice", "timing", "voice_start", "tail", "music", "sounds")},
        "style": "words",
        "size": f"{size[0]}x{size[1]}",
        "world": {},
        "camera": [{"at": "start", "view": {"at": [size[0] / 2, size[1] / 2], "zoom": 1}}],
        "beats": beats,
        "elements": elements,
    }


def skeleton(size: tuple[int, int]) -> dict:
    """What a new Bold Words scene starts with: the frame-sized field and one phrase to copy."""
    return {
        "camera": [{"at": "start", "view": {"at": [size[0] / 2, size[1] / 2], "zoom": 1}}],
        "elements": [
            {"id": "p1", "kind": "phrase", "at": "start", "until": "end", "text": "Your *first* line here", "layout": "fill"},
        ],
    }


STYLE = Style(
    name="words",
    title="Bold Words",
    summary="Heavy type on a dark field, each word landing as it is said: emphasis in the accent, slams, stacks, typed lines, counters, punches and shakes.",
    palette=PALETTE,
    kinds={"phrase": phrase, "slam": slam, "typed": typed, "counter": counter, "label": label},
    build_world=build_world,
    demo=demo,
    grain={"dark": True, "amount": 0.07, "specks": 150, "seed": 11},
    twos=False,
    boil=(0.0, 0.0),
    fonts={"title": "heavy", "label": "display", "note": "marker", "body": "heavy"},
    draft=draft,
    skeleton=skeleton,
    drift=0.012,
)
