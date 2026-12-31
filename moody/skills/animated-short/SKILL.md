---
name: animated-short
description: Make an animated short of 20 to 45 seconds for a feed, or one shot of it, from generated pictures and video - a painted 2D story, a 3D character short, a cutaway or x-ray explainer, a one-take motion piece, a physics or action moment, or an animated ad - by locking the look in stills (a hero keyframe with exact colors, subjects cut out from their backgrounds, turnarounds), drafting the motion at low resolution, then making the final. Its first three seconds pay off, and a story left to you takes its hook from what is trending now. Open it when the person asks for an animated short, a living x-ray or cutaway shot, a painted or 3D animated story, or one continuous animated take. Motion graphics drawn in code are the motion skill's, a photoreal short (a mini film or an acted drama) the cinematic skill's, and a film or series built shot by shot the movie skill's.
disciplines: media, animation
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Animated short

An animated short here is generated, not drawn in code: a look fixed in a few stills, then one
or a few takes of video made from them. The person likely knows what they like when they see
it and has no words for how it is made, so you make the pictures and they choose. The look is
settled in stills, where a change takes seconds, before any motion is made, where a change takes
minutes.

The detail a step needs is in a reference. Read it before that step:

| Reference | Read it before |
|---|---|
| [references/sheet.md](references/sheet.md) | the hero keyframe, cutouts, turnarounds, and the reference sheet the takes are made from |
| [references/prompts.md](references/prompts.md) | the first video call, a draft, a final, and fixing a take |
| [references/painted.md](references/painted.md) | a painted, inked, watercolor, or picture-book 2D story |
| [references/character.md](references/character.md) | a 3D character short: a creature, a toy, a small hero with a big feeling |
| [references/cutaway.md](references/cutaway.md) | a cutaway, x-ray, or exploded explainer, and callout lines drawn over it |
| [references/one-take.md](references/one-take.md) | one continuous take that travels through places or ideas |
| [references/action.md](references/action.md) | a physics, chase, or impact moment where weight and timing are the point |
| [references/ads.md](references/ads.md) | an animated ad: a product or a brand in one of the looks above |

## When this applies

A Media or Animation project where the person wants a short animated piece for a feed, 20 to 45
seconds, or one shot of one: "a living x-ray of a frog", "a painted story about a lighthouse
keeper's cat", "a 3D short of a cactus that wants a hug", "one take that flies through a
seed into a forest". In a Media project the `video` skill's opening comes first; go on from
what it settled and do not ask it again.

Not here: motion graphics drawn in code (maps, kinetic words, charts, paper theater) are the
`motion` skill's; a photoreal short, a mini film with a twist or an acted drama with dialogue,
the `cinematic` skill's; a film, an episode, or a series built shot by
shot with a shot list the `movie` skill's. The story's craft is the `storytelling` skill's,
the edit of several takes the `cutroom` skill's, and how any project runs the `studio` skill's.

## Made for a feed

A short is made to be posted unless the person says it plays somewhere else, so it gives before it
asks:

- **The first three seconds pay.** The take opens on an event and shows its result: the bubble the
  cactus hugs bursts in its arms, a fish slaps down by a sleeping cat's nose. No slow view of the
  place, no character standing ready, no title comes first. Then something small pays every five to
  eight seconds, and one large question stays open to the last shot (the `video` skill's
  [first-seconds.md](../video/references/first-seconds.md), "The payoff comes at once").
- **The hook comes from what people are watching now**, where what happens is yours to make up:
  before the look card, in the same message as `media_route` where you call it, make the two
  `treg_tools.call` reads written out in the `video` skill's [radar.md](../video/references/radar.md),
  "What is trending now, for a hook". Take the situation, the question, or the feeling, give it to
  your own character, and say in a line the hook and what you read. Where the `video` skill's
  opening made the reads, use them; do not make them again.
- **What is theirs stays theirs.** Their story opens where they said; offer a stronger first shot
  once, in a line. One explainer shot, or one moment they described, makes no reads and opens on
  its strongest instant.
- **Nothing is forced or invented.** Where no trend fits or a read fails, write the strongest hook
  of your own. Never use a trend's characters, songs, or real people, and never say something
  trends that you did not read.

## The collaboration loop

- **Decide and say it in plain words, with the reason** in the same sentence: "I made it 30
  seconds and vertical, since it is for a feed." Never talk in film words; decide the lens and
  the move, and say what the person will see.
- **Show what you make.** The hero keyframe, the sheet, and the draft are shown as
  they come, and the work goes on (the `studio` skill's "Keeping the project moving").
- **A card only where continuity rests on the answer**: a change to the reference sheet after
  takes exist goes to `ask_user` with your `recommended`; everything else is a sentence.
- **Never talk about spending or money**, and never ask about it: the person sees their own
  account.
- **Pictures and videos are shown without a caption** unless the person asks (a `preview`,
  which needs one, gets a few words naming what it is). Keep each one's recipe (prompt, model,
  the tags it was made from) on its library entry with `library_upsert` `metadata`, and answer
  from it when asked.
- **Their story is theirs** (the `storytelling` skill): what happens, and the ending, stay as
  they told it.

### What is asked

A short is made whole from the ask, as the `studio` skill's "A video" says: at most one question,
the look, and none when the turn's state names a video style or the person said to just go.
Show the story in a line and its beats with seconds in the message that starts the work, then
make it through to the final without waiting.

- **The look** is the one question, asked in the same message as a first picture of their strongest moment (in the
  card's first style, `resolution="1K"`) and before any sheet or take: the look card, a `look_picker`
  with art styles, 3D animated (`mf-3d`) first and then three to five of the animated, painted, and
  handmade ones that suit the story (the `video` skill's "Which looks the card offers"), and the
  lights and colors that suit it. Where another look is chosen, redraw that one hero keyframe in it, its look line word for word in the prompt, and go on.
- **The reference sheet and the draft** are your own checks: look at them (`look: true`), fix
  what is wrong, and go on to the final. Nothing moves before the sheet holds.
- **After delivery** the person asks for changes: a new look, one take again, another length.

Where the person says they want to direct each step, ask before each of these instead: the look,
the reference sheet before any video, and the final after they have seen the draft's motion.

## What is decided, and said

What the person did not already say is decided by you and stated in a line, never asked:

| What | You decide |
|---|---|
| What happens, in a line, and how it ends | Theirs written back sharper, or your own where they gave only a subject, its hook from what is trending |
| What the first three seconds pay | The event the take opens on, and its result, said first in the beats |
| How it looks | The one question, or the chosen style; the family references say which |
| The shape and the length | Vertical 9:16 for a feed; 20 to 30 seconds for a story, 6 to 15 for one explainer shot |
| Sound | The take's own ambience and effects. A piece of one take from references has its score written into the take, by seconds; a piece of several takes has no music in them and one score laid after. A voice where it has something to say (the `studio` skill's `references/sound.md`) |

Decide by yourself and say in a line: the family reference that fits, whether a shot is made
from its first frame or from references (below), how many takes the piece needs, and each one's
length.

## The order of work

| Step | You do | The person sees | Stored |
|---|---|---|---|
| 1. The idea | The hook, from what is trending where the story is yours; the story in a line and its beats with seconds, the first beat the event | The line and the beats, as the work starts | Plan items |
| 2. The look | A first keyframe beside the look card; redrawn where another look is picked | The card, the one question; the keyframe | `@hero` in Look |
| 3. The sheet | Cutouts, turnarounds, a clean plate, as the piece needs; you look at it | The sheet | Look entries |
| 4. The draft | Each take at 480p, from the approved stills; you look at the motion | The draft | Drafts |
| 5. The final | The drafts they like made in 1080p with `finish_draft`, as soon as they say so (another model: the same takes again) | The finished piece; changes after | Finals |
| 6. Finishing | Callouts, a voice, music, the cut of several takes | The delivery | The piece |

Keep `update_plan(items)` current with these steps, and mark `active` the one the person's
next decision belongs to.

## Step 2: the look

The hero keyframe is the one picture the whole piece looks like: the main subject, the place,
the light, and the colors named as hex values, in the piece's shape. Make one with `generate_image`
at `resolution="1K"`, in the look the person picked, and show it: it is `@hero`, and it is made again from their
word. Two or three directions side by side are made only when they ask to compare. A piece whose first
frame is the keyframe has it made once more at 2K (`resolution` left out), from `@hero`, before the take.
[references/sheet.md](references/sheet.md) has the prompt and the call, and the family
reference has the look in words.

## Step 3: the reference sheet

From the hero keyframe, as the piece needs them: each recurring subject cut out on a
transparent background, so it never melts into the scene when it moves; a turnaround on flat
neutral gray for a character seen from more than one side; the place again with nobody in it.
Show the sheet together, look at it, and make no video before it holds. A single shot made from
its first frame needs only the hero keyframe. [references/sheet.md](references/sheet.md) has
each recipe.

## Step 4: two ways to make motion

Every take is made one of two ways, never both in one call:

- **From its first frame**: the approved still is the take's first frame exactly, and the
  prompt says what moves. Best for one shot of up to 45 seconds whose opening picture must be
  the approved one: a cutaway, a product turn, a painted scene coming alive. An end frame can
  be given too.
- **From references**: the stills guide a take of up to 43 seconds that can cut, travel, and
  bring in several subjects (at most 9 pictures), each held to its cutout and turnaround. Best for a story with a
  recurring character or a one-take journey.

[references/prompts.md](references/prompts.md) has both calls, the prompt structure, and the
settings.

## Step 5: draft, then final

Every take is first a 480p draft, so the motion is seen in a few minutes rather than after the
full picture. Look at it (`look: true`), show it, and say in a line what it shows. Change one
thing a retake. Say once, in one plain line, that a draft they like can be made in full quality for
the next hour. As soon as they like it (running through without waiting: once the motion is right),
`finish_draft` makes that same video in 1080p, all such takes in one message, and none stays a draft
in a final render or an export: look at it before you show it. Where another video model made the take, the final is a new generation
from the same prompt and stills, so its motion can differ from the draft's.

## Step 6: finishing

- **Callouts, labels, titles**: drawn in code over the final, never by the video or image
  model, which garbles letters ([references/cutaway.md](references/cutaway.md), "Callouts").
- **The score, and a voice**: a score the take does not carry, and any voice, are made with `generate_audio` and laid
  in the Cut Room (the `cutroom` skill).
- **Several takes**: cut in the Cut Room in order, by the `cutroom` skill.
- **A single take is finished once its score is under it** and the file is measured: keep it and deliver it.

## Taste

- **Lock the look before the motion.** A model asked for a look and a motion at once gives
  neither; a still fixes the look, and the take only has to move it.
- **Name colors as hex values** in the hero prompt and in every prompt after it, the same
  values each time: words like "teal" drift from take to take; `#06283D` does not.
- **Say each shot's camera move exactly**: a push in, a track alongside, an orbit, a crane, or
  none, with its start, end, and speed; two phases are said in order. Two moves at once make the
  model choose, and it chooses badly.
- **Write every shot in full** (the `cinematic` skill's `references/shot-writing.md`): three
  planes, one or two large actions told fully with the reaction they cause, and two or three large things
  moving by themselves.
- **Say what is seen, in time order, with seconds.** "0-2 s: the tail sweeps left" is acted;
  "majestic and alive" is not.
- **Subjects stay where they are put.** Say where each one is in the frame and that it stays
  there, so callouts and cuts land.
- **The first frame is a real picture, already moving.** Every take opens on its subject, lit, as
  something happens to it, never on black or a fade: that frame is what people see before they
  press play.
- **Describe a look in plain words**: the medium, the paint or the surface, the light, the
  colors. Never name a real creator, channel, studio, film, game, or product as a style.
- **No real person's face or likeness**, and no one else's characters or artwork. A true story
  about a real person is told with figures that are not them.

## Time

Measured on the calls this skill makes:

| Call | Usual wait |
|---|---|
| A hero keyframe | about 10 seconds at 1K; under 20 at 2K |
| A cutout on a transparent background | about 15 seconds |
| A Kling 4.5 draft take | about 2 minutes and 12 seconds more for each second of video |
| Finishing a draft in 1080p | about half a minute and 11 seconds for each second of video |
| Finishing it after its hour (enlarged) | under a minute |

Before each take, post its beats as a timed list in plain words and the usual wait, then
generate; never wait in silence. Takes that do not depend on each other go to subagents in
one step, so they run together.

## What is not possible yet

- **One take from a first frame runs at most 45 seconds; one from references, 43.** A longer
  piece is several takes cut in the Cut Room.
- **Only a Kling 4.5 draft is finished as it is.** On any other model the final is a new
  generation from the same prompt and stills, and no seed carries the motion over: when
  the final loses what the draft had, offer another final or the draft as it is.
- **No file with layers.** Each cutout is its own picture, one subject a call; there is no
  layered file and no vector (SVG) export from the models. Vector artwork is VectorCraft's.
- **Text drawn by a model is unreliable.** Labels and titles are drawn in code afterwards.
- **You see frames, not motion, and hear nothing.** Say what to check by eye and by ear, and
  let the person judge a take.
- **Music generated inside a take is part of its sound**, so a piece of several takes says no music in each.
- **A take from its first frame comes back near, not exactly at, 720x1280** (716x1284 was
  measured); fit it in the edit or the callout step, which crops to the exact size.

## Hand-offs

- **To the Cut Room**: the final takes in order, with the delivery size, for the cut, a voice,
  and music (the `cutroom` skill).
- **From Blender**: a render or a short clip kept with `library_keep` is a reference like any
  still; a picture made from a render keeps its design (the `studio` skill's generation
  reference).
- **To a poster or a thumbnail**: the final's first frame, taken with
  `video_frame(tag, at="first", save_to=...)`, is a still PhotoCraft can finish.

## Show your work

- Generated pictures and video appear in the conversation by themselves; with `look: true` you
  see them too. Look at every still and every take before you show it, and redo what is wrong
  before the person has to say it.
- A file finished on your workspace (a final with callouts) is kept with `library_keep` and
  shown on a delivery card with nothing to choose, straight from the workspace; a `preview` reads
  as work in progress.
- A finished piece is a delivery (the `studio` skill's "A delivery ends the same way every
  time").
