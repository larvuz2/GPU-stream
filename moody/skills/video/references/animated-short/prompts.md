<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# The video calls and their prompts

Two ways to make a take, each one call. Pick one per take and never mix them: a take made from
its first frame takes no other references, and a take made from references has no first frame.

## The settings

| Way | Tool and model | References | Length | Shape | Resolution | Sound |
|---|---|---|---|---|---|---|
| From its first frame | `generate_video`, `model="kling/v4.5-preview/image-to-video"` | the approved still's tag, one | `duration_seconds` 3 to 45 | leave `aspect_ratio` out: the still sets it | `"480p"` to draft (left out it may be 1080p); `finish_draft` for the final | always on |
| From its first and last frames | `fal.run`, `endpoint="kling/v4.5-preview/image-to-video"` | `references={"start_image_url": ["@a"], "end_image_url": ["@b"]}` | `input.duration` 3 to 45 | the stills set it | `input.resolution` as above | always on |
| From references | `generate_video`, `model="cinematic"` | up to 9 stills | `duration_seconds` 3 to 43; always give it | `aspect_ratio="9:16"` | leave `resolution` out: a 480p draft, then `finish_draft` | on: leave `audio` out |

Both makers write their own sound with the picture. `cinematic` is the film route: the person's
own video model makes the take, Kling 4.5 draft unless they chose another, and it keeps a cast
steady across cuts, so it is the default for this skill. A recorded voice, a reference clip, or
more than 9 pictures sends the take to Happy Wan by itself (2 to 45 seconds). Where the person
chose another video model, take a first frame on its image-to-video endpoint (`fal.search`).

## The prompt, in order

Every shot of a take is written to the standard of the `cinematic` skill's
`references/shot-writing.md`: nothing left for the model to invent, three planes, one or two large
actions told fully, and two or three large things moving by themselves. Every take's prompt has the same parts, in the same order, so a
retake changes one known thing:

1. **What each reference is for** (from references only): one line a tag, what to take from it
   and what to ignore. "@shark-cut - the shark: its shape, glass skin, skeleton, and organs.
   @hero - the look and the light only; never copy its framing."
2. **What happens, in time order, with seconds**: "0-2 s:", "2-4 s:", each a full description of
   what is seen moving: the main action, a second one in another plane, and the living world around
   them (dust, steam, water, a passer-by), each with its direction and pace. A take from its first
   frame opens with "The video opens exactly on the start picture and keeps its look throughout",
   and does not describe the still again.
3. **Where things are**: foreground, middle, background; each subject's place in the frame and that
   it stays there, which way it faces, what is in front and behind.
4. **The camera**: each shot's move said exactly, with its start, end, and speed, or two phases in
   order: "the camera travels alongside at its speed, so the shark holds its place in the frame.
   No zoom, no cut."
5. **The look**: the family's words and the color line, the same in every take.
6. **The sound**: each effect tied to what is seen. A piece that is one take from references is
   scored inside it, "Music:" by seconds (what plays, where it builds, where it stops); a piece of
   several takes says "No music" and is scored after. "No voice" unless a voice is the point.
7. **Constraints, last**: one continuous shot or hard cuts only; shapes and colors kept; the
   family's lock ("keep the painted brushstrokes and paper texture; never turn into 3D or a
   photograph"); "No text, no labels, no lines, no subtitles, no logos, no watermark."

Write tags, never positions: the control plane writes each tag as the name the model reads. In
a take from its first frame, name no tag; say "the start picture". Write it in English: a
prompt holds up to 25,000 characters, so a dense 43 seconds fits as it is.

## A take from its first frame

```text
generate_video(model="kling/v4.5-preview/image-to-video", references=["@hero"],
  prompt="<the prompt>", duration_seconds=6, resolution="480p",
  save_to={"section": "Drafts", "name": "Shark x-ray, draft", "tag": "@shark-draft"}, look=true)
```

As soon as they like it, the final is `finish_draft(draft="@shark-draft")`: the same video in 1080p, kept on the same
entry. With an end frame, the same take through `fal.run`:

```text
fal(action="run", endpoint="kling/v4.5-preview/image-to-video",
  input={"prompt": "<the prompt>", "duration": 8, "resolution": "480p"},
  references={"start_image_url": ["@seed-closed"], "end_image_url": ["@seed-open"]},
  save_to={"section": "Drafts", "name": "Seed opens, draft", "tag": "@seed-draft"})
```

## A take from references

```text
generate_video(model="cinematic", references=["@pip-cut", "@pip-turn", "@room-plate", "@hero"],
  prompt="<the prompt>", duration_seconds=30, aspect_ratio="9:16",
  save_to={"section": "Drafts", "name": "Pip and the hug, draft", "tag": "@pip-draft"}, look=true)
```

List `references` in the order the tags first appear in the prompt. The final, as soon as they like it, is
`finish_draft(draft="@pip-draft")`.

## Looking at a take

`look: true` hands you four frames of it. Check:

- **The first frame** is the subject, lit; in a take from its first frame, the approved still.
  `video_frame(tag="@shark-draft", at=0, save_to=...)` shows it at full size when four frames
  do not.
- **The look held**: colors, surface, the family's lock, nothing turned photographic or 3D
  that should not.
- **Things stayed where they were put**, faced the same way, kept their shapes.
- **No letters, logos, or bands** crept in.

Say what you saw in a line, and what the person should check in motion and by ear.

## Fixing a take

Change one thing a retake, and say which:

| What went wrong | Change |
|---|---|
| The subject drifted, grew, or turned | Say its place and size again in "Where things are", and "does not turn" in the constraints |
| The look slid (2D went 3D, colors shifted) | The family's lock and the color line again, in the constraints; from references, the cutout first |
| Too little moves | Bigger verbs in time order: what moves, how far, how often; something moving in front of the subject and behind it |
| Too much moves, or it cuts | "One continuous shot, no cuts"; the main action single and clear, the rest smaller and slower; the camera's move said once |
| Letters or a logo appeared | Make it again; then draw the words in code afterwards |
| Music came in where the piece is scored after | Make it again; music in a take is part of its sound |
