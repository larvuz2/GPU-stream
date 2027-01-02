<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Chart Story (`chart`)

Numbers that build on the words that name them. Every chart sits on one large page of warm
paper, the camera moving from chart to chart as the story goes on and pulling back at the end
to show the whole page. Bars grow, lines draw along, rings sweep in, and big numbers count up,
each on its own word, with the slightly restless, hand-laid feel of the paper styles: drawn on
twos, a light boil, ink revealed along its path, paper grain. Every chart names its source.

## What it is for

A story whose point is a number, or how numbers compare or change:

- a statistic that surprises ("we are 8.09 billion");
- how something grew or fell over time (prices, population, temperatures);
- who leads and who caught up (countries, companies, teams over the years);
- what share of a whole something is ("one in three people");
- a before and after.

It is not for a story about places (that is `map`), about how something works (`sketch`), or
about how people and events connect (`board`). A video that only states one number with no
chart around it is better as a `counter` in `words`.

## The look

- Warm paper (`paper`) with a sparse dot grid, ink type (`ink`), and one green accent
  (`accent`) for the one thing each chart is about: the highlighted bar, the share that
  matters, the after. Everything else is a muted gray (`muted`). When everything is green,
  nothing stands out.
- Light, minimal structure: dotted gridlines and thin rules in `faint`, ticks and the source
  in `soft`. No boxes around charts, no 3D, no shadows.
- Type: titles in a heavy sans, decks in a serif italic, labels in a bold typewriter face,
  figures in a tall condensed display face (Bebas Neue), handwritten notes on lines, and the
  source in a small typewriter face (Courier Prime) under a rule at the bottom of each chart.
- Each chart fills its panel: the panel is exactly the frame's safe area (65 px from the sides
  of a 1080 px frame, and in a vertical frame out of the top tenth and bottom fifth), so the
  type reads on a phone and nothing sits under the app's buttons.
- The page: panels in a grid in reading order, with gutters, crop marks, and a color bar, so
  the final pull-back looks like a printed sheet of charts.

Colors are roles, never hex: `paper`, `ink`, `accent`, `muted`, `soft`, `faint`, `sheet`,
`on-sheet`.

## The page and the camera

The scene's `world` names the panels, one per chart, in the order they are read:

```json
{
  "world": {"panels": ["question", "now", "climb", "race", "end"]}
}
```

Each panel's name is a place (an element's `place`) and a camera view. The view `page` shows
the whole page. A camera move goes to a panel a little before its chart starts, so the chart
builds with the camera resting on it:

```json
{
  "camera": [
    {"at": "start", "view": "question"},
    {"at": {"word": "in", "off": -10}, "view": "now", "dur": 16, "ease": "smoother"},
    {"at": {"word": "watch", "off": -14}, "view": "race", "dur": 22, "ease": "smoother", "arc": 0.35},
    {"at": {"word": "every"}, "view": "page", "dur": 40, "ease": "smoother"}
  ]
}
```

`panels` may also be a count (named `a`, `b`, `c`, ...), and `columns` sets how many panels a
row holds (by default about as many columns as rows). To start, `cutroom motion new chart
--name NAME` writes a page of three panels with a bar chart to copy.

## The shape of a video

One chart a panel and one idea a chart. A story that works:

1. **The surprising number** (`number`): big, on the first panel, counting up from the first frame
   (`"start": "start"`, else the page is empty until the count begins) and landed by second 3. "The
   last *billion* people took twelve years."
2. **The question** it raises (`headline`), with its key words in the accent. "How did the world
   reach *eight billion* people?"
3. **The comparison** (`bars`, `compare`, `units`): what makes the number mean something. The
   eighth billion took twelve years; the second took 122.
4. **The trend** (`line`, `race`): how it changed over time, with a note on the moment that
   matters ("then it took off").
5. **The takeaway** (`headline`): the one sentence to remember, then the camera pulls back to
   the whole page.

Between them, a `donut` or `units` grid answers "how much of the whole", and a `race` shows
who led and who caught up. Let the narrator pause briefly after each number: the chart needs a
moment, with the camera still, for the number to sink in before the next one.

`cutroom motion preview chart --out sheet.jpg` shows the built-in demo: how the world reached
eight billion, every kind on one page, with real numbers from Our World in Data and the UN
World Population Prospects 2024.

## The kinds

Every chart has an `id`, a `kind`, an `at`, an `until` (usually `"end"`, since charts stay on
the page), a `place` (its panel), and, for every kind that shows data, a `source`. Every chart
also takes `kicker` (a small accent label), `title`, and `deck` (a line under the title, such
as the units). Numbers take `decimals`, `prefix`, `suffix`, `separator`, `point`, and `compact`
(`true` writes 8.1B). Two charts can share a panel with `area`: `top`, `bottom`, `upper` (the
top 40%), `lower` (the rest), `left`, `right`, or four fractions `[x0, y0, x1, y1]` of the
panel; `check` names any other. `cutroom motion kinds chart` prints every field.

### `bars`: values side by side

Bars that grow on their cues, each value counting up at its end. Rows in a vertical frame,
columns in a horizontal one. Give a bar its own `at` to land it on the word that names it.
Bars stand on a zero line: a negative value's bar runs the other way (left of it in rows, down
from it in columns), with its figure at its end.

```json
{"id": "b", "kind": "bars", "at": {"word": "second", "off": -2}, "until": "end", "place": "pace",
 "kicker": "One more billion", "title": "Years each billion took", "suffix": " yrs", "highlight": "8th",
 "source": "Our World in Data, from HYDE 3.3 and UN World Population Prospects 2024",
 "data": [{"label": "2nd", "value": 122, "at": {"word": "hundred"}}, {"label": "3rd", "value": 33},
          {"label": "8th", "value": 12, "at": {"word": "eighth"}}]}
```

### `line`: a trend

A line drawn along from its first point to its last, a dot and a value tag riding its head,
over light gridlines; a soft accent fill under it. `end` is the word the line reaches today
on. An annotation puts a handwritten note on the moment that matters.

A point's x is always a number, such as a year; `check` refuses a word there. For months, use
1 to 12 and write their names under the axis with `x_labels` pairs, such as
`"x_labels": [[1, "Jan"], [6, "Jun"], [12, "Dec"]]`; a plain number in `x_labels` is written
as itself.

```json
{"id": "l", "kind": "line", "at": {"word": "centuries"}, "end": {"word": "up", "edge": "end"}, "until": "end",
 "place": "climb", "title": "Two centuries of people", "deck": "Billions, 1800 to 2023", "suffix": " bn", "decimals": 1,
 "points": [[1800, 0.98], [1900, 1.63], [1950, 2.49], [2000, 6.17], [2023, 8.09]], "x_labels": [1800, 1900, 1950, 2023],
 "annotations": [{"x": 1950, "text": "then it took off"}],
 "source": "Our World in Data, from HYDE 3.3 and UN World Population Prospects 2024"}
```

### `donut`: shares of a whole

Segments sweep in one after another; the highlighted share is in the accent and counts up in
the middle; each legend row arrives with its slice and counts up with it. Keep it to five
segments or fewer. Every value is zero or more, since a share cannot be negative (`check`
refuses one), and the shares are rounded so they add up to exactly 100%.

```json
{"id": "d", "kind": "donut", "at": {"word": "asia", "off": -2}, "until": "end", "place": "where",
 "title": "The world by continent", "highlight": "Asia", "source": "UN World Population Prospects 2024",
 "data": [{"label": "Asia", "value": 4776.7}, {"label": "Africa", "value": 1479.7},
          {"label": "Americas", "value": 1041.8}, {"label": "Europe", "value": 747.0}, {"label": "Oceania", "value": 45.6}]}
```

### `number`: the big number

A number counting up from zero in the tall display face and landing with an accent stroke
under it, a line of words below. The title arrives at `at`; the count runs from `start` (the
word the number begins) to `end` (its last word).

```json
{"id": "n", "kind": "number", "at": {"word": "in"}, "start": {"word": "numbered"}, "end": {"word": "nine", "edge": "end"},
 "until": "end", "place": "now", "kicker": "World population, 2023", "value": 8.09, "decimals": 2,
 "label": "billion people", "source": "UN World Population Prospects 2024"}
```

### `race`: who leads over time

A bar race: values move between keyframes, the bars re-sort smoothly as one passes another
(the one passed hides its label and value and slips under, so no two rows' words ever print over
each other), and the year ticks in the corner. Put each key on the
word that names its year or its turn; the top eight show in a vertical frame, six in a
horizontal one. Every value is zero or more (`check` refuses a negative one).

```json
{"id": "r", "kind": "race", "at": {"word": "watch"}, "until": "end", "place": "race", "highlight": "India",
 "title": "Most populous countries", "deck": "Millions of people", "source": "UN World Population Prospects 2024",
 "keys": [{"at": {"word": "race"}, "label": "1950", "values": {"China": 544.0, "India": 346.3, "United States": 154.2}},
          {"at": {"word": "india", "off": 4}, "label": "2023", "values": {"China": 1422.6, "India": 1438.1, "United States": 343.5}}]}
```

### `units`: one in so many

A grid of people (or dots, squares, or any line icon) popping in, then `count` of them turning
to the accent on `mark`, under a big "35 IN 100". Use 10, 20, or 100 units, so the grid divides
evenly and the count is easy to see. An `icon` other than `person`, `dot`, or `square` is a
line icon's exact name (`cutroom motion icons WORDS` finds it); `check` refuses a near miss
such as "man", naming the icons it could mean.

```json
{"id": "u", "kind": "units", "at": {"word": "more", "off": -2}, "mark": {"word": "india", "nth": 1}, "until": "end",
 "place": "share", "title": "More than one in three people", "total": 100, "count": 35, "icon": "person",
 "source": "UN World Population Prospects 2024"}
```

### `compare`: before and after

Two values side by side, each a label, a counting figure, and a block to scale; once the
right one lands, the change is written over the shorter block with an arrow to the taller.
`change` is `percent` (`+550%`), `times` (`x6.5`), or any short text; from a left value of 0
neither `percent` nor `times` writes anything. Both values are zero or more, since a block
stands on the baseline (`check` refuses a negative one).

```json
{"id": "c", "kind": "compare", "at": {"word": "africa", "off": -2}, "until": "end", "place": "africa",
 "title": "Six and a half times as many", "deck": "Millions of people", "suffix": "M",
 "left": {"label": "1950", "value": 227.8, "at": {"word": "two"}},
 "right": {"label": "2023", "value": 1479.7, "at": {"word": "nearly"}},
 "source": "UN World Population Prospects 2024"}
```

### `headline`: the question and the takeaway

A sentence in heavy type, typed on and filling its panel, the words marked `*like this*` in the
accent, with an accent stroke under its last line. It shows no data, so it takes no source.

```json
{"id": "q", "kind": "headline", "at": "start", "until": "end", "place": "question", "kicker": "The question",
 "text": "How did the world reach *eight billion* people?"}
```

## Pitfalls

- **A number without a real source.** Every number on screen is real, checked by `research`,
  and named by its chart's `source`: who published it and when ("UN World Population
  Prospects 2024"), never "studies show". `check` refuses a data chart with no source or a
  blank one. Never invent a number to fill a chart; leave the chart out instead.
- **The voice and the chart disagree.** The narrator says "nearly one point five billion";
  the chart writes 1,480M. Both come from the same figure, rounded for reading. Never let the
  voice say a number the chart does not show.
- **Two ideas in one chart.** One chart answers one question. Three series on one line, a
  donut of twelve slices, or a race of thirty countries is a chart nobody reads on a phone.
  Highlight the one thing that matters; group the rest ("Everyone else").
- **Too many digits.** Round for reading: 8.09 billion, not 8,091,734,930; `compact` and
  `decimals` do it. Keep the units in the deck or the suffix, the same on every bar.
- **Labels too long.** A bar or race label is a name or a year: "United States", not "The
  United States of America (2023 estimate)".
- **Words that do not fit.** A deck takes up to three lines, a source two, and a column's label
  two. A longer one is set a little smaller, down to three quarters of its size, and past that
  `check` names the words that would be cut, so shorten it.
- **Negative numbers.** Bars show them, running the other way from zero. A donut, a race, or a
  compare cannot, and `check` refuses them: show a fall as a `line`, or as `bars`.
- **Leaving before the chart lands.** A camera move that starts as a chart finishes leaves the
  viewer no time to read it. Move on a breath after the last number lands, with the camera
  still. `check` reads a chart's text at the first frame the camera rests after the chart
  settles, so a chart the camera never rests on is never checked at all.
- **Long gaps.** A panel where nothing moves for more than 1.5 seconds is reported by `check`.
  Give the count a `start` and `end` that span the words, cue the next bar or the right side
  of a compare earlier, or move the camera.
- **Cues on the wrong repeat.** A word said twice ("India", "billion") needs `"nth"` (0 is the
  first).
- **Hex colors.** Use the roles; a scene with `"#ff0000"` is refused.
