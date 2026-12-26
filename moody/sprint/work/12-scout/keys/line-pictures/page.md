<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Every line has its picture

The commonest fault of a finished motion story is that the picture does not show what the words say: the
voice says he fell, and he stands a little lower; the voice says the sky turns red, and a label says "red". Write this
table before `scene.json`, in `motion/NAME/lines.md`, a row for every spoken line. It takes the place of the plan
in [the pipeline](pipeline.md).

| Line | What it says happens | Seen while it is spoken | Different when it ends |
| --- | --- | --- | --- |
| "He fell all the way to the bottom." | he goes from the top to the bottom | he tumbles down the whole slope, turning over | he lies at the foot; the top is empty |

## Filling it in

- **What it says happens**: who or what does which thing, in plain words. For a line about a size, a time, or a cause, the
  thing that is bigger, later, or first.
- **Seen while it is spoken**: a thing on the screen doing that. Words, a label, an icon that stands for it, or a camera move
  alone do not count. A mood ("tense clouds") does not count.
- **Different when it ends**: what a still from the end of the line has that a still from its start has not. If you cannot
  name anything, the line has no picture yet.

Then read down the columns, before you draw:

1. **Cover the first column.** Can the story be told from the third alone? Change the row that breaks it.
2. **One world.** The end of a row is the start of the next. Something the viewer saw is not gone, moved, or changed without
   being seen to go, and nothing is there that did not arrive.
3. **The turn gets the most.** Give the line the story depends on the largest and longest change, not the same size as the rest.
4. **Nothing early.** No row shows what a later line reveals.

A row that needs a thing the style cannot draw is a kind to write in the style's Python file ([styles.md](styles.md)), not
a reason to print the word.

## Checking it

Draw a still at the start and at the end of every line (`cutroom motion stills motion/NAME --at F,F,...`, the frames from
`timing.json`). Cover the captions, and write what each pair shows happening, from the picture alone. Compare that with the
second column, and repair the row that does not match, first in the table and then in the scene.
