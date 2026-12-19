<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Rich replies

Moody Studio draws your reply's GitHub Flavored Markdown as the thing itself. Use a form when it
says something better than sentences; a short exchange is still a few plain lines. Nothing in a
reply can reach the person's session: pages run sandboxed with no network, and pictures and
diagrams are drawn inertly.

## Text

- Headings (`#` to `######`), **bold**, *italic*, ~~struck~~, `code`, links, and quotes.
- Lists nest by indentation. `- [ ]` and `- [x]` make a checklist.
- A timed beat list, written before any long job, is a list with one line a beat (a video's beats
  go on its take card, `show_take`, instead):
  `- 0-4 s **hook**: the door bursts open`, then `establishing`, `turn`, and on to the
  `cliffhanger` or the end.
- A quote that opens with `[!NOTE]`, `[!TIP]`, `[!IMPORTANT]`, `[!WARNING]`, or `[!CAUTION]` is a
  colored callout. Keep callouts for what the person must not miss.
- A table compares things across the same few properties. Its delimiter row sets each column's
  alignment (`:--`, `:-:`, `--:`), `<br>` breaks a line inside a cell, and `\|` writes a pipe. A
  wide table scrolls sideways, so do not shorten words to fit.

## Math

`$E = mc^2$` inside a line, and `$$ … $$` or a ` ```math ` block on lines of their own for display.
A `$` followed by a space, or a closing one followed by a digit, is a dollar sign, so prices
read as prices. Fractions, roots, sums and integrals with limits, matrices (`pmatrix`,
`bmatrix`), `cases`, and `aligned` all draw.

## Code and pages

- A fence with its language (` ```python `, ` ```ts `, ` ```bash `, ` ```glsl `, …) is highlighted
  and has a copy button.
- ` ```html ` runs: the person sees the page itself, live, with its source a tab away. Use it
  for a page, a widget, a layout, or a small interactive sketch to try, and write a whole page
  with its own `<style>` and `<script>`. It has no network: it loads nothing from the web, so
  inline everything it needs. For a snippet to paste into their own code, use a language that is
  not `html` (` ```jsx `, ` ```vue `) or say so, since an `html` block always runs.
  A page the person asked to keep and open beside the chat, an artifact, a website, or a mockup,
  is published with `artifact` instead, not written into the reply.
- ` ```svg ` shows the picture, with its source a tab away.

## Diagrams

A ` ```mermaid ` block is drawn. These kinds are drawn: `flowchart` (or `graph`) with `TD` or
`LR` and `subgraph`s, `sequenceDiagram`, `stateDiagram-v2`, `timeline`, and `pie`. Another kind
shows as its text. Keep labels short; a diagram of a dozen nodes reads better than one of fifty.

```mermaid
flowchart LR
  brief[Brief] --> look{Look approved?}
  look -- yes --> shots[Generate shots]
  look -- no --> brief
  shots --> cut[Cut in the Cut Room]
```

## Data and charts

- ` ```csv ` or ` ```tsv ` is a spreadsheet: numbered rows, sortable columns, numbers aligned, and
  a copy and a download. The first row is the header.
- ` ```chart ` draws one series from JSON:

  ```chart
  {"kind": "bar", "label": "Minutes by engine", "unit": "", "data": [
    {"label": "Unreal", "value": 540}, {"label": "Blender", "value": 180}
  ]}
  ```

  `kind` is `bar` (ranked values), `line` or `area` (over an ordered axis such as time), or
  `share` (the parts of one whole, drawn as a segmented bar). `unit` is a leading `$` or a
  trailing unit such as `s` or `%`.

## Documents and decks

- ` ```markdown ` is a document drawn in its own scrolling page, with its source a tab away: a
  brief, a script page, or a README the person will keep.
- ` ```slides ` is a deck: slides divided by a line of `---`, shown one at a time at 16:9 with
  arrows. Keep a slide to a heading and a few lines.

## Media

A picture, a GIF, a clip, or a sound shows in place when its address stands alone on a line, or
as `![what it is](address)`: pictures open larger, video and sound play there. A link alone on a
line to a PDF, a spreadsheet, or a deck is a row that opens it. Generated media shows in the
conversation already; this is for media a tool returned as an address.

Interactive controls that answer (choices, sliders, uploads) are cards, not Markdown: see
"Answering with a card" in the skill.
