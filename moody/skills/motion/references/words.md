<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Bold Words (`words`)

Big, heavy type on a near-black field. Each word lands on the frame it is said, and the one
word that carries the line comes in bigger, in the pink accent, with a hit. Nothing else is on
screen: the words are the picture, and the camera breathes slowly over them and punches in on
the strong words.

## What it is for

Something said, where the words themselves are the point:

- a quote, or a line from a talk or a podcast clip;
- a hot take, an opinion, a rule of thumb;
- motivation and advice ("start before you're ready");
- an announcement, a launch, a number worth shouting.

It is not for a story with places, people, or things to show; that is `map`, `theater`,
`board`, or `sketch`. It is not captions either. Captions put every word on screen in a small
strip; Bold Words puts a few words at a time on the whole screen and gives the key word a moment
of its own.

## The look

- A field of `#141414`, lit a little at its center and darker at the corners, with fine film
  grain and a little dust.
- Words in white (`ink`) in a heavy sans; a stack uses a tall condensed face; typed lines use a
  typewriter face.
- One accent, pink (`accent`), only on what matters: the emphasized word, a highlight block, an
  underline, a number, a small tag. When everything is pink, nothing is.
- Smooth motion on every frame: words pop, rise, drop, slam, or type on.
- Every block keeps inside one safe margin (6% of the frame's short side from every edge, and
  out of a vertical frame's top tenth and bottom fifth, where the app's buttons and captions
  sit). Type shrinks to fit rather than crossing it, highlight boxes and underlines included.
  In a horizontal frame a stack sits centered as a block, its lines flush left.

Colors are roles, never hex: `ink`, `accent`, `muted`, `paper`, `sheet`, `on-sheet`.

## The shape of a video

One phrase on screen at a time, each replacing the last as the voice moves on.

1. **Hook** (first 3 seconds): the claim, whole, its strongest word landing as a `slam`, with a
   `label` above it from the first frame ("HOT TAKE", "PART 2", a name). It starts on the claim's
   first word: a lead-in ("so I've been thinking") is cut, or in the person's own recording left in
   the voice while the claim is already on screen.
2. **Turn**: the line that changes the direction ("Here's the truth"), often a `stack` with an
   underline, then a `slam` for the punch ("IT NEVER COMES.").
3. **Push**: the reasons, one short phrase each; a `typed` line for a quiet aside; a `counter`
   for any number.
4. **Close**: the call to act, a `stack` with its last word in the accent, held to `"end"`.

Change the layout and the mark from one phrase to the next (fill, then stack, then a slam) so
the screen keeps changing shape. Three to six words is a phrase; more than eight is two.

## Start from the draft

With the timing made (`cutroom motion time`), the style writes a whole first scene for you:

```text
cutroom motion new words --name NAME --from motion/NAME/timing.json
```

It splits the words into phrases at full stops, pauses, and commas, never ending one on a word
like "the" or "at" or between two words of a name, emphasizes the strongest word of each, turns
a phrase with a number into a `counter`, a one-word phrase into a `slam`, varies layouts and
marks, and puts a beat at each sentence. Read it, then make it yours: pick
the words that really carry each line, add the label, and cut any phrase that says too much.

## The kinds

Every piece has an `id`, a `kind`, an `at`, and an `until`. `cutroom motion kinds words`
prints every field.

### `phrase`: words that fill the screen

A few words laid out as large as the safe area allows, each landing when it is said. The
phrase's `at` is its first word; every next word finds its own cue in the timing.

- `text`: `*word*` emphasizes (bigger, the accent, slammed in); `*a few words*` emphasizes
  several; `|` forces a line break.
- `layout`: `fill` (balanced lines at one size, the default), `stack` (each line as wide as the
  box, condensed, tight), `line` (one line).
- `mark`: how emphasis shows: `color` (default), `box` (a pink block behind the word, the word
  in black), `under` (an underline drawn on), `strike`.
- `arrive`: `pop` (default), `rise`, `drop`, `slam`, `type`, `none`; `em_arrive` for the
  emphasized words (`slam`).
- `punch`: `true` (or a zoom such as `1.08`) zooms the camera in on each emphasized word;
  `shake`: `true` or pixels.
- `quote`: `true` puts a large accent quotation mark above; `cite` a source line under it.
- `align` (`center`; `block` for a stack), `case` (`upper` or `keep`), `size` (the largest px
  allowed), `pos` (`top`, `middle`, `bottom`), `leave` (`cut`, `pop`, `fade`, `slide`).

```json
[
  {"id": "p1", "kind": "phrase", "at": {"word": "most", "off": -2}, "until": {"word": "here's", "off": -3},
   "text": "Most people *wait* for the perfect moment.", "arrive": "drop"},
  {"id": "p2", "kind": "phrase", "at": {"word": "here's", "off": -2}, "until": {"word": "it", "off": -3},
   "text": "Here's the *truth*", "layout": "stack", "mark": "under"},
  {"id": "p4", "kind": "phrase", "at": {"word": "you", "nth": 1, "off": -2}, "until": {"word": "start", "off": -3},
   "text": "You *make* it.", "layout": "stack", "mark": "box", "punch": true},
  {"id": "q1", "kind": "phrase", "at": {"word": "well"}, "until": "end",
   "text": "Well begun is *half* done.", "quote": true, "cite": "An old proverb"}
]
```

### `slam`: the punchline

A short line hitting the screen as wide as it goes, all at once, with a flash of the accent,
a shake, and a punch. Use it once or twice a video, on the line everything leads to.

```json
{"id": "s1", "kind": "slam", "at": {"word": "it", "off": -2}, "until": {"word": "you", "off": -3}, "text": "It never|comes."}
```

Fields: `text`, `color` (`accent`), `layout`, `shake` (px, 14; `false` for none), `punch`
(1.05; `false`), `flash` (`false` for none), `stagger` (frames between words, 0).

### `typed`: a quiet line

Typed on in the typewriter face as it is said, a letter a frame, with a pink caret. A change of
pace between loud phrases.

```json
{"id": "t1", "kind": "typed", "at": {"word": "start", "off": -2}, "until": {"word": "ninety", "off": -3}, "text": "Start before you're ready."}
```

Fields: `text`, `size`, `color`, `align` (`block`), `case` (`keep`), `caret` (`false` for none).

### `counter`: a number

A big number counting up to its value and landing with a hit, a line of words rising under it.
Give the value as a number, and the symbols as `prefix` and `suffix`.

```json
{"id": "c1", "kind": "counter", "at": {"word": "ninety", "off": -2}, "end": {"word": "percent", "edge": "end"},
 "until": {"word": "so", "off": -3}, "to": 90, "suffix": "%", "label": "of *success* is showing up"}
```

Fields: `to`, `from` (0), `end` (the cue it lands on), `decimals`, `prefix` ("$"), `suffix`
("%", "M"), `separator` (",", between thousands; `""` for a year, so 1935 does not read 1,935),
`label` and `label_at`, `color`, `punch` (`false` for none).

### `label`: a small tag

A small accent tag in tracked capitals above whatever is on screen with it; the phrase below
moves down to make room.

```json
{"id": "tag", "kind": "label", "at": "start", "until": {"word": "here's", "off": -3}, "text": "Hot take"}
```

Fields: `text`, `size` (46), `color` (`accent`), `ink` (`paper`), `tilt` (-2 degrees).

The shared kinds (`card`, `tag`, `note`, `text`, `piece`, ...) work here too, but a Bold Words
video rarely needs them.

## Pitfalls

- **Too many words at once.** More than eight words on screen makes small type; split the
  phrase. Every phrase should read at a glance on a phone.
- **Emphasis everywhere.** One emphasized word a phrase, at most; never a filler word ("the",
  "is"). The emphasis is the word the voice leans on.
- **Long gaps.** A phrase that sits still for more than 1.5 seconds is reported by `check`;
  cue the next phrase earlier, add a `punch`, or split the line.
- **Cues on the wrong repeat.** "you" said three times needs `"nth"` (0 is the first). `check`
  names how many times a word is said when the `nth` is too high.
- **Phrases overlapping.** End each phrase (`until`) a few frames before the next one's `at`
  (`"off": -3`), or two phrases will sit on top of each other.
- **A slam on a long line.** A slam is for two to four words; a longer line becomes small and
  loses its hit. Use a `phrase` with its key word emphasized instead (an emphasized word
  slams in by default).
- **Hex colors.** Use the roles; a scene with `"#ff0000"` is refused.
- **Text in the unsafe bands.** Leave `box` and `pos` alone unless you have a reason: the
  default layout already keeps clear of the app's buttons and captions, and `check` reports any
  text that crosses the margin.
