<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# One clip

A short video of a place, a moment, a person, a thing, or a mood, with no story told and no
lesson: "a short video of a lighthouse in a storm". This page is all there is to read for it.
A story, a film, an ad, several takes, or anything over 15 seconds goes on in the `video`
skill.

## The road

1. `media_route` with `intent="clip"`, its seconds, frame, and the tags of what they attached.
2. `show_take`: one take, its `style` the look you recommend. The card shows it chosen, with
   a Change control, so no look card comes first and no question is asked.
3. The person presses Generate. Then `generate_video` with the approved `take`, nothing beside it.
4. Say what you made and offer one change in a line. If they asked to change the look, write
   every shot again in it and show the take again.

## The look

Their words ("as an anime", "like real footage"), the project's video style, or a picture they
brought comes first. Else recommend what fits the request: hyper-realistic (`mf-hyperreal`)
when nothing suggests otherwise. "Just make it" or "surprise me" takes the look and still ends
on the card: nothing is generated without Generate. Where their words settled it, give
`show_take` those words as `look`. The look paragraph is the style's look line word for word,
and every shot is written in that style (a clay sea moves in steps, a watercolor edge bleeds).

## The take

Decide length (5 to 10 seconds), frame (vertical 9:16 unless the material is plainly wide),
and model (leave it out) from the ask, and say them. Write one or two beats covering 0 to the
length with no gap. Each beat has:

| Part | What it says |
|---|---|
| `camera` | Shot size, lens, angle, where it stands, and the move with its speed. It moves unless stillness is the point. |
| `frame` | The picture as a map: foreground, middle, background, and which side things are on. |
| `action` | The subject, one large action and what it causes, and the frame it ends on. |
| `world` | Two large things that move by themselves (water, cloth, smoke, traffic) and where the light comes from and falls. |
| `sound` | What is heard: the ambience, the effect of the action, a spoken line in full. |

Write about 24 words for each second over `camera`, `frame`, `action`, and `world`: about 120
for a 5 second hook, 240 for 10 seconds, never over 160 a shot. Name the subject by its tag
where the library has one. The first second shows the event, not the moment before it. No
praise words, no thing said twice, no text or logos in the picture unless they asked.

## The rules that always hold

- Sound: every video has it. Say what is heard in the beats.
- A character or product they gave is a reference with its role, never a description from memory.
- Check the result before you hand it over: subject, action, end frame, and sound.
