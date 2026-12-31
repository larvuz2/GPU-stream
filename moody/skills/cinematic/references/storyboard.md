<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# The storyboard grid

Every take of a movie of several takes (and of one, where the person asks) is seen first as one picture: a storyboard sheet of nine panels, its
shots as real frames of the film in the film's look, with the locked cast in the real location.
It is quick to make, it shows in a glance what the take would get wrong, and once it holds it is
the plan of the take: each panel is written into its shot's beat, which then adds what a still
cannot show ([shot writing](shot-writing.md)). **A panel is never sent to
the video model**: a take is sent its characters' sheets and its places, and the beats say what
the panels show (who enters from where, the composition, the shot size and lens, the camera
move), so the model stages the shot from words and references it can follow, never from a
still it would copy.

## Why a grid of the film's frames, not sketches

A sketch shows the order of shots and hides everything the take will get wrong: whether the two
faces sit in one room, whether the light agrees, whether the close-up reads, whether the style
holds. A grid made with the character sheets, the plate, and `@style` attached, in the film's own
style, fails the way the take would fail, in one picture made in a minute. Fix it here, not in a
take.

## Layout

A grid of equal panels in the film's own aspect has the same aspect as each panel when it is
three by three or two by two, so the whole grid is generated in the film's aspect ratio and every
panel is a true frame of the film. A take's sheet is nine panels, three by three; four, two by
two, only for a take of up to four shots and under 15 seconds.

| The film | Shots in the take | Grid | `aspect_ratio` |
|---|---|---|---|
| Vertical, 9:16 | 5 or more | 3 across, 3 down | `9:16` |
| Vertical, 9:16 | 1 to 4, under 15 seconds | 2 across, 2 down | `9:16` |
| Horizontal, 16:9 | 5 or more | 3 across, 3 down | `16:9` |
| Horizontal, 16:9 | 1 to 4, under 15 seconds | 2 across, 2 down | `16:9` |
| Horizontal, 21:9 | 5 or more | 3 across, 3 down | `21:9` |
| Horizontal, 21:9 | 1 to 4, under 15 seconds | 2 across, 2 down | `21:9` |

Panels read left to right, top to bottom. Where there are fewer shots than panels, give a shot
with a camera move two panels, its start and its end, and the last panel the take's final
image: the moment that pulls into the next take. A take of more than nine shots gives the nine
panels to the shots that set the staging and the turn, and the rest are written from the story.

The preset makes 2K pictures unless `resolution` says otherwise. That is enough for four
panels. A nine-panel grid you will read panel by panel is better at `"4K"`, since nine frames
share one picture. 8K is never needed here.

## The call

```text
generate_image(model="storyboard", prompt="<the grid prompt>",
  references=["@style", "@mara-sheet", "@jonas-sheet", "@locket", "@kitchen-night"], aspect_ratio="9:16", resolution="4K",
  save_to={"section": "Storyboards", "name": "P1 C02 storyboard", "tag": "@p1-c02-board"}, look=true)
```

- References: the character sheet of every character in the take in the costume they wear in
  it, the props that matter, and the location plate. Where the take continues an action from the
  one before, or opens an episode after the one before, add that take's or episode's end frame
  (`@p1-c01-end`, taken with `video_frame` as movie.md shows) so the first panel picks up where
  it left off. `@style` is always one, first, for its style only
  (the skill's double reference).
- References are pictures only; the tool names each for the model, and you write tags.
- `look: true`: check the panel count, the order, the faces against the sheets, and that no
  text but the numbers appeared. Compare each panel's shot size with the
  shot asked: a close-up can come back a medium shot. The beat keeps the size asked, since the take
  follows the prompt's words over the panel.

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
@mara-sheet is [her one-sentence description]: keep her face, hair, build, and costume exactly; ignore the reference's
background and pose.
@jonas-sheet is [his description]: [take this, ignore that, from cast.md].
@locket is [description]: shape and material only.
@kitchen-night is the location: keep its layout, materials, and light; never copy its framing.
[Mara] is always on the left of frame, [Jonas] always on the right; the camera never crosses the line between them.
Light: [the plate's light in words: one amber pendant above the counter, cold window light from the right].

Panel 1: [shot 1's size, angle, lens, and composition, as in SHOTS]. [Who is where, what their hands and eyes do].
Panel 2: [...]
...
Panel 9: [the last image of the take, the one that pulls into the next].

A small white number in the top left corner of each panel, 1 to [9]. No other text, captions, speech bubbles,
arrows, logos, or watermarks anywhere.
```

Draft the take's SHOTS first (prompt.md, in its film grammar), then write each panel from its
shot: the same size, angle, lens, and composition, word for word, as a still, the instant and
not the move. The grid and the prompt then agree, and a change to one is made to both. "Panel 3:
over-the-shoulder over Mara's right shoulder, soft in the frame-left foreground, on Jonas frame
right, medium close-up, 50mm, eye level. He wipes the rain from his face, eyes on her hand."

## Showing it

Every take's grid is made in one message and shown as it lands, with a plain line inviting changes,
and the take card follows it in the same reply: no approval waits between them (a camera rehearsal
comes first only where the person asks for one, motion-guide.md). A small slip is met in the
beats, which the take follows over the panel, and said in a line. Only a grid that cannot be read as
the take, with a wrong count or the wrong people, is made again unasked. A grid is made again into the same
entry with the change written into the one panel or rule it touches; the newest grid is the one
used. A change to how a character looks is a change to their cast entry first (casting.md),
then the grid.

## From the grid to the take's beats

The take is written from the grid, not sent it. Look at each panel closely
(`library_look(tags=["@p1-c02-board"])`; where nine panels are too small to read, cut the grid
into panels on your `workspace` and look at those), then write into its shot's beat what the
panel shows that the words did not yet say:

- **Who is where and enters from where**: "@jonas steps in from frame right and stops in the
  doorway, his back to the stairwell."
- **The composition**: the sides of frame, who is near and who far, what is soft in the
  foreground, where the eyes lead.
- **The shot**: its size, angle, and lens, and the camera move with its speed, from the panel and
  the one after it where a move spans two.
- **The light** where the panel shows it: "the pendant lamp behind her, her face in its edge."

A small panel shows one instant, flat. The beat is written from it and past it, in its five
parts ([shot writing](shot-writing.md)):

- **Depth** the panel only hints at: something near and soft in the foreground, something small and
  far, and where in the frame each is.
- **The world**: where the light comes from and how it changes, and two or three large things that move
  by themselves (rain on the pane, the lamp's sway, steam), each with its direction and pace.
- **The movement**: the action in order with its times, eyes first, the reaction of the one not
  speaking, and the camera's move from start to end.

The panel itself stays in the library as the plan the take was written from. `show_take` refuses a panel named as a reference and says to write
it into the beats.

## What a grid cannot promise

- **The numbers may come out wrong or not at all.** If they do, generate without them ("no text
  anywhere") and number the panels in your message instead.
- **Panel count and order may drift**: look before you show it, and regenerate a grid with a
  wrong count rather than explain it away.
- **A still shows no motion.** The camera move and the timing are the prompt's, and the person
  judges them in the take.
