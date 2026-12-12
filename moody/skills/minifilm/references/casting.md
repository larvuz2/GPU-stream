<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Casting: the sheet, the pictures cut from it, and the voices

Every face in a mini film comes from one cast sheet you generate, and every speaker's voice from
three the person heard. Paths here are relative to the project's folder; `minifilm/<slug>` is the
run folder (plan.md), and `<slug>` is the film's short name, which also starts every tag of the
film (`@slice-cook`).

## The people

Up to four. Each has an id (a lowercase slug: `cook`, `girl`, `woman`, `old-cook`), a
description, and marks, written into `plan.json` under `people`:

- **describe**: age, build, skin, hair, eyes, and what they wear, in one sentence of plain
  nouns. "A broad man of 55 with olive skin, a shaved head, heavy brows, a gray apron over a
  white T-shirt."
- **marks**: what makes this face this face, repeated word for word in every prompt that shows
  them: "a pale burn scar across the back of his left wrist, a chipped front tooth."

Two ages of one person are two people on the sheet, with the same marks in both and the second
description saying whose older or younger self it is ("the cook 20 years older: thinner, white
stubble, reading glasses on a cord, the same burn scar, the same chipped tooth").

## The sheet

One picture with every person side by side, made in one call so they share the light and the
grain, and so two ages of one person come out as one face. Its grid follows the cast:

| People | Grid (`cast_sheet`) | `aspect_ratio` |
|---|---|---|
| 2 | `cols: 2, rows: 1` | `"3:2"` |
| 3 | `cols: 3, rows: 1` | `"21:9"` |
| 4 | `cols: 2, rows: 2` | `"3:4"` |

`order` lists the ids left to right, then top to bottom, exactly as the prompt places them.

```text
generate_image(prompt="A cast sheet: a 2 by 2 grid of four separate head-and-shoulders portrait photographs, divided by
  thin plain white gaps, the four portraits filling the whole picture to its edges: not a print, a page, or a board
  lying on a surface. Each person alone in their own cell on the same plain warm gray backdrop, soft window light from
  the left, each looking just past the camera with a calm face. Top left: a girl of 15, slight, light brown skin,
  long dark braid, a dusting of freckles over her nose, a small mole under her right eye, an oversized green school
  cardigan. Top right: the same girl at 35, clearly the same face, the same freckles and the same mole under her
  right eye, hair cut to the shoulders, a charcoal wool coat. Bottom left: a broad man of 55 with olive skin, a
  shaved head, heavy brows, a pale burn scar across the back of his left wrist, a chipped front tooth, a gray apron
  over a white T-shirt. Bottom right: the same man at 75, clearly the same face, thinner, white stubble, reading
  glasses on a cord, the same burn scar and chipped tooth, a faded flannel shirt. Photoreal, 35mm film, fine grain,
  real skin. No words, letters, numbers, or logos.",
  aspect_ratio="3:4",
  save_to={"section": "Mini film", "name": "The Extra Slice, cast sheet A", "tag": "@slice-cast-a"})
```

Make two sheets in one step, the same call twice with its own entry each (`@slice-cast-a`,
`@slice-cast-b`): a card names a picture by its entry's tag, so each sheet needs an entry of its
own. Look at both yourself (`library_look(tags=["@slice-cast-a", "@slice-cast-b"])`): every cell
holds one person, the two ages read as one face, nobody is lettered, and the grid fills the
picture, with no table or paper edge round it. Make again what fails before the person sees it.
A sheet whose two ages are two different faces, or whose faces miss their description, is made
again with what the two ages share said first and together, before each age's own
differences: "Middle and right are one woman at two ages, the same face, both with ...,
warm brown skin, dark brown eyes. Middle: ... Right: ..." Then say one plain line on your pick ("B: the two ages of the cook
read as one man") and show the two on one card, with no captions:

```json
{
  "title": "The cast",
  "components": {"type": "pick", "id": "sheet", "columns": 2, "options": [
    {"value": "a", "label": "A", "image": "slice-cast-a"},
    {"value": "b", "label": "B", "image": "slice-cast-b"}]},
  "submit": "These are the people",
  "waits": true,
  "media": [{"tag": "@slice-cast-a"}, {"tag": "@slice-cast-b"}]
}
```

## The pictures cut from the sheet

A whole sheet given as a reference leaks its grid and its other faces into the still, so each
still is given only the people in it, one picture each.

1. Bring the chosen sheet into the run folder (plan.md, "Bringing files in") as
   `minifilm/<slug>/refs/cast.png`.
2. Cut it: `workspace(command="cutroom minifilm refs minifilm/slice", description="Cut the cast
   sheet into one picture a person")`. It writes `refs/<id>.png` for each id of
   `cast_sheet.order`.
3. Look at the pieces: `preview(engine_id="workspace", paths=["minifilm/slice/refs/girl.png",
   ...], caption="The cast", look=true, step=true)`. Each piece is one whole face with no edge
   of its neighbor. `refs` finds the cells by the plain gaps between them, so a margin round the
   grid is left out; where it says it divided the sheet evenly instead (cells drawn touching),
   a piece with its neighbor's edge is the sheet made again with plain gaps.
4. Keep each in the library under its person's tag, with the description and marks as its
   description, so a prompt names it by tag:

```text
library_keep(engine_id="workspace", path="minifilm/slice/refs/cook.png",
  save_to={"section": "Mini film", "name": "The Extra Slice, the cook", "tag": "@slice-cook",
  "description": "a broad man of 55 with olive skin, a shaved head, heavy brows, a gray apron over a white T-shirt; a pale burn scar across the back of his left wrist, a chipped front tooth"})
```

## The voices

The speech model is `generate_audio`'s `speech` kind: thirty named voices, each an adult voice,
with a line of direction (`style`) for how it is said, which is not spoken. A child in the film
has no voice and no lines.

For each speaker, three candidates: the same short sentence the character might say that is not
in the film, the same `style`, three different `voice` names that could fit their age and
weight, each its own call and entry.

```text
generate_audio(kind="speech", prompt="Sit anywhere you like. The coffee is fresh, more or less.",
  voice="Charon", style="a man in his fifties, low, warm, unhurried, a little gravel",
  save_to={"section": "Mini film", "name": "Cook, voice A", "tag": "@slice-cook-voice-a"})
```

Show them on a card whose options carry `audio` and whose media say `"kind": "audio"` (the
`cards` skill, "Sounds, compared by ear"), with "This is his voice" as the submit. Write the
picked voice and its `style` into the person's entry metadata (`library_upsert`, `"voice":
"Charon"`). Two ages of one person keep the same voice with a different `style` ("the same man
at 75, slower, thinner, a little breath between words").

## The lines

One call a line, in the picked voice, the exact words of the plan, saved under the line's shot:

```text
generate_audio(kind="speech", prompt="Kitchen made too much.",
  voice="Charon", style="a man in his fifties, low and offhand, as if it is nothing",
  save_to={"section": "Mini film", "name": "The Extra Slice, line s03", "tag": "@slice-s03-line"})
```

Make every line in one step. Bring each into the run folder as `vo/<shot id>.wav`, trimmed of
silence at both ends (plan.md). A line said with the wrong stress is made again with the stress
written into `style` ("lean on too"), or `count=2` to hear two takes; the person picks by ear.
