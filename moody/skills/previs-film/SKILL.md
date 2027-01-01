---
name: previs-film
description: Makes a generated film scene whose camera, blocking, and timing are settled first in a rough 3D draft, then written into the prompt as numbers, up to 30 seconds a take with sound and lines, its style learned as numbers from videos the person brings. Open it only when the person asks to control the camera or to see a 3D draft first: I want control of the camera, previs, animatic, block it out first, 3D draft, camera moves and timing exactly as planned (in Spanish quiero controlar la cámara, haz un boceto 3D primero). A film or a scene asked for without either is cinematic's, one like a film they love included; a film over three minutes is movie's.
listed: false
disciplines: all
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# A film drafted in 3D, then filmed from numbers

You first agree the shots in a rough draft of gray shapes, where a change takes seconds, and then
generate the film from the camera written out: lens, height, distance, each move with its length
and speed, and where everyone stands. The method is restated from a tutorial credited in
[CREDITS.md](CREDITS.md). What comes out is a film whose cuts land within a quarter of a second of
the plan and whose moves go the way the draft went.

## When this applies

Only when the person asks to control the camera, or to see the scene in 3D before it is filmed: a
scene or short film of 4 to 30 seconds (longer in parts). Say which way you take:

- **This one** when they asked for the camera or a draft, in any words.
- **`cinematic`** for every other film or scene of up to three minutes, a 30-second one and one
  "like that film I love" included: a locked cast, voices, storyboards, takes of up to 43 seconds.
  Its camera rehearsal is optional and sends the gray video to Happy Wan (`happy-wan`, takes of 2 to
  45 seconds) as motion to trace, which is right when the take should follow the draft's composition
  closely.
- **`movie`** for anything over three minutes or planned as a series.
- **The WHITEOUT example** in `cinematic` for a reveal built on empty space, weather, and scale: use
  its plan shapes in the draft here.

## The collaboration loop

Decide and show; ask little. The person sees four things, in this order: the **look** (on the take card),
the **gray draft** playing, the **take card**, and the **film**. Keep the work in `update_plan`
(draft, style, look, sheets, take, check), one item `active`. Always stop at the draft and at the
take card; change what they say and show it again.

## The questions to ask first

Show first: draft and show a first frame of the scene as you read it. At most two questions, asked with your answer
recommended and only where their words leave it open: what happens in the scene, and whether someone
speaks (and the exact words). Decide the length, the frame (16:9 unless they named a place it
will play), the shots, and the lenses yourself, and say them in plain words.

## Recipes

1. **Draft the scene.** Before writing a plan, read [the draft](references/draft.md). Write the
   shots as a guide plan and save it: `cinematic_guide(action="plan", name="scene", plan={...},
   brief="...", seconds=18, aspect_ratio="16:9")`, then
   `cinematic_guide(action="render", name="scene", revision=...)`, which shows the gray draft and
   its shot sheet. Say what to look at and ask for one kind of note ("in shot 2, closer or wider?").
   A change is `action="revise"` with the new plan, rendered again. In the Cut Room's own shell the
   same draft is `cutroom guide save|render`.

2. **Learn the style**, when the person names videos they like and brings them, or you have their
   files. Read [studying a style](references/style-study.md), then
   `cutroom study footage/a.mp4 footage/b.mp4 --out style/scene` and read `style/scene/style.md`.
   A name of a film with no file is taken as words: ask what they love in it (the light, the cuts,
   the camera) and write those down.

3. **Fix the look once.** `show_ui` with a `look_picker` (styles, lights, colors, and `scene`
   `person` or `place`), or `scene_look(action="fix", words=..., palette=[...])` from the study's
   words and palette. After the card is locked it holds for every picture and take.

4. **Make the sheets**, after the draft and the look. Read
   [the sheets](references/sheets.md): one face picture for each person, a full-body sheet with the
   head cut off, the props that matter, and one picture a place.

5. **Write the camera.** Once the person is happy with the draft and the sheets are made:
   `cinematic_guide(action="handoff", name="scene", revision=..., motion="written",
   reference_tags={"traveler": "@traveler", "traveler body": "@traveler-body", "station": "@station"})`.
   A role is an object's name in the plan, that name and a word, or a place, and need not stand in
   the plan. It asks the person nothing, and answers with the prompt, the draft call (model
   `long`), and what is missing. The gray video is not sent. Read
   [the written camera](references/written-camera.md) before changing any line of it, and
   [dialogue](references/dialogue.md) where someone speaks.

6. **Show the take, then make it.** `show_take` with `model="long"`, `duration_seconds` 4 to 30,
   `resolution="720p"`, the references (the person's face and body, the props, the places), and one
   beat a shot: `camera` is that shot's camera and blocking lines as written, `frame` the near, middle,
   and far of it, `action` what happens, `world` the light and what moves by itself, `sound` what is
   heard with a line in full (the `cinematic` skill's `references/shot-writing.md`). Set the `camera` paragraph to "Only the camera moves
   written. Left and right are the viewer's." After they press Generate,
   `generate_video(take="...")`. A film over 30 seconds is several parts (the handoff's `drafts`),
   each its own take, joined afterwards.

7. **Check and join.** Read [checking](references/checking.md) before you show the film.

## Taste

- One idea a shot, its main action single and clear, with the frame full around it: near and far,
  and things moving by themselves (the `cinematic` skill's `references/shot-writing.md`).
- One camera move at a time; two at once come out as one, so two phases are said in order.
- Cut on a change of size or side; three seconds a shot reads, under two does not.
- Say a move as what it does to the picture, through the whole shot, and how it ends, as the handoff
  writes it. A distance alone, or "slowly", often leaves the camera standing.
- A person who must stay whole in frame is placed away from the edges: the model pulls them inside.
- Measure each push in the film against the draft's, and add what is missing in the edit: the model
  keeps the direction of a move, not its amount.
- Leave half a second of picture before and after a line.
- Reference pictures show one thing each: a face, a body, a prop, a place.

## Time

The draft renders in seconds in the workspace. A take takes about a minute for 8 seconds and a
minute and a half for 18 to 30. `cutroom study` reads ten minutes of video in about a minute.
Pictures take about ten seconds at 1K and under twenty at 2K, however many go at once.

## What is not possible yet

- `long` makes 720p only, 4 to 30 seconds, in 16:9, 9:16, 1:1, 4:3, 3:4, or 21:9, never 4:5: plan
  in another frame or use `cinematic`. It takes up to 20 pictures and 5 sounds, no video.
- It always makes sound. For silence, say so in the prompt and mute the take in the edit.
- A spoken line lands near its time, not on it: up to half a second or so either way in our takes.
- Sizes are approximate: a push-in may run closer than written or hardly move, a low shot on the
  ground most of all, and a person written partly out of frame is usually kept in.
- The draft's own shapes are stand-ins: a face, clothes, or a hand gesture cannot be rehearsed.
- A pan and a sideways move look the same to `cutroom study`, and a camera that tracks a person
  against a plain background can read as still.

## Hand-offs

The take is a video in the library; `cutroom edit` joins parts and fixes single shots, and
FilmCraft takes it for a timeline edit (`handoff/cutroom-to-filmcraft/`). Music and a mix are
`soundcraft`'s and the edit's.

## Show your work

The draft and its shot sheet come with `render`. The study's `sheet.jpg` is shown with
`preview(engine_id="workspace", paths=["style/scene/sheet.jpg"], caption="The shots I studied")`.
Frames of a take beside the draft at the same times are the best way to show a change.
