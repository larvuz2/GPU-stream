<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# The storyboard grid

Every chunk of a movie is seen first as one picture: a storyboard sheet of nine panels, its
shots as real frames of the film in the film's look, with the locked cast in the real location.
It is quick to make, it shows in a glance what the take would get wrong, and once it holds it is
cut into its panels, which are both the plan of the take and the references the take follows.
Its first panel is the chunk's key frame (movie.md).

## Why a grid of the film's frames, not sketches

A sketch shows the order of shots and hides everything the take will get wrong: whether the two
faces sit in one room, whether the light agrees, whether the close-up reads, whether the style
holds. A grid made with the cast sheets, the plate, and `@style` attached, in the film's own
style, fails the way the take would fail, in one picture made in a minute. Fix it here, not in a
take.

## Layout

A grid of equal panels in the film's own aspect has the same aspect as each panel when it is
three by three or two by two, so the whole grid is generated in the film's aspect ratio and every
panel is a true frame of the film. A chunk's sheet is nine panels, three by three; four, two by
two, only for a chunk of up to four shots and under 15 seconds.

| The film | Shots in the chunk | Grid | `aspect_ratio` |
|---|---|---|---|
| Vertical, 9:16 | Any, up to 9 | 3 across, 3 down | `9:16` |
| Vertical, 9:16 | 1 to 4, under 15 seconds | 2 across, 2 down | `9:16` |
| Horizontal, 16:9 | Any, up to 9 | 3 across, 3 down | `16:9` |
| Horizontal, 16:9 | 1 to 4, under 15 seconds | 2 across, 2 down | `16:9` |
| Horizontal, 21:9 | Any, up to 9 | 3 across, 3 down | `21:9` |
| Horizontal, 21:9 | 1 to 4, under 15 seconds | 2 across, 2 down | `21:9` |

Panels read left to right, top to bottom. Where there are fewer shots than panels, give a shot
with a camera move two panels, its start and its end, and the last panel the chunk's final
image: the moment that pulls into the next chunk. More than nine shots in one chunk is too
many for its seconds (prompt.md, "Timing a chunk").

The preset makes 2K pictures unless `resolution` says otherwise. That is enough for four
panels. A nine-panel grid that will be cut into panels for the take is better at `"4K"`, since
nine frames share one picture. 8K is never needed here.

## The call

```text
generate_image(model="storyboard", prompt="<the grid prompt>",
  references=["@style", "@mara", "@mara-face", "@jonas", "@locket", "@kitchen-night"], aspect_ratio="9:16", resolution="4K",
  save_to={"section": "Storyboards", "name": "P1 C02 storyboard", "tag": "@p1-c02-board"}, look=true)
```

- References: the sheets of every character in the chunk in the costume they wear in it, a face
  entry for anyone in close-up, the props that matter, and the location plate. Where the chunk
  continues an action from the one before, or opens an episode after the one before, add that
  chunk's or episode's end frame (`@p1-c01-end`, taken with `video_frame` as movie.md shows) so
  the first panel picks up where it left off. `@style` is always one, first, for its style only
  (the skill's double reference).
- References are pictures only; the tool names each for the model, and you write tags.
- `look: true`: check the panel count, the order, the faces against the sheets, and that no
  text but the numbers appeared, before you show it. Compare each panel's shot size with the
  shot asked: a close-up can come back a medium shot. Where that matters to the scene, redo or
  re-ask that panel alone; where the panel differs only slightly, the take follows the prompt's
  words over the panel.

## The grid prompt

Fill every bracket. Every panel names its shot, framing, lens, who is where, and what they do
at that instant.

```text
A cinematic storyboard sheet: a grid of [3 across and 3 down | 2 across and 2 down] equal panels separated by thin
black lines, each panel a [9:16 vertical | 16:9 | 21:9] film frame. Every panel is a still from the finished film,
the same style and grade in every panel. Not a sketch, not a comic page.
Style from @style: its medium, palette, light, and texture only; ignore its subject, its people, and its framing.
[The look line from cast.md, word for word.]

The same people and place in every panel:
@mara is [her one-sentence description]: keep her face, hair, build, and costume exactly; ignore the reference's
background and pose.
@jonas is [his description]: [take this, ignore that, from cast.md].
@locket is [description]: shape and material only.
@kitchen-night is the location: keep its layout, materials, and light; never copy its framing.
[Mara] is always on the left of frame, [Jonas] always on the right; the camera never crosses the line between them.
Light: [the plate's light in words: one amber pendant above the counter, cold window light from the right].

Panel 1: [shot 1's size, angle, lens, and composition, as in SHOTS]. [Who is where, what their hands and eyes do].
Panel 2: [...]
...
Panel 9: [the last image of the chunk, the one that pulls into the next].

A small white number in the top left corner of each panel, 1 to [9]. No other text, captions, speech bubbles,
arrows, logos, or watermarks anywhere.
```

Draft the chunk's SHOTS first (prompt.md, in its film grammar), then write each panel from its
shot: the same size, angle, lens, and composition, word for word, as a still, the instant and
not the move. The grid and the prompt then agree, and a change to one is made to both. "Panel 3:
over-the-shoulder over Mara's right shoulder, soft in the frame-left foreground, on Jonas frame
right, medium close-up, 50mm, eye level. He wipes the rain from his face, eyes on her hand."

## Showing it

The grid is your check first: look at it and make again what fails. Then every chunk's grid is
shown in one message with a plain line inviting changes. On the development route the takes
start once the person says the boards are right (after a camera rehearsal only where they ask
for one, motion-guide.md); on the direct route they start at once. A grid is made again into the same
entry with the change written into the one panel or rule it touches; the newest grid is the one
used. A change to how a character looks is a change to their cast entry first (casting.md),
then the grid.

## The grid as a reference for the take

A grid that holds is always cut into its panels, one entry each: a panel per shot steers that
shot's timing and framing more closely than the whole grid does, and the take is made from the
panels, the cast pictures, and the voice clips. On your `workspace`:

```text
engine_import(engine_id="workspace", tags=["@p1-c02-board"])
workspace("cd library/p1-c02-board && f=$(ls | tail -1) && for r in 0 1 2; do for c in 0 1 2; do n=$((r*3+c+1)); ffmpeg -loglevel error -y -i \"$f\" -vf \"crop=iw/3*0.98:ih/3*0.98:iw/3*$c+iw/300:ih/3*$r+ih/300\" ../../boards/p1-c02-$n.png; done; done")
library_keep(engine_id="workspace", path="boards/p1-c02-1.png",
  save_to={"section": "Storyboards", "name": "P1 C02 panel 1", "tag": "@p1-c02-board-1"})
```

For a two-by-two grid, `r` and `c` run 0 and 1 and the crop is `iw/2` and `ih/2`. Keep the
panels the take will use: one per shot, the start panel of each move. Look at them with
`library_look` once to see that the cut missed the borders. Each panel keeps its corner number,
and the take ignores it: no number reaches the video.

In the take's prompt each panel is a reference that says what to take: "@p1-c02-board-3 -
Storyboard panel 3. The framing and staging of shot 3 only; ignore its number and edges."
prompt.md shows where they go.

## What a grid cannot promise

- **The numbers may come out wrong or not at all.** If they do, generate without them ("no text
  anywhere") and number the panels in your message instead.
- **Panel count and order may drift**: look before you show it, and regenerate a grid with a
  wrong count rather than explain it away.
- **A still shows no motion.** The camera move and the timing are the prompt's, and the person
  judges them in the take.
