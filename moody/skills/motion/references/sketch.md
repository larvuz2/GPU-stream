<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Whiteboard Sketch (`sketch`)

A hand with a marker drawing an idea on a whiteboard as it is explained. Line icons draw
themselves stroke by stroke, words are handwritten letter by letter with the hand following
the pen, arrows and boxes join them up, numbered steps count through a process, and a second
hand with an eraser can wipe a wrong answer away. The camera pans across the board from one
drawing to the next and pulls back at the end to show the whole explanation.

## What it is for

A story whose point is how something works, or how to do it:

- a how-to in a few steps ("make a habit stick in three steps");
- a process or a cycle (how a bill becomes law, how water gets to a tap);
- an idea explained from a wrong answer to the right one;
- a comparison of two ways of doing something, side by side;
- a framework or a checklist.

It is not for numbers (that is `chart`), for places (`map`), or for a story with characters
(`theater`). A single sentence with nothing to draw is better as a `words` video.

## The look

- A clean whiteboard with a faint gloss and the ghosts of old erased marker, in a thin
  aluminum frame seen only in the shot of the whole board.
- Marker lines with a slightly uneven width and a little wobble that boils every few frames,
  so finished drawings feel hand-drawn, not printed.
- Icons from a library of about 2,400 line icons, found by name or by everyday words.
- Handwriting in Caveat (`hand`), or the bolder Caveat Brush (`marker`) for titles.
- Four markers: black (`ink`), blue (`accent`), `red`, and `green`. Black for most of it, blue
  for the second line and the step numbers, red for crossing out and boxing the takeaway,
  green for ticks.
- A friendly cartoon hand in a slate sleeve holding a marker whose cap is the color being
  drawn. It sits at the pen tip while anything is drawn, glides between drawings that follow
  one another closely, and leaves the frame between ones farther apart. It keeps one size on
  screen whatever the camera's zoom.

The hand's skin is `world.skin`, 0 (lightest) to 5 (deepest), 2 by default; ask the person
which they want, or pick one for the audience. `"world": {"hand": false}` leaves the hand out.

Colors are roles, never hex: `paper` and `board`, `ink`, `accent`, `red`, `green`, `sheet`,
`on-sheet`, `frame`, `wall`.

## The board and the camera

The board is sized from what the scene draws on it: it reaches 420 px (`world.margin`) past
the outermost drawing, and further wherever a camera shot would otherwise see past it, so only
the shot of the whole board shows the frame. Places are plain world pixels; a column about
1,000 px wide reads well both vertical and horizontal.

Named views:

- every `draw` and `write` element's id frames it with room around it (`"view": "t0"`);
- `wide` frames everything drawn;
- `board` frames the whole board in its frame.

For a row of a process, a `{"box": [x0, y0, x1, y1]}` view is best: it fits the rectangle
into the safe area.

### Framing a row so nothing is cut

While the camera rests, every line of words on the board, the faint ghost of a wiped one
included, is either wholly inside the safe area or wholly out of the frame: `check` reports a
line an edge cuts, or one that reaches into the margin, at any resting shot, not only the
first. Drawings should follow the same rule; only the arrows between steps may run off an
edge. One box makes two different shots, so frame each orientation on its own terms:

- **Vertical (1080x1920).** The bands above and below the safe area (the top tenth and the
  bottom fifth) cover about 210 and 430 px of a column 1,060 px wide shown at its full width,
  more than the gap between two rows. A vertical shot therefore cannot leave the rows above it
  out; it holds everything written so far, the title included, and zooms out as the column
  grows. A box as wide as the column holds 1,500 px of it top to bottom; for more, widen the
  box.
- **Horizontal (1920x1080).** The margin is 65 px, so the frame's edges can fall in the gaps
  between rows: a shot holds the row being written and the rows just above it, and leaves the
  title out whole.

A box is fitted by whichever side binds, so its width sets the vertical shot and its height the
horizontal one: make the box as wide as the vertical shot needs and as tall as what the
horizontal shot must hold. Run `cutroom motion check` after every camera change, and look at
every resting shot on the stills, vertical and horizontal.

The demo's shots down a column 1,060 px wide (the title 129 to 300 px down, rows centered at
560, 900, and 1,240, the takeaway at 1,500 to 1,660):

```json
{
  "camera": [
    {"at": "start", "view": {"box": [200, 10, 920, 230]}},
    {"at": {"word": "most"}, "view": {"box": [60, 0, 1060, 420]}, "dur": 26, "ease": "smooth"},
    {"at": {"word": "one", "off": -8}, "view": {"box": [30, 40, 1070, 810]}, "dur": 20},
    {"at": {"word": "two", "off": -10}, "view": {"box": [20, 420, 1115, 1080]}, "dur": 20},
    {"at": {"word": "three", "off": -10, "nth": 1}, "view": {"box": [-35, 450, 1215, 1340]}, "dur": 20},
    {"at": {"word": "small", "off": -8}, "view": {"box": [20, 40, 1080, 1625]}, "dur": 20},
    {"at": {"word": "up", "off": 4}, "view": "wide", "dur": 40, "ease": "smooth"}
  ]
}
```

The first row's shot holds the title and the row in both orientations. The second and third
rows' shots hold everything written so far in a vertical frame (the third's box is wider than
the column so that it zooms out), and the rows so far, the title left out, in a horizontal one.
The takeaway's shot holds the whole column in both, and the last key pulls back to `wide`.

## The shape of a video

1. **The hook** (first 3 seconds): the wrong answer most people believe, in two or three big words
   ("Just try harder"), struck out in red as the voice says it fails. Handwriting takes time, so
   start it at `"start"` and keep it under about 20 letters.
2. **The question** it leaves ("So what works?"), handwritten under it, then both wiped away.
3. **The title**: the right answer in marker, underlined in blue.
4. **The steps**: one row each, the camera moving down a row at a time: a numbered circle, an
   icon, a short line in black, and a smaller line under it in blue. An arrow joins each step
   to the next.
5. **The takeaway**: one line, boxed in red, then the camera pulls back to the whole board.

One drawing at a time: the hand can only be in one place, so cue each drawing to start after
the one before it has finished (a drawing takes its `dur`; a line of words takes `per_letter`
frames for each letter). `cutroom motion preview sketch --out sheet.jpg` shows the built-in
demo: three steps to make a habit stick, every kind on one board.

## The kinds

Every element has an `id`, a `kind`, an `at`, and an `until` (usually `"end"`).
`cutroom motion kinds sketch` prints every field.

### `draw`: an icon or a shape

`icon` is an icon's name or a few words to find one by; `cutroom motion icons QUERY` lists
the matches (`cutroom motion icons coffee` prints `coffee`). An icon is drawn only when the
match is sure: its exact name, a name holding every word as a whole word (`glass of water` is
`glass-water`), or an everyday word's icon (`money` is `banknote`, `fire` is `flame`).
Anything else, such as `man` (only inside `mango`) or `fire truck` (no icon has both words), is
reported by `check` with the nearest names; pick one of them. Otherwise `shape` is `box`,
`circle`, `arrow`, `line`, `underline`, `check`, `cross`, or `step` (a circle with its `number`
written in it). `place` is the center, `size` an icon's side (240) or a shape's width; `w` and
`h` size a box or a circle. An `arrow`, `line`, or `underline` takes `points`, or `from` and
`to`: an arrow between two drawings' ids stops `gap` (30) px short of each. `dur` is the frames
it takes (from its length otherwise).

```json
[
  {"id": "n1", "kind": "draw", "shape": "step", "number": 1, "at": {"word": "one"}, "until": "end",
   "place": [130, 560], "size": 130, "color": "accent", "weight": 10, "dur": 16},
  {"id": "i1", "kind": "draw", "icon": "timer", "at": {"word": "five"}, "until": "end",
   "place": [370, 560], "size": 200, "dur": 22},
  {"id": "a1", "kind": "draw", "shape": "arrow", "at": {"word": "two", "off": -10}, "until": "end",
   "from": "n1", "to": "n2", "gap": 24, "bend": 0.18, "weight": 9, "dur": 10},
  {"id": "b4", "kind": "draw", "shape": "box", "at": {"word": "up", "off": 6}, "until": "end",
   "place": [560, 1556], "w": 860, "h": 200, "color": "red", "weight": 11, "dur": 18}
]
```

### `write`: a line of handwriting

One element is one line. `place` is the start of its baseline (its middle with `"align":
"center"`, its end with `"right"`); `size` is the letters' height (90); `font` is `hand` or
`marker`; `per_letter` (2) or `dur` sets its pace. A second line is a second element about
`size` times 1.2 lower.

```json
[
  {"id": "w1", "kind": "write", "text": "Start tiny", "at": {"word": "start", "off": 5}, "until": "end",
   "place": [520, 545], "size": 104, "per_letter": 1.6},
  {"id": "v1", "kind": "write", "text": "5 minutes a day", "at": {"word": "minutes", "off": 16}, "until": "end",
   "place": [522, 625], "size": 68, "color": "accent", "per_letter": 1.5}
]
```

### `erase`: wipe something away

A second hand with an eraser comes in, wipes side to side and down across the `targets` (ids of
drawings and lines of words) or a `box`, and leaves; what it wiped stays as a faint ghost. The
wiped elements keep `"until": "end"`. `dur` is 20 frames. `check` reports a target that is not
a `draw` or `write` element of the scene.

```json
[
  {"id": "x0", "kind": "draw", "shape": "line", "at": {"word": "runs"}, "until": "end",
   "points": [[250, 262], [880, 240]], "color": "red", "weight": 16, "dur": 10},
  {"id": "e0", "kind": "erase", "at": {"word": "instead"}, "until": "end", "targets": ["q", "w0", "x0"], "dur": 22}
]
```

## Pitfalls

- **Words on top of drawings.** Lay each row out in columns: the step circle, then the icon,
  then the words, with about 50 px between them. Handwriting runs wider than you expect: a line
  of 20 letters at size 68 is about 500 px. A box or circle round words, an underline, a
  cross over them, a check beside them, and an arrow or line between things are meant to touch
  them; an icon or a step circle that touches words makes both unreadable. `check` reports
  words that run into an icon, a step, or other words; then look at the stills (`cutroom motion
  stills`), since a hand, an arrow's bend, or a tight gap can still crowd them.
- **Two things drawn at once.** Two drawings cued together are drawn together, but the hand
  can only follow one; the other draws itself with no hand. Cue them one after another.
- **The hand hiding the words being said.** The hand covers the lower right of what it is
  drawing. Put the words a row is about to the right of its icon, so the icon is visible while
  the words are written.
- **Writing cut by the frame.** `check` reports a line of words the frame cuts, or that
  reaches into the safe margin, wherever the camera rests, such as the title cut by the top
  edge of a vertical shot of the third row. Frame every row as "Framing a row so nothing is
  cut" says, then look at every resting shot on the stills.
- **Too much on one board.** Three to five steps is what reads on a phone; each line of words
  is a few words, not a sentence.
- **Long gaps.** More than 1.5 seconds with nothing drawn or moving is reported by `check`. A
  camera move, an underline, or a tick fills a gap.
- **Logos.** The icon library is generic line icons; never draw a brand's logo or a real
  product.
- **Cues on the wrong repeat.** A word said twice needs `"nth"` (0 is the first).
- **Hex colors.** Use the roles; a scene with `"#ff0000"` is refused.
