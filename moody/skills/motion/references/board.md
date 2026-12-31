<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Evidence Board (`board`)

A corkboard in a wooden frame, filled clue by clue as the story is told. Polaroids, typed index
cards, newspaper clippings, and handwritten sticky notes slap onto the cork and a push pin goes
into each; red string pulls across from pin to pin and hangs in a slack curve that sways a
little; a marker circles a face or underlines a time; and at the end a rubber stamp slams on
over the whole web. The camera flies from pin to pin and pulls back to show how everything
connects.

## What it is for

A story whose point is how things connect:

- a mystery or a true-crime case, clue by clue;
- a cold case or an unsolved question ("where was the car?");
- "how X connects to Y": a company and its shell companies, an idea and the people it passed
  through, a family tree with a secret in it;
- a timeline of evidence that leads to one answer, or to none.

It is not for how something works (that is `sketch`), for numbers (`chart`), or for a journey
across places (`map`). A story with one clue and nothing to connect it to is better as a
`words` video.

## The look

- Warm cork with a fine texture and a dark wooden frame, the wall beyond it seen only in shots
  of the whole board.
- Pieces, each with a small seeded lean and a soft shadow, so the board looks pinned by hand:
  - **polaroid**: a square snapshot with a handwritten caption under it;
  - **card**: a ruled index card in a typewriter face (Courier Prime), a title above a red
    rule;
  - **clipping**: a newspaper headline in a heavy serif, a dek in italic, a date, columns of
    text, a halftone picture, and a torn bottom edge;
  - **sticky**: a yellow square with a handwritten note;
  - **photo**: a bare print with a thin white border.
- Push pins in red, yellow, blue, green, or white, lit from the upper left.
- Red string between pins, drawn over every piece and under every pin head.
- Marker in the same red: circles, underlines, arrows (the shared `ink` kind).
- A rough rubber stamp in the string red, tilted, with gaps in its ink.

Pictures are silhouettes, never faces: `picture` names a built-in subject, a `person`, a
`house`, a `car`, a `building`, a `tree`, or a `boat`, each a dark shape against a lighter
backdrop, shown as an aged print; `check` reports any other name. A picture from the project
goes in `file` instead (a path beside the scene, inside the project folder) and shows as a
faded grayscale print or halftone; it must be the person's own picture, and never a real
person's face, a logo, or a brand.

Colors are roles, never hex: `paper` (cork), `ink`, `accent` and `string` (the red), `sheet`,
`on-sheet`, `cork`, `newsprint`, `sticky`, `white`, `wood`, `wall`.

## The board and the camera

The board is sized from what the scene pins on it: the cork reaches 480 px (`world.margin`)
past the outermost piece, and further wherever a camera shot would otherwise see past it, so
only the shots of the whole board show the frame. Places are plain world pixels: put the first
piece near `[500, 500]` and lay the rest out around it, a few hundred pixels apart.

Named views:

- every pinned piece's id frames that piece with room around it (`"view": "p1"`);
- `wide` frames everything pinned;
- `board` frames the whole board in its frame.

A `{"box": [x0, y0, x1, y1]}` view fits that rectangle into the safe area, which is the way to
frame two pieces and the string between them.

### Framing a shot so no writing is cut

While the camera rests, every piece's writing (a caption, a card's lines, a headline and its
columns, a note, a stamp) is either wholly inside the safe area or wholly out of the frame:
`check` reports writing an edge cuts, or that reaches into the margin, at any resting shot, not
only the first. The paper around the writing may run off an edge; the words may not. A vertical
frame keeps its top tenth and bottom fifth clear as well, and it is tall: a shot two pieces
wide shows most of a board top to bottom, so everything it shows has to sit inside its safe
area or be left out whole.

- A close shot of one piece (its id) frames it with room around it, and more cork above and
  below a small piece in a vertical frame. If a neighbor's caption peeks in at the edge, move
  the two pieces apart until `check` is clean; the demo needed 200 to 300 px of bare cork
  between one piece's writing and the next piece's paper.
- A box for two pieces often has to hold a third whole, or leave it out, rather than slice it.
  Grow the box until the third piece's writing is inside it, or move the box until that writing
  is past the edge, and check both orientations: the same box shows more above and below in a
  vertical frame and more to the sides in a horizontal one.
- Run `cutroom motion check` after every camera change; it names the shot and the piece.

The demo's camera, vertical and horizontal alike:

```json
{
  "camera": [
    {"at": "start", "view": {"at": [566, 580], "zoom": 1.5}},
    {"at": {"word": "photo", "off": -4}, "view": "p1", "dur": 50, "ease": "out"},
    {"at": {"word": "witness", "off": -6}, "view": "c1", "dur": 20, "arc": 0.25},
    {"at": {"word": "station", "off": -2}, "view": {"box": [-160, 380, 750, 1240]}, "dur": 20},
    {"at": {"word": "later", "off": -2}, "view": "n1", "dur": 22, "arc": 0.25},
    {"at": {"word": "story", "off": -2}, "view": {"box": [380, 370, 1300, 1515]}, "dur": 20},
    {"at": {"word": "note", "off": -6}, "view": "k1", "dur": 20, "arc": 0.3},
    {"at": {"word": "car", "off": -8}, "view": {"box": [770, 980, 1295, 2255]}, "dur": 20},
    {"at": {"word": "every", "off": -6}, "view": "p2", "dur": 20, "arc": 0.25},
    {"at": {"word": "leads", "off": -2}, "view": {"box": [445, 385, 1525, 2095]}, "dur": 18},
    {"at": {"word": "house", "off": -4}, "view": "wide", "dur": 26},
    {"at": {"word": "not"}, "punch": 1.06, "dur": 18},
    {"at": {"word": "close"}, "view": {"box": [-185, 380, 1465, 2120]}, "dur": 50, "ease": "smooth"}
  ]
}
```

The station shot holds the photo and the card. The story shot holds the photo and the
clipping, and the car shot the clipping and the note; in a horizontal frame each holds the card
whole as well. The leads shot holds the photo, the clipping, the note, and the house in a
vertical frame, and the whole web in a horizontal one.

Fly to a piece a few frames before its word so it lands with the camera resting on it; pull
back to a box holding two pieces when a string joins them; end on `wide` or a box just inside
it. `world` also takes `seed` (another cork).

## The shape of a video

1. **The hook** (first 3 seconds): one photo slaps onto the board and a red marker circles the
   detail that does not fit, on the word that says it. A polaroid of a silhouette, its caption the
   question it raises ("Who is he?"). The camera is on it from the first frame, not on the empty
   board, and pushes in; a second pin, or the question on a sticky note, lands by second 3, since a
   photo alone holds the board still.
2. **The evidence**: a card, a clipping, a photo, each on the word that names it, each joined
   to what it explains by a string pulled as the narrator connects them.
3. **The twist**: a sticky note with the question nobody asked ("Where was the car?").
4. **The web**: strings from the new clue back to the old ones; the camera pulls back to
   show them all.
5. **The ending**: a stamp on the answer, or on the lack of one ("Unsolved"), and a slow push
   into the whole web.

`cutroom motion preview board --out sheet.jpg` shows the built-in demo: a missing-person board
built clue by clue, every kind on one board.

## The kinds

Every element has an `id`, a `kind`, an `at`, and an `until` (usually `"end"`, since evidence
stays on the board). `cutroom motion kinds board` prints every field.

### `pin`: a piece of evidence

`place` is where its pin goes; the piece hangs from it, below and to both sides. `item` is
`polaroid`, `card`, `clipping`, `sticky`, or `photo`; `pin` is its color, `red`, `yellow`,
`blue`, `green`, or `white` (seeded from the id otherwise; `check` reports any other); `angle`
overrides its lean; `width` its size in world pixels. A polaroid's caption and a sticky note's
text are set at the largest size that fits; a long caption wraps onto a second line.

```json
[
  {"id": "p1", "kind": "pin", "item": "polaroid", "at": {"word": "started"}, "until": "end",
   "place": [560, 390], "picture": "person", "caption": "Who is he?", "pin": "red"},
  {"id": "c1", "kind": "pin", "item": "card", "at": {"word": "witness"}, "until": "end", "place": [60, 960],
   "title": "Witness", "lines": ["Seen at the station", "9:40 PM, alone", "Gray coat, no bag"], "pin": "blue"},
  {"id": "n1", "kind": "pin", "item": "clipping", "at": {"word": "paper"}, "until": "end", "place": [1060, 960],
   "headline": "Local man missing three days", "dek": "Police ask anyone who saw him to come forward",
   "picture": "car", "date": "Thursday, October 14", "pin": "yellow"},
  {"id": "k1", "kind": "pin", "item": "sticky", "at": {"word": "note"}, "until": "end", "place": [1320, 1780],
   "text": "Where was the car?", "pin": "green"}
]
```

### `string`: red string from pin to pin

`from` and `to` are pinned pieces' ids (it ties onto their pins) or places `[x, y]` (a bare
pin of its own, `white` unless `pin` names another color). `via` is a list of places or ids it
wraps around on the way: that is how a string is led round a piece instead of across its
writing. `slack` (1.02) is how much longer than straight it hangs; `dur` (14) the frames it
takes to pull across. `check` reports an end or turn that is neither a pinned piece's id nor a
place, and a string pulled before a piece it ties onto is pinned: cue the string on the same
word as its last piece, or later.

```json
[
  {"id": "s1", "kind": "string", "at": {"word": "station"}, "until": "end", "from": "p1", "to": "c1"},
  {"id": "s3", "kind": "string", "at": {"word": "car", "off": 6}, "until": "end", "from": "n1",
   "via": [[1500, 940]], "to": "k1", "dur": 18}
]
```

### `stamp`: the verdict

A rough rubber stamp slammed on at a tilt, in the string red. Its ink lies over whatever is
under it, so it reads across a headline or bare cork. `size` is its letters' height (90).

```json
{"id": "st", "kind": "stamp", "at": {"word": "not"}, "until": "end", "place": [1050, 1175],
 "text": "Unsolved", "size": 88, "shake": 9}
```

### `ink`: marker on the evidence

The shared kind: a `circle` round a face, an `underline` under a time, an `arrow` from a note
to what it means.

```json
[
  {"id": "i0", "kind": "ink", "shape": "circle", "at": {"word": "nobody"}, "until": "end",
   "place": [562, 532], "w": 150, "h": 180, "weight": 7, "dur": 14},
  {"id": "u1", "kind": "ink", "shape": "underline", "at": {"word": "nine"}, "until": "end",
   "points": [[-130, 1102], [-16, 1104]], "weight": 6, "dur": 10}
]
```

## Pitfalls

- **String across writing.** A string over a caption, a card's lines, or a headline is
  unreadable. Lay pieces out so each string leaves a card or clipping sideways through the
  clear band above its type, or comes down onto it from above; where it cannot, lead it round
  with a `via` bare pin. `check` reports a string that runs over a piece's words, as it hangs
  and as it sways; then look at the stills (`cutroom motion stills`) at every shot that shows a
  string, since a string that clears the words can still cross a face or a picture.
- **Pieces on top of each other.** Keep a piece's paper clear of the next one's: about 350
  px between pins side by side, more for a clipping (it is tall). `check` reports two pieces
  whose paper overlaps; overlap only on purpose, and then put the piece in front later in the
  scene.
- **Writing cut by the frame.** `check` reports a piece's writing that the frame cuts, or that
  reaches into the safe margin, wherever the camera rests. Frame as "Framing a shot so no
  writing is cut" says, then look at every resting shot on the stills, vertical and horizontal.
- **Real faces.** A true-crime story is about real people, but the board shows silhouettes and
  roles ("Witness", "Who is he?"), never a photo of a real person, a mugshot, or a logo.
- **Facts.** Every name, date, and time on a card or a clipping is true and checked by
  `research`, or plainly a reconstruction. Never invent evidence about a real case.
- **A web nobody can follow.** Five to seven pieces and four to six strings is a board people
  read on a phone. More clues are a second video.
- **Leaving before a piece lands.** A camera move that starts as a piece slaps on gives no
  time to read it. Arrive a few frames before the word, and move on a breath after.
- **Long gaps.** More than 1.5 seconds with nothing arriving or moving is reported by `check`.
  A marker circle, an underline, or a short camera move fills a gap.
- **Cues on the wrong repeat.** A word said twice needs `"nth"` (0 is the first).
- **Hex colors.** Use the roles; a scene with `"#ff0000"` is refused.
