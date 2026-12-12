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
| From its first frame | `generate_video`, `model="bytedance/seedance-2.5/image-to-video"` | the approved still's tag, one | `duration_seconds` 4 to 30 | leave `aspect_ratio` out: the still sets it, and the endpoint refuses any other | `"480p"` to draft, `"720p"` final, `"1080p"` when asked | `audio: true` for ambience and effects |
| From its first and last frames | `fal_run`, `endpoint="bytedance/seedance-2.5/image-to-video"` | `references={"image_url": ["@a"], "end_image_url": ["@b"]}` | `input.duration` `"4"` to `"30"`, a string | the stills set it | `input.resolution` as above | `input.generate_audio` |
| From references | `generate_video`, `model="cinematic"` | up to 50 stills, 10 clips (2 to 45 seconds each, 45 in all), 10 sounds | `duration_seconds` 2 to 45; always give it, since left out it is 5 | `aspect_ratio="9:16"` | `"480p"` to draft; left out it is 720p | on unless `audio: false` |

Both makers write their own sound with the picture. A take of up to 14 seconds from references
can also be made on the `standard` preset (up to 30 references); `cinematic` is the one that
runs to 45 seconds and keeps a cast steady across cuts, so it is the default for this skill.

## The prompt, in order

Every take's prompt has the same parts, in the same order, so a retake changes one known thing:

1. **What each reference is for** (from references only): one line a tag, what to take from it
   and what to ignore. "@shark-cut - the shark: its shape, glass skin, skeleton, and organs.
   @hero - the look and the light only; never copy its framing."
2. **What happens, in time order, with seconds**: "0-2 s:", "2-4 s:", each a line of what is
   seen moving, in plain verbs. A take from its first frame opens with "The video opens exactly
   on the start picture and keeps its look throughout."
3. **Where things are**: each subject's place in the frame and that it stays there, which way
   it faces, what is in front and behind.
4. **The camera**: one move a shot, said exactly: "the camera travels alongside at its speed,
   so the shark holds its place in the frame. No zoom, no cut."
5. **The look**: the family's words and the color line, the same in every take.
6. **The sound**: what is heard, then "No music, no voice." (unless a voice is the point).
7. **Constraints, last**: one continuous shot or hard cuts only; shapes and colors kept; the
   family's lock ("keep the painted brushstrokes and paper texture; never turn into 3D or a
   photograph"); "No text, no labels, no lines, no subtitles, no logos, no watermark."

Write tags, never positions: the control plane writes each tag as the name the model reads. In
a take from its first frame, name no tag; say "the start picture". Write it in English: the
`cinematic` model takes prompts of up to 25,000 characters, so a dense 45 seconds fits as it is.

## A take from its first frame

```text
generate_video(model="bytedance/seedance-2.5/image-to-video", references=["@hero"],
  prompt="<the prompt>", duration_seconds=6, resolution="480p", audio=true,
  save_to={"section": "Drafts", "name": "Shark x-ray, draft", "tag": "@shark-draft"}, look=true)
```

The final is the same call with `resolution="720p"` and its own entry (`@shark-final`). With an
end frame, the same take through `fal_run`:

```text
fal_run(endpoint="bytedance/seedance-2.5/image-to-video",
  input={"prompt": "<the prompt>", "duration": "8", "resolution": "480p", "generate_audio": true},
  references={"image_url": ["@seed-closed"], "end_image_url": ["@seed-open"]},
  save_to={"section": "Drafts", "name": "Seed opens, draft", "tag": "@seed-draft"})
```

## A take from references

```text
generate_video(model="cinematic", references=["@pip-cut", "@pip-turn", "@room-plate", "@hero"],
  prompt="<the prompt>", duration_seconds=30, aspect_ratio="9:16", resolution="480p",
  save_to={"section": "Drafts", "name": "Pip and the hug, draft", "tag": "@pip-draft"}, look=true)
```

List `references` in the order the tags first appear in the prompt. The final is the same call
without `resolution` (720p), or `"1080p"` when the person asks.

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
| Too little moves | Bigger verbs in time order: what moves, how far, how often |
| Too much moves, or it cuts | "One continuous shot, no cuts"; one camera move, or none |
| Letters or a logo appeared | Make it again; then draw the words in code afterwards |
| Music came in | Make it again; music in a take cannot be removed |
