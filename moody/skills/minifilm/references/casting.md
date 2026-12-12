<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Casting: the sheet, the pictures cut from it, and the voices

Every face in a mini film comes from one cast sheet you generate, and every speaker's voice is
one you choose for them. Neither is a question for the person: you make the calls, say each in a
line, and they can ask for another face or voice once they have seen the film. Paths here are relative to the project's folder; `minifilm/<slug>` is the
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

Make the sheet, then look at it yourself (`library_look(tags=["@slice-cast-a"])`): every cell
holds one person, the two ages read as one face, nobody is lettered, and the grid fills the
picture, with no table or paper edge round it. A sheet that fails is made again before any
still. A sheet whose two ages are two different faces, or whose faces miss their description, is
made again with what the two ages share said first and together, before each age's own
differences: "Middle and right are one woman at two ages, the same face, both with ..., warm
brown skin, dark brown eyes. Middle: ... Right: ..." Where a film has two ages of one person,
make two sheets in one message (`@slice-cast-a`, `@slice-cast-b`) and keep the one whose ages
read as one face: they take as long as one. Say one plain line on what you kept ("The cast:
the two ages of the cook read as one man") and go on; no card asks the person to pick.

## The pictures cut from the sheet

A whole sheet given as a reference leaks its grid and its other faces into the still, so each
still is given only the people in it, one picture each.

1. Bring the sheet you kept into the run folder (plan.md, "Bringing files in") as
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

For each speaker, choose one of the thirty voices by what the model says of it, to fit their
age, weight, and manner, and write a `style` for how they talk ("a man in his fifties, low,
warm, unhurried, a little gravel"). No candidates are made and nothing is compared: the voice is
heard in the film's lines, which go out with the stills. Write the voice and its `style` into
the person's entry metadata (`library_upsert`, `"voice": "Charon"`). Two ages of one person keep
the same voice with a different `style` ("the same man at 75, slower, thinner, a little breath
between words"). Where the person asks for another voice after the film, make their lines again
in it and build again.

## The lines

One call a line, in the chosen voice, the exact words of the plan, saved under the line's shot:

```text
generate_audio(kind="speech", prompt="Kitchen made too much.",
  voice="Charon", style="a man in his fifties, low and offhand, as if it is nothing",
  save_to={"section": "Mini film", "name": "The Extra Slice, line s03", "tag": "@slice-s03-line"})
```

Every line goes out in the same message as the stills and the score, each its own call. Bring
each into the run folder as `vo/<shot id>.wav`, trimmed of silence at both ends (plan.md). A
line the person later says has the wrong stress is made again with the stress written into
`style` ("lean on too").
