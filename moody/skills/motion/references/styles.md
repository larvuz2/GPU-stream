<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Making a style (`motion/styles/`)

A style is the look a scene is drawn in: its colors, type, texture, background, and how its
pieces move. When the person wants a look no built-in has, make one for the project. Most styles
are one JSON file. A project style is `motion/styles/NAME.json` (and optionally `NAME.py` beside
it), used with `"style": "NAME"` by every command. The name is lowercase letters, digits, `-`, and
`_`, never a built-in's name; start from a built-in with `"base"`.

**Code in a project runs.** A `motion/styles/NAME.py` runs on every motion command that loads its
style (`check`, `stills`, `render`, `directions`, `preview`, `kinds`, `style show`); only `styles`,
which lists names, runs none. Before any motion command in a project you did not set up (an
uploaded archive, a shared folder), read every `.py` in `motion/styles/` that you did not write.

## Commands

```text
cutroom motion style new NAME [--base STYLE] [--code] [--force]
cutroom motion style from PICTURE [PICTURE ...] --name NAME [--base STYLE] [--force]
cutroom motion style show NAME
cutroom motion directions motion/SCENE --styles A,B,C [--at F,F,...] [--count 4] [--out DIR]
cutroom motion directions motion/A motion/B motion/C [--count 4]
cutroom motion styles | kinds NAME
```

`style new` writes the JSON with every field filled in and a `_` note on each; `--code` also
writes `NAME.py` with one example kind. `style show` prints the style as it resolves; read it
after every edit. `styles` lists built-in and project styles and any that fail to load.

## The JSON

Every field may be left out (the base's stands). A key starting with `_` is a note; any other
unknown key is an error.

| field | what it does | left out |
|---|---|---|
| `title`, `summary` | the name and one line the person reads | the name; empty |
| `base` | a built-in or project style to start from: kinds, world, palette, fonts, settings | shared kinds on a plain field |
| `palette` | `{"ROLE": "#RRGGBB"}` over the base's. Shared roles: `paper` (field), `ink` (type, lines), `accent`, `sheet` (cards, plates), `on-sheet` (type on a sheet). Add any role and name it in a scene. | cream, near-black, orange, white |
| `fonts` | `{"title"\|"label"\|"note"\|"body": FACE}`: every kind's default type, `words` kinds included (a phrase in the `title` face, a stack, label, counter, or cite in the `label` face; `typed` stays a typewriter) | heavy, type-bold, marker, type |
| `grain` | `{"amount": 0.035, "specks": 220, "dark": false, "seed": 7}` merged over the base's; `false` for none | none |
| `twos`, `boil`, `drift` | motion on every second frame; `[px, degrees]` a held drawing trembles; the camera's slow breath, 0 to 0.2 | `false`, `[0, 0]`, 0 |
| `texture` | over every frame: `["fiber", "halftone", "scanlines", "bloom"]` or `{"fiber": 0.6}` (strength 0 to 1): paper fibers, a print's dot screen, a screen's lines, light bleeding from bright parts | none |
| `ease` | every arrival's curve: `snappy`, `soft`, `bouncy`, `linear` | each arrival's own |
| `stagger` | frames between elements that arrive on the same cue (a scene may set its own) | 0 |
| `type_scale` | every shared text kind's type larger or smaller (0.5 to 2.5): "bigger type" without touching the scene | 1 |
| `background` | the field: `"ROLE"`; `{"color": ROLE, "glow": ROLE, "vignette": 0.3}`; `{"gradient": [ROLE, ROLE], "angle": 90}`; `{"picture": "file.png", "fit": "cover", "tint": ROLE, "tint_amount": 0.4}` | the base's world; a base's `background` redrawn in this palette |
| `kinds` | `{"KIND": {"field": value}}`: laid under every element of that kind (`arrive`, `leave`, `sound`, `color`, `font`, `size`, and the looks below). The scene's own fields win. | none |

**Faces.** `heavy` Archivo Black (blunt poster sans); `display` Bebas Neue (tall condensed
capitals); `condensed` Barlow Condensed Bold (a sturdy narrow grotesque); `geometric` and
`geometric-bold` Poppins (clean circles, tech and product); `rounded` Nunito extra-bold (soft,
friendly, children's); `soft-serif` Fraunces black (chunky soft 1970s serif); `slab` Arvo Bold
(typewriter-poster slab); `elegant` DM Serif Display (high-contrast fashion serif); `serif`,
`serif-italic` IM Fell (old printed book); `type`, `type-bold` Courier Prime (typewriter);
`mono` IBM Plex Mono (code, terminals); `pixel` Press Start 2P (8-bit games); `hand` Caveat
(handwriting); `marker` Caveat Brush (felt marker). A face the person supplies (`.ttf`, `.otf`)
goes in `motion/styles/fonts/`, named from `motion/styles/`: `"title": "fonts/Brand-Bold.otf"`.

## Looks on any element

Fields the shared kinds take (set them per element, or for a whole style under `kinds`):

- `wobble` (px): a hand-cut edge on a `shape`; on `ink`, the hand's jitter (0 is a clean line).
- `rough` (px): a torn or cut-paper edge; `torn: ROLE` shows a ragged paper rim of that color
  under it. On a style drawn on twos the edge is redrawn every two frames; `redraw: false` holds it.
- `texture` on a shape's fill: `halftone` (a dot screen deepening to one corner) or `crayon`.
- `shadow` (true, or 0 to 1), `glow` (a role, or `{"color", "size", "strength"}`), `misprint`
  (a role, or `{"color", "dx", "dy"}`: a second ink off register).
- `idle`: `float`, `sway`, `pulse`, or `{"move", "amount", "period"}`: a resting piece keeps moving.
- `arrive_ease`: one element's easing. `leave`: `fade`, `pop`, `slide`, or `cut`; text and ink
  fade out and pieces pop away by default.

`cutroom motion kinds NAME` prints every kind's fields. Any element may arrive by `grow`,
`from-left`, `from-right`, `from-above`, or `wipe` too. Placement: `screen: [x, y]` is the
fraction of the frame where the piece's center sits (`anchor` moves that point on text);
`place` is a spot in the world, which the camera moves; `dx`, `dy` nudge either.

## Code: `NAME.py`, and animation

Write code only for what data cannot say: a new kind of piece, or something that moves by
itself. The file may import `motionkit.core`, `motionkit.elements` (`kind`, `Ctx`, `Element`),
`cv2`, and `numpy`, and expose `KINDS = {"name": draw}`, plus `build_world`, `overlay`,
`problems`, `props`, `demo`, `skeleton`, `draft`, or a whole `STYLE`, each replacing the base's.
A failing file prints its traceback.

A kind is `draw(ctx, el)`, called once a frame while the element shows. `el` reads the scene's
fields (`el.get("drops", 180)`). `ctx` is the frame: `canvas` (float RGB, `H x W x 3`), `f`, `t`
(seconds), `fps`, `W`, `H`, `age(el)` (frames since it arrived), `progress(el)` (0 to 1 over its
time on screen), `rng(el)` (randomness seeded by the element: the same in every frame and
process), `color(role)`, `arrival(el)` (its arrival's scale, opacity, dx, dy), `screen(el)`
(where the scene placed it), `piece(key, make)` (made once, kept), and `put(el, piece, x, y)`
(laid with its arrival, leaving, looks, and idle). Draw what
moves from `t` alone, so any frame draws the same on its own. `@kind(moves=True)` tells `check`
it is never still; `sound="none"` makes it silent; `looks=True` gives its `put` pieces the looks.

Worked example, run in a project folder: rain that falls by itself.

```sh
cutroom motion style new noir --base words --code
cat > motion/styles/noir.py <<'EOF'
from motionkit import core
from motionkit.elements import Ctx, Element, kind
import cv2, numpy as np

@kind(arrive="fade", sound="none", moves=True)
def rain(ctx: Ctx, el: Element) -> None:
    """Rain over the frame. Fields: `drops` (180); `speed` (px a second, 1800); `color` (role, `ink`)."""
    r = ctx.rng(el)
    n = int(el.get("drops", 180))
    x, y = r.uniform(0, ctx.W, n), r.uniform(0, ctx.H, n)
    speed = r.uniform(0.7, 1.3, n) * float(el.get("speed", 1800))
    y = (y + speed * ctx.t) % (ctx.H + 120) - 60
    x = (x + y * 0.12) % ctx.W
    streaks = np.zeros((ctx.H, ctx.W), np.uint8)
    for x0, y0, length in zip(x, y, speed / ctx.fps):
        cv2.line(streaks, (int(x0), int(y0)), (int(x0 - length * 0.12), int(y0 - length)), 255, 2, cv2.LINE_AA)
    core.blend_mask(ctx.canvas, streaks, 0, 0, ctx.color(el.get("color", "ink")), 0.4 * ctx.arrival(el)[1])

KINDS = {"rain": rain}
EOF
cutroom motion new noir --name rainy
echo "The city never sleeps. It just changes shifts." > motion/rainy/script.txt
cutroom motion time motion/rainy --script motion/rainy/script.txt --seconds 5
cat > motion/rainy/scene.json <<'EOF'
{"style": "noir", "size": "1080x1920", "fps": 30, "voice": null, "timing": "timing.json",
 "elements": [
  {"id": "rain", "kind": "rain", "at": "start", "until": "end"},
  {"id": "p1", "kind": "phrase", "at": {"word": "The"}, "until": {"word": "It"}, "text": "The city *never* sleeps."},
  {"id": "p2", "kind": "phrase", "at": {"word": "It"}, "until": "end", "text": "It just changes *shifts*."}]}
EOF
cutroom motion check motion/rainy && cutroom motion stills motion/rainy --count 4
```

`check` prints `no problems`; the stills show white type over slanted streaks, and each frame's
rain lies lower than the last.

## Starting from a reference picture

`cutroom motion style from refs/look.png --name poster` measures the palette by role, a light or
dark field, the grain, and the edges: flat graphics, drawn by hand (which turns on twos and
boil), or continuous tone (a photograph, render, or wash: no boil). It prints every role's
contrast on the field and lifts an accent under 3:1 until it reads, saying so; it guesses fonts
only where it finds lettering. Set the fonts, composition, and motion yourself from the picture.

## Trying directions

`directions` draws a few frames of each direction, one row each, on one sheet, with no voice
(timing from `timing.json`, else `script.txt`, else the scene's cue words). Two forms:

- **One scene, several styles** (`motion/SCENE --styles A,B`): the same layout in each style, so
  they differ in palette, type, texture, and motion. Writes `motion/SCENE/directions/A.jpg`, ....
- **Several scenes** (`motion/A motion/B motion/C`), each with its own style and layout, so they
  differ in composition too. Writes `motion/directions/SCENE-STYLE.jpg` (the scene's name alone
  where the style has the same one).

The combined sheet is named by its rows, `directions-A-B-C.jpg`, so a later round never
overwrites the one the person chose from. A style that fails to load or cannot draw the scene
is skipped with the reason; a kind it lacks is left out and named; a color role it lacks is
drawn as the nearest of `paper`, `ink`, `accent`, `sheet`, `on-sheet` and said.

## What `check` measures

Text must sit on the frame and inside the safe area where the camera rests (a drifting camera
may cross the margin a little; fitted text allows for it). Text of `text`, `phrase`, `slam`, and
`typed` is measured on what is drawn behind it and must read at 2.5:1 or more (aim for 3:1: under
it is hard on a phone); letters on a plate or tag must read on it at 3:1 in the palette. Nothing
may hold still for over 1.5 s. A repeated problem prints once with a count.

## Timing before the voice

`time --script FILE` without a voice makes up timing at a speaking pace; `--seconds N` spreads
the script so its last word ends at N seconds, a draft to a target length. The video runs to the
last word's end plus `tail` (seconds, 1.3), or `length` seconds where the scene sets it.
`voice_start` is in frames (4): when the first word is said, so a title can land first. The
recorded voice's timing replaces the draft.

## Pitfalls

- A cue is `{"word": "Water"}`, never the bare word; every element needs `until`.
- A camera key's zoom goes inside `view`: `{"at": ..., "view": {"zoom": 1.1}, "dur": 60}`.
- Kind defaults belong to the style: give the fields a scene depends on in the scene itself
  (`"fill": null` on an outline), or another direction draws its own.
- An element drawn later lies on top. Put a shape before the text it frames.
- On a `sheet` plate use `on-sheet` type, not `ink`. A white sheet on cream paper all but
  disappears: darken it, or give it a `shadow`.
- `background` replaces the base's world (a `map`-based style with one has no map); a
  `build_world` in `NAME.py` wins over it. `map` needs `"world": {"region": ...}` in the scene.
- `"sound": "none"` silences one element; the scene's `"sounds": "none"` silences all.
- Something that animates by itself counts as still to `check` unless its kind says
  `moves=True` (a `build_world` world: `moves = True` on it).
