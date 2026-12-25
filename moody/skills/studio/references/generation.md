<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Generating on fal

How a model is chosen for a picture, a clip, a sound, or a 3D model; how a model the person names
is found and run; how a picture made from a render, a drawing, or a photo keeps
the design it was made from; and how every such picture says how it was made. It serves every
`generate_image`, `generate_video`, `generate_audio`, and `fal_run` call, whoever makes it.

## Route by the requested change

Use `media_route(intent="catalog")` for the workflow list when unsure. Otherwise give the specific
intent, tags and delivery constraints. List protected elements in `preserve`, include the mask
for a restricted edit region and specify the requested language and output format. Keep a regional
language choice intact through preflight. Use the selected recipe and model for unpinned requests.
Project evidence can inform choices among compatible candidates with the same reference types.
Use the speed or price preference only when requested. A choice from a prior turn on this work
remains pinned. Inspect the live schema before using a new model. A route reserves nothing.

- A question, prompt or critique ends with the requested text. A local crop, trim, title or
  sound adjustment uses the edit. Preserve the exact logo and legal copy in local layers.
- For a single image, clip or sound with no special operation use the matching generation tool.
  When using cast, wardrobe or location references, name every tag and what it controls in
  the prompt. Keep role-specific media on distinct tags when an entry holds several types.
- A fresh cinematic production runs preproduction first
  ([preproduction](../../cinematic/references/development.md)): the look picked on
  the look card, its style kept as `@style`, then the cast and the places made in it and locked, then the
  structure and the storyboard, before any take. Every picture of it attaches `@style` and says
  the look line. A camera rehearsal in gray shapes
  ([motion guide](../../cinematic/references/motion-guide.md)) is a production step, made only
  when the person asks for one after the storyboard is approved; it sets the staging and timing
  of the takes.
- For two anchors, use an explicit transition. For one opening, use `animate`. A character
  portrait can guide identity without dictating the first frame. For an ordered mix of
  reference pictures, clips and audio, use `multimodal_reference`. Retain the order of each
  list. For motion transfer give a `subject_image` and a separate `motion_video`.
- Where the planner ranks several specialist endpoints, preflight the first one with the
  complete settings. For an unpinned choice, try the next eligible candidate only when the
  first is unavailable or incompatible before submission. For `extend`, probe the source and
  pass the additional seconds required. The route's `seconds` is the finished runtime.
  Use the validated endpoint for execution. Keep every
  supplied role. When a provider lacks a field, look for a compatible mode or use explicit
  `fal_run` fields inspected with `fal_model`. Never discard an anchor or turn a mask into
  appearance guidance. A timestamped sketch requires an edit mode that actually accepts the
  requested timing, or a local isolated edit of that region. Verify the result.
- Other `media_edit` operations include upscale, outpaint, reframe, remove_background,
  voice_change, dubbing, lip_sync, extend and instruction_edit. Check rights before using
  real identities. Give `confirmed=true` only following actual permission for that use.
  For dialogue in a Cut Room timeline follow the cinematic skill's one-line repair recipe.

```text
media_route(intent="clip", media={"start_frame":"@closed","end_frame":"@open"}, seconds=5, audio=true)
media_edit(operation="transition", media={"start_frame":"@closed","end_frame":"@open"},
  prompt="The lid lifts in one continuous motion, its hinge creaking softly in a quiet room.", input={"duration_seconds":5,"generate_audio":true},
  preflight=true)
```

Use the same validated settings for the paid call, removing `preflight` and adding the selected
endpoint and a stable `save_to` tag. Inspect both boundaries afterward. Where the pixels must
match exactly, place the originals at the boundaries in the edit and inspect the join.

### Recovery

Follow the returned recovery action. Preserve the original tags, settings, save target and order
on a resume. Reuse every finished output. For an acknowledged request that can be rejoined,
repeat the same tool with the same settings so the service can find the outstanding work. For
uncertain submission, held ownership or an unavailable record, stop and reconcile first. Never
make a changed call to get around that state. A refusal for access, policy, balance or consent
requires resolving that condition. For invalid fields fix the indicated parameter before trying
again. Reserve creative retakes for an observed defect within the brief.

## Choosing the model

| The situation | The model |
|---|---|
| The person named nothing | Their own video or image model: leave `model` out |
| The person named a model | That model, found with `fal_models` |
| A supported transformation of existing media | `media_edit` with the source and references by role |
| Other jobs, including a 3D model | Find the endpoint by job with `fal_models` |
| A picture drifted from the render or the drawing it was made from | An edit endpoint that changes less of its input ([below](#a-picture-of-something-being-designed)) |

- **The person's own model is the default.** Leave `model` and `resolution` out: a picture is made
  with their image model, Nano Banana 2 unless they chose another, and a clip with their video
  model, Kling 4.5 draft unless they chose another. Your state names both with their limits. Where
  the call needs what the video model lacks (a reference clip, a recorded voice, silence, more
  pictures than it takes), another model makes it and the result says so.
- **A preset is named only where a step needs that one** or the person asks for it:
  `generate_image`'s `best`, `quick`, and `storyboard`; `generate_video`'s `kling` (Kling 4.5
  straight in 1080p), `happy-wan` (reference clips and recorded sounds), `standard`, `fast`, and
  `draft` (Seedance 2.5), and `long`. `generate_audio`'s kinds are its presets.
- **A Kling 4.5 draft is finished as soon as the person likes it.** It is 480p, always with sound,
  and takes pictures only, at most 9, for 3 to 43 seconds. `finish_draft(draft)` makes that same
  video in 1080p at the draft's length, with no card (`draft="last"`: the project's newest draft).
  For one hour after the draft it is full quality; later the draft is enlarged instead, a little
  softer, and the result says so. Full quality after the hour means making the video again on
  `kling`: a new performance, with its own card.
- **A model the person names is the model.** People name one loosely ("GPT-2.5", "nano banana",
  "Kling 4", "the Topaz one"): search its words and take the endpoint whose name matches and whose
  category fits the job. With a picture to work from, that is an edit endpoint ("GPT-2.5" with a
  render to keep is `openai/gpt-image-2.5/flare/edit`); with none, a text-to-image one. Where a
  family has variants (Flare and Sunburst, Pro and Standard, Fast), take the one fal's
  description calls its default, say in a line which you took, and run it. Do not ask which, and never offer
  the presets in its place: the person chose.
- **A model you cannot find** after a second search with other words (the maker, the version
  alone), check the allowed outside catalog when available. If the exact choice remains
  unavailable, name the nearest compatible option and wait for a choice unless the person
  already authorized a substitute.

## Finding and reading an endpoint

- **`fal_models(query, category)`** searches fal's catalog: each endpoint that matches, with its
  id, name, category, description, and price. `query` is a few words of the name or of the job
  ("gpt image 2.5", "upscale", "background", "lipsync", "sound effects"); `category` is one of
  fal's: `text-to-image`, `image-to-image`, `text-to-video`, `image-to-video`, `video-to-video`,
  `text-to-audio`, `text-to-speech`, `audio-to-audio`, `video-to-audio`, `text-to-3d`,
  `image-to-3d`, `speech-to-text`. The catalog is large and gains endpoints every week, so search
  it by the job; never pick from memory.
- **`fal_model(endpoint)`** reads one endpoint: its inputs, with their limits (how many reference
  images, which sizes, how long), and its status. Read it before the endpoint's first run, and
  before you tell the person what it can or cannot do.
- **Run it.** A picture, a clip, or a sound made from words and references: `generate_image`,
  `generate_video`, or `generate_audio` with the endpoint id as `model`, so references,
  `save_to`, and `look` work as they do with a preset. Anything else (an upscale, a cutout, a 3D
  model, lip sync, a clip changed): `fal_run(endpoint, input)`, with the input as `fal_model`
  lists it; its definition says how library entries go in and where the result is kept.

## Good current choices

Checked on 2026-11-29 with fal's public listing, which needs no key:

```bash
curl -s "https://api.fal.ai/v1/models?q=<q>&category=<c>&limit=20"
```

Each row was picked from what fal lists first for the job, by fal's own description; none was
compared here, but for "A clip changed", which the note under the table measures.
Endpoints are added every week and retired with notice (`retires_at` in the listing): search
again with `fal_models` before you trust a row.

| Job | Search | Endpoints |
|---|---|---|
| An image from words | `text-to-image` | `fal-ai/nano-banana-2` (Nano Banana 2, the default), `fal-ai/nano-banana-pro` (the `best` preset), `bytedance/seedream/v5.5/text-to-image` (`quick`), `openai/gpt-image-2.6/flare/text-to-image`, `google/nano-banana-2.1` |
| An image changed, or guided by references | `image-to-image` | `fal-ai/nano-banana-2/edit` (the default with references), `fal-ai/nano-banana-pro/edit` (`best` with references), `bytedance/seedream/v5.5/edit` (`quick`), `openai/gpt-image-2.6/flare/edit` and `openai/gpt-image-2.5/flare/edit` (fal: "changes only what's asked"), `blackforestlabs/flux-3/edit-image`, `google/nano-banana-2.1/edit` |
| Upscale | `upscale` in `image-to-image`, `video-to-video` | a picture: `topaz/upscale/image/precision`, `fal-ai/seedvr/upscale/image`; a clip: `topaz/upscale/video/precision`, `fal-ai/seedvr/upscale/video` |
| Background removal | `background` in `image-to-image` | `fal-ai/bria/background/remove`, `fal-ai/birefnet/v2`, `pixelcut/background-removal` |
| A clip from words | `text-to-video` | `kling/v4.5-preview/text-to-video` (`kling-draft`, the default, and `kling`), `bytedance/seedance-2.5/us/text-to-video` (`standard` and `draft` from words alone), `bytedance/seedance-2.5/flash/text-to-video` (`fast`), `kling/v4/text-to-video`, `minimax/h3-max/text-to-video`, `fal-ai/veo3.1` |
| A clip from a picture or references | `image-to-video` | `kling/v4.5-preview/reference-to-video` (`kling-draft` and `kling` with pictures), `kling/v4.5-preview/image-to-video` (from a first frame, with or without a last), `bytedance/seedance-2.5/reference-to-video` (`standard` and `draft` with references), `kling/v4/image-to-video`, `minimax/h3-max/image-to-video`, `fal-ai/veo3.1/fast/image-to-video` |
| A clip changed | `video-to-video` | `fal-ai/kling-video/o3/pro/video-to-video/edit` and `kling/v4/video-to-video/edit` (by instruction, with references), `minimax/h3-max/recast` (the people replaced, the motion and the camera kept) |
| A 3D model from words | `text-to-3d` | `meshy/v7.1/text-to-3d`, `tripo3d/h3.1/text-to-3d`, `hunyuan-3d/v3.6/text-to-3d` |
| A 3D model from pictures | `image-to-3d` | one picture: `meshy/v7.1/image-to-3d`, `tripo3d/h3.1/image-to-3d`, `hunyuan-3d/v3.6/image-to-3d`; several views of one object: `meshy/v7.1/multi-image-to-3d`, `tripo3d/h3.1/multiview-to-3d` |
| Speech | `text-to-speech` | `google/gemini-3.8-flash-tts` (the `speech` kind), `elevenlabs/tts/eleven-v4`, `fal-ai/minimax/speech-2.8-hd` |
| Music | `music` in `text-to-audio` | `minimax/music-3` (the `music` kind), `elevenlabs/music/v2.5`, `google/lyria-3.5` |
| Sound effects | `sound effects` | `elevenlabs/sound-effects/v3` (the `sound` kind), `mirelo-ai/sfx2.0/text-to-audio`; for a clip, from its picture: `mirelo-ai/sfx2.0/video-to-audio` |
| Lip sync | `lipsync` | a clip and a voice: `fal-ai/sync-lipsync/v3`, `fal-ai/heygen/v3/lipsync/precision`; a still and a voice: `minimax/h3-max/lip-sync/image-to-video` |

One row has a measurement behind it. On one job, the same eight-second clip of three shots went
through five video models with one prompt that changed a garment and asked for everything else
to stay, and each result was measured against the clip, shot by shot:
`fal-ai/kling-video/o3/pro/video-to-video/edit` (listed as active on 2026-12-16) returned every
cut on its original frame, `kling/v4/video-to-video/edit` returned the two shots after the first
cut one frame late, and the other three, `fal-ai/wan/v2.7/edit-video` among them, drifted by up
to eight frames and changed the faces several times as much. That is one clip, and a model's
name predicted none of it: where a job needs a model to keep time, measure its first run against
the source before you build on it ([footage.md](footage.md)). When it drifts, change the call
before you run it again (the prompt, a shorter input, fewer shots), and after about three runs
take another model or another approach. Several models run side by side to choose between them
is a comparison the person is offered first, as "Running" says.

`media_edit` with `instruction_edit` runs the first of these on a clip of 3 to 15 seconds, and
`fal-ai/wan/v2.7/edit-video` on a clip of 2 to 3 seconds or with a setting only that one takes
(`aspect_ratio`, `resolution`, `seed`, a duration). Its answer names the endpoint that ran, and
`keep_audio: true` in `input` keeps the source's sound on either. The first one's schema asks
for at least 720 pixels on each side and 23 frames a second: for a smaller or slower clip, give
`endpoint` the second.

## Running

- **What the person asked for runs at once**: a picture, a clip, a sound, or a `fal_run` asks
  nothing of them, and the result comes in when it is made.
- **A call that takes minutes is announced first**, never run in silence: what it will make (a
  video's timed, labeled beats), what it references, and the usual wait. A picture takes seconds;
  a video from about two minutes up: a Kling 4.5 draft about two minutes and seven seconds more
  for each second of video, finishing it about half a minute and eleven seconds a second, and a
  Happy Wan take up to a quarter of an hour for 45 seconds at 720p. The call's line shows the wait
  as it runs. Several such calls,
  or one beside other work, go to subagents in one step so they run together.
- **Nothing runs that the person did not ask for**: a second model "to compare", a render to feed
  a model, an upscale nobody wanted. Propose it in a line, and go on with what they asked.

## Continuing a clip

A clip that continues another starts from the frame the other ended on, given as an image
reference. Take that frame with `video_frame`, never with ffmpeg on the workspace or an engine:
one call, free, at the clip's full size, kept in the library under the tag `save_to` gives.
Its `at` is `"last"` unless said: the last frame fully lit, walked back past a fade to black,
since a clip that fades out ends on black and the next would start from the dark. `"first"` is
the mirror, past a fade in, for a clip made to lead into another; a time in seconds takes that
frame as it is. The answer says which second it took and why, and hands you the frame small:
check it before it goes into a prompt.

## A picture of something being designed

A render, a drawing, or a photo of what the person is designing (a building, a room, a product, a
mark) is the design, and a picture made from it has to keep it. Given a render and a loose prompt,
a model may draw its own version: another camera, another door, other proportions. So:

1. **The render is the first reference, on an edit endpoint.** Keep the render in the library
   (`library_keep` from the engine that made it; a drawing or a photo the person brought is an
   entry already) and pass its tag first in `references`, with any material or mood entries after
   it. Use an `image-to-image` endpoint: the model the person named, else leave `model` out, since
   their image model takes references too.
2. **The prompt names what must not change, first, as the render shows it**: the camera (its
   position, height, lens, framing, and perspective), every opening (each door and window, where
   it is, its kind and size), the proportions (floors, the roof, the length of a wall to its
   height), and the materials. Read each from the render and from the model or the drawing, never
   from memory. Then what the person asked to change, and only that: the light, the sky and the
   weather, the season, planting, people, furniture.

   ```text
   library_keep(engine_id, path="previews/courtyard-final.png",
     save_to={"section": "Renders", "name": "Courtyard, with materials", "tag": "@render-courtyard"})
   generate_image(prompt="Keep @render-courtyard exactly: the same camera position, height, lens, framing, and perspective; the same walls and flat roof, one story; every door and window where it is, the same kind and size, with the single full-height oak pivot door on the left and the three tall windows on the right; the same materials, white lime render, oak, and dark bronze frames. Change only the light and the life in it: late-afternoon sun from the left with long soft shadows, an olive tree and low grasses in the courtyard, two people at the table. Architectural photograph.",
     references=["@render-courtyard"], model="openai/gpt-image-2.5/flare/edit", aspect_ratio="16:9",
     save_to={"section": "Views", "name": "Courtyard, late afternoon", "tag": "@courtyard-mood"}, look=true)
   ```

3. **Look before you call it done.** `library_look(tags=["@render-courtyard", "@courtyard-mood"])`
   and compare them yourself: the horizon and the lines of the camera, what the frame cuts at its
   edges, each opening counted in both, the proportions, each material.
4. **Show the render and the picture side by side**, with the line that says how it was made
   ([below](#saying-how-a-picture-was-made)). A card that only shows needs no engine:

   ```text
   show_ui(title="Courtyard: render and picture",
     components={"type": "compare", "before": "render", "after": "picture"},
     media=[{"name": "render", "tag": "@render-courtyard"}, {"name": "picture", "tag": "@courtyard-mood"}])
   ```

   For several views, a `gallery` with `columns: 2`, each render beside its picture, captioned.
   While the engine that rendered still runs, `engine_import` the picture into its folder and
   `preview` the two files with `compare: true`. Never start an engine to show this.
5. **Where the design drifted, say what drifted** in a line ("the door came back as a pair of
   glass doors") and run again with that part named first and more exactly ("one oak door, a
   single leaf, flush with the wall, not glass, not double"), with fewer other references, or on
   another edit endpoint (fal describes the GPT Image edits in the table as changing only what is
   asked); say which you changed. A picture whose design drifted is never shown as the design.

## Saying how a picture was made

Every picture made from other pictures (a render, a drawing, a photo, a library entry) says how
it was made, in one line under it, without being asked: what went in, by tag and what each is;
the model, by its name; and the prompt, or its first sentence where it is long. The
person should never have to ask for the inputs or for a comparison. Keep the whole recipe on the
result's entry, so the next run starts from it and the person can read it:

```text
library_upsert(section="Views", name="Courtyard, late afternoon", tag="@courtyard-mood",
  metadata={"model": "openai/gpt-image-2.5/flare/edit", "made_from": ["@render-courtyard"], "prompt": "<the whole prompt>"})
```

- Right: "From @render-courtyard (Blender, the Courtyard camera, with materials) on GPT Image 2.5
  Edit. Prompt: 'Keep @render-courtyard exactly: the same
  camera position, height, lens, framing, and perspective; …'"
- Wrong: the picture alone, and the render it came from shown only once the person asks for "the
  raw inputs".
