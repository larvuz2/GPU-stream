<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# The reference sheet

Every still a piece's video is made from, checked before anything moves. The
hero keyframe sets the look; the rest keeps it: cutouts so a subject stays itself when it moves
across a background, turnarounds so it stays itself from another side, a clean plate so the
place stays itself with nobody in it.

## The hero keyframe

One picture in the piece's shape that the whole piece looks like. Its prompt, in this order:

1. **What it is**, in the family's words: "Vertical 3D educational cutaway render".
2. **The subject**: what it is, where it is in the frame, which way it faces, how much of the
   frame it fills, and the room left around it for what comes later (callouts, a title).
3. **The inside or the detail that matters**, each part with its color as a hex value.
4. **The place**: the backdrop, the ground or no ground, with hex values.
5. **The light**: where the key comes from, the rim, the fill, with hex values where they color
   the subject.
6. **The surface**: the paint, the shader, the grain, the paper.
7. **What must not be there**, last: "No text, no letters, no labels, no arrows, no logos, no
   watermark."

```text
generate_image(resolution="1K", prompt="<the hero prompt>", aspect_ratio="9:16",
  save_to={"section": "Look", "name": "Hero keyframe", "tag": "@hero"}, look=true)
```

One, on the person's image model (leave `model` out: Nano Banana 2 unless they chose another), at
`resolution="1K"`, shown as it lands and made again from the person's word. Where they ask to compare,
three directions go out in one message under tags of their own (`@hero-a`, `-b`, `-c`), and the one
picked is `@hero` (`library_upsert`'s `media_from`). A piece whose first frame is the keyframe has it
made once more at 2K (`resolution` left out), with `@hero` as its reference and the same prompt.
Where the person brought a picture of their own (a character, a
product, a drawing), it is the first reference and the prompt says what to keep of it.

Look at it closely before anything is made from it: which way the subject faces, whether it fits the
frame, whether the anatomy, the product, or the character is right, whether any letters crept
in. A fault the sheet or a take would inherit is made again with it named first ("head on the RIGHT
side of the frame"), said in a line.

## Cutouts

One subject a call, on a fully transparent background, made from the approved hero keyframe so
it is the same subject in the same light. A cutout is what a take made from references gets
for each recurring subject, so the subject never fuses with a wall or the water when it moves.

```text
generate_image(model="google/nano-banana-3/edit", references=["@hero"],
  prompt="Keep the shark in @hero exactly as it is: the same pose, size, position, glass skin, skeleton, organs, colors, and light. Remove everything else: the water, the gradient, and the specks. The shark alone on a fully transparent background, with clean edges and its translucent skin kept translucent. No text.",
  aspect_ratio="9:16", resolution="2K", input={"background": "transparent"},
  save_to={"section": "Look", "name": "Shark, cut out", "tag": "@shark-cut"}, look=true)
```

It comes back as a PNG with true transparency, and a see-through surface stays see-through
(measured: 91% of the picture fully transparent, 4% partly, the glass skin among it). It is
about 15 seconds.

## Turnarounds

For a character seen from more than one side: the same character from the front, the side,
and the back, on flat neutral gray, one picture.

```text
generate_image(references=["@hero"], aspect_ratio="16:9", resolution="2K",
  prompt="The character in @hero alone, shown three times side by side on a flat neutral gray background #808080: from the front, from the side facing right, and from the back. The same face, proportions, colors, clothes, and surface in all three, standing straight, arms relaxed, even soft studio light, no shadows on the background. No text, no labels.",
  save_to={"section": "Look", "name": "Pip, turnaround", "tag": "@pip-turn"}, look=true)
```

## A clean plate

The place with nobody in it, from the hero keyframe, for a take where the subject enters,
leaves, or moves across it:

```text
generate_image(references=["@hero"], aspect_ratio="9:16", resolution="2K",
  prompt="Keep the place in @hero exactly: the same framing, light, colors, and surfaces. Remove the lighthouse keeper and the cat completely, with nothing left where they were. No text.",
  save_to={"section": "Look", "name": "Lighthouse room, empty", "tag": "@room-plate"}, look=true)
```

## A color line

Write the piece's colors once as a line of hex values by role, and paste it into every prompt
after the hero, still or video, unchanged:

```text
Colors: backdrop #06283D to #020B14, skeleton #F4F8FF, liver #F2A541, heart #E0484F, rim light #7FE3FF.
```

## Showing the sheet

Show the hero, the cutouts, the turnarounds, and the plate together on one card with nothing
to choose (the `cards` skill's `gallery`), look at them yourself (`look: true`), and go on to the
draft: a short is made whole from the ask (the `studio` skill's `references/video.md`). Where the person
said they want to direct each step, ask once, with an `ask_user` card for a piece with a
recurring character, since every later take rests on it:

```text
ask_user(question="Make the video from this sheet?",
  options=["Yes, make the draft", "Change one thing"], recommended="Yes, make the draft")
```

For one shot made from its first frame, the sheet is the hero keyframe alone.

## What a sheet needs, by piece

| Piece | Hero | Cutouts | Turnaround | Clean plate |
|---|---|---|---|---|
| One shot from its first frame | Yes | No | No | No |
| A story with a recurring character | Yes | Each character and key prop | Each character | Each place |
| A one-take journey | One per place it passes through | The traveler | Where it turns | No |
| A cutaway explainer of several shots | Yes | The subject | Where it turns | No |
