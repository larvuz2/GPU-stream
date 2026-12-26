---
name: shaders
description: Make shader art and shader videos - pictures and clips drawn by GLSL fragment shaders that run live in the person's browser beside the chat and render to a still or an MP4 kept in the library. Open it whenever a person asks for a shader, Shadertoy or GLSL code, generative or procedural art, a raymarched scene, a landscape, sea, sky, or material drawn in code, a seamless loop, a music visualizer that moves to a sound, feedback, trails, or a simulation that grows (reaction-diffusion, fluids, particles), an effect over a picture or video from the library, an animated backdrop for a product, a title, or a vertical post, a shader transition, or a piece of several shader scenes over a soundtrack. A p5.js sketch, a flow field, or a particle system with seed controls is algorithmic-art's.
disciplines: all
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.

  glsl/, templates/, references/, multipass/, scripts/glsl_tools.py, scripts/build_viewer.py,
  scripts/build_alpine_cache.py, scripts/build_sparse_volume.py, LICENSE, and CREDITS.md are
  gokayfem/shader-skills (MIT) at commit c6b9cbd0deab5a3ccc1bdc62285e6c07d9669e60, in part: its
  forest-lod and terrain-lod mesh studies, showcases, worlds, gallery, evals, viewer, adapters, offline
  bakers and salt-marsh solver, and the forest-lod reference are left out. glsl_tools.py differs in
  three loop variables it never read and in counting every name a global declaration of a shader
  declares as the shader's own; glsl/foliage.glsl and references/library-index.md call a parameter
  packedVel where upstream calls it packed, a word Mesa's GLSL compiler reserves; and
  example-selection.md drops a table row and a link to the viewer it does not carry. studies/ is
  gokayfem/glsl-studies (MIT) at commit 1dd7db63d48a661fd8d94471dfb5574ec6803c52, in part and adapted
  by studies/adapt.py; references/studies.md, references/gpu-pitfalls.md,
  references/multipass-layouts.md, and references/fast-motion-and-loops.md are Moody's.
-->

# Shader art and shader video

A shader here is a fragment shader in GLSL ES 3.00, written the Shadertoy way:
`void mainImage(out vec4 fragColor, in vec2 fragCoord)`, with `iTime`, `iResolution`, `iFrame`,
`iMouse`, and `iChannel0` to `iChannel3` given. It may have buffer passes that run before it
(feedback, simulations, bakes), read a picture or a video from the library, and move to a sound. It
runs live in the person's browser beside the chat, and renders to a PNG or an MP4 kept in the
library; several shaders join into one clip with a soundtrack. You write against this folder's
library of tested GLSL functions, calling them by name; `shader_check` inlines what you call.

Everything you need is in this folder. The links inside the references cite where an idea came
from; do not open them.

## When this applies

Any project, when the person wants a shader, a GLSL or Shadertoy piece, generative or procedural
art, a raymarched object or scene, a landscape, sea, sky, cloud, or material drawn in code, a
looping visual, a music visualizer, a simulation or feedback piece, an effect over their picture or
video, an animated backdrop for a product or a title, or a transition.

Not here: motion graphics with words that land on a voice are the `motion` skill's; a 3D scene to
model, light, and render in an engine is the `blender` skill's; a playable game is the `games`
skill's. A shader can still be a part of their work: render it, and hand on the file.

## The loop

1. **Say the picture in a line**: the subject, the framing, the main forms, the materials, the
   light, the motion, and where it plays. A request like "glass jellyfish in god rays" is enough:
   start, and say in that line what you are making. Ask (`ask_user`) only what only the person can
   answer: which of two looks, or whether it is for a phone (vertical, 1080 by 1920).
2. **Search the studies first.** [The studies](references/studies.md) are 184 finished shaders
   (fire, water, materials, plants, machines, space, and more), each in `studies/` and each passing
   the check as it stands. Search that page for a word of the request. Keep a study's first three
   comment lines, its notice, at the top of what you write from it. Its controls are constants at
   the top: `uOpen` (an alternate state or cutaway), `uLightMode` (0 hero, 1 neutral, 2 grazing,
   3 backlit), and `uCamMode` (0 hero framing, 1 close-up); change one number, not the method.
3. **Else route it** with [subject routing](references/subject-routing.md): the subject gives the
   rendering model (2D distance fields, raymarched distance fields, a heightfield, a volume), the
   library functions that carry it, and the template to start from, a file of `templates/`. Where a
   row names a `multipass/` study, run it as [the multipass layouts](references/multipass-layouts.md)
   say.
4. **Write it.** Keep the start's structure (art constants at the top, `DEBUG_MODE`, the scene's
   `map`, the camera, the light, the color pipeline) and change the scene. Call library functions
   by name; find them in the [library index](references/library-index.md). Never paste a library
   function's body or write your own under its name: `shader_check` brings the tested one in. A
   study's own functions stay as they are; it compiles with them.
5. **Check it**: `shader_check(source)`, with its `passes`, `channels`, and `sound` where it has
   them. A problem comes back with the pass and line of your source it is on, or the library
   function it surfaced in (a name of yours that is also a library function's, or a call with the
   wrong types). Fix those lines and check again. Two rounds on the same error: simplify that part.
6. **Show it**: `shader_check(source, show: true, title)` publishes it as a page the person
   watches run beside the chat, and hands you its first frame. Look at that frame before you say
   anything: black, empty, or not the subject is fixed first. Then say in a line what it is and what
   to watch for. To change it, check it again with `show`, the same `name`, and the new source:
   the page updates in place.
7. **Offer a render**, with `ask_user`: a still, a clip, or both, at the size the work is for.
   Recommend a clip for anything that moves.
8. **Render it**: `shader_render(name, kind, ..., save_to)` with the shown shader's name. Look at
   the picture it hands you, then show the file in a card (`show_ui` with an `image` or a `video`
   and its tag in `media`; the `cards` skill has the shape).

Checkpoints, asked once a first version is running: a look the person has not chosen between, and the size and length
of a clip for a place it plays (a post, a stage, a site). Everything else, decide and say.

## The calls

- `shader_check(source)`: checks, and answers the library functions used, warnings, and the line
  count. `bundled: true` also hands you the paste-ready file, for a person who asks for the code.
- `shader_check(source, show: true, title, name?)`: the live page, kept in the library under
  Artifacts by its name, with its first frame for you.
- `shader_render(name | source, kind: "still", at, width, height, save_to)`: a PNG of the frame at
  `at` seconds, 1280 by 720 unless given.
- `shader_render(name | source, kind: "clip", at, seconds, fps, width, height, loop, track, save_to)`:
  an MP4 from `at`, 4 seconds at 30 fps unless given, up to 60 seconds and 60 fps, up to 1920 pixels
  a side and 1920 by 1080 pixels in all (1080 by 1920 fits).
- `shader_render(scenes, transition_seconds, track, fps, width, height, save_to)`: one clip of up to
  12 shaders in order (below).

What a shader is besides its source, the same on both tools and on each scene:

- `passes`: up to 8 buffer passes that run before the image, in order, each
  `{"name", "source", "channels", "format", "size", "run", "steps", "step"}`. `name` is a letter
  then letters, digits, or `_` (not `Image`). `format` is `f32` (the default) or `f16`. `size` is
  `[width, height]`, 1 to 4096 a side and 2048 by 2048 in all; left out, the frame's. `run` is
  `frame` (every frame, the default) or `once` (a bake when the shader starts, `steps` times, up to
  64, with `iFrame` 0, 1, ...). A `frame` pass runs `steps` times a frame (up to 16), or with
  `step` on a fixed clock of that many seconds a run (`steps` then caps how many runs one frame
  catches up), so a simulation is the same at any frame rate.
- `channels`: what `iChannel0` to `iChannel3` read, for the image and for each pass:
  `{"pass": "A"}` (its latest result; a pass reading itself gets its own last run: feedback),
  `{"pass": "A", "previous": true}` (the result before another pass's latest), `{"tag": "@photo"}`
  (a library picture, or a video that plays with `iTime` and loops), or `{"sound": true}`. Each may
  add `filter` (`nearest` or `linear` for a pass, nearest by default for `f32` and linear for `f16`;
  `mipmap` too for a library file) and `wrap` (`clamp`, `repeat`, or `mirror`). A picture's
  `(0, 0)` is its lower left, as on Shadertoy.
- `sound`: a library sound's tag. The page plays it, a clip carries it, and the shader reads
  `iBass`, `iMid`, `iTreble`, and `iLevel` (each 0 to 1) and `iBeat` (1 on a beat, fading), with
  `{"sound": true}` on a channel as a 512 by 2 texture: the spectrum at `y` 0.25, low to high along
  `x`, and the waveform at `y` 0.75.
- `common`: code put in every pass, after the pass's own opening comments and `#define`s.

## Kinds of video

**A seamless loop.** Drive every motion by whole turns of `6.28318 * iTime / LOOP_SECONDS`, with
`LOOP_SECONDS` the clip's length, as a constant at the top: the last frame then runs into the first.
Many studies already repeat every 3 seconds (`fract(uTime / 3.)`): change that to your loop's
length, or render a whole number of their periods. Smoke, ink, or cloud that drifts one way loops by
mixing its noise, not its picture: read [fast motion and loops](references/fast-motion-and-loops.md)
before writing one. Any other motion that cannot repeat (growth, a plume from a source) takes
`loop: true`, which crossfades the clip's last second into its opening.

```json
{"source": "<a study, its turn set to 2 turns in LOOP_SECONDS = 8.0>", "kind": "clip",
 "seconds": 8, "fps": 30, "width": 1280, "height": 720,
 "save_to": {"section": "Shaders", "name": "Universal joint loop", "tag": "@joint-loop"}}
```

**Something fast.** A flight, a race, a burst on a beat: drawn at one instant a frame, it flickers from
place to place. Give the shader a shutter, as
[fast motion and loops](references/fast-motion-and-loops.md) has it, before rendering the clip.

**A music visualizer.** The sound is a library entry (`sound`): theirs, or one you make first with
`generate_audio`.
Move large things with `iBass`, flash on `iBeat`, color with `iMid` and `iTreble`, and draw the
spectrum or the waveform from the sound channel. The clip carries the sound, trimmed or looped to its
length, and its levels move the picture as they do live.

```json
{"source": "...", "sound": "@beat", "channels": {"iChannel0": {"sound": true}}, "kind": "clip",
 "seconds": 8, "width": 1080, "height": 1920,
 "save_to": {"section": "Shaders", "name": "Beat rings", "tag": "@beat-rings"}}
```

**A simulation or feedback piece.** The state lives in a pass that reads itself: write its starting
state where `iFrame == 0`, and one step of the rule otherwise, reading its neighbors with
`texelFetch(iChannel0, ivec2(fragCoord), 0)`. Give it a fixed `size` smaller than the frame and
several `steps` so it grows fast enough to see, then let the image pass draw it (lit from its own
slope, colored by its value). Trails are the same: the pass mixes its last frame, a little dimmed,
with what moves now. A clip of it is simulated from frame 0, so it matches the live page.

```json
{"source": "<image: draws iChannel0>", "passes": [{"name": "A", "source": "<one step of the rule>",
 "size": [480, 270], "steps": 12, "channels": {"iChannel0": {"pass": "A"}}}],
 "channels": {"iChannel0": {"pass": "A", "filter": "linear"}}, "kind": "clip", "seconds": 8,
 "save_to": {"section": "Shaders", "name": "Enamel growth", "tag": "@enamel-growth"}}
```

**A shader over a picture or video from the library.** Bind its tag to a channel and sample it at
`fragCoord / iResolution.xy`, bent, split, or recolored: ripples, a reflection, heat shimmer, a
glitch, a duotone, a light leak. Decode what you sample with `srgbToLinear` before you light it.
Fit the picture to the frame yourself where their shapes differ, so nothing stretches.

```json
{"source": "...", "channels": {"iChannel0": {"tag": "@sunset", "filter": "mipmap", "wrap": "mirror"}},
 "kind": "clip", "seconds": 6,
 "save_to": {"section": "Shaders", "name": "Sunset lake", "tag": "@sunset-lake"}}
```

**A backdrop for a product or a title.** Keep it quiet where the subject or the words will sit
(darker, slower, less detail in the middle third), loop it, and render it at the size the piece is
cut at: `width: 1080, height: 1920` for a vertical post. Hand the file to `motion` or `cutroom`,
which put the words and the product over it; a shader draws no text.

**A transition.** A shader that reads two library pictures or videos on two channels and mixes them
by a mask that moves with `iTime` (a wipe of noise, a dissolve, a ripple out from the middle), as a
clip as long as the transition. Between two shaders of your own, use `scenes` instead.

**Several scenes with a soundtrack.** `scenes` joins up to 12 shaders into one clip, each
`{"name"}` (a shown one) or `{"source", "passes", "channels", "sound"}`, with its `seconds`, `at`
(where in its own time it starts), and `transition` (`fade`, the default, or `cut`). The clip is as
long as its scenes together, 60 seconds at most; `transition_seconds: 0.6` sets the crossfades (0.5 by default, at most 2, and at most half
the shorter scene). `track` is the library sound under the whole clip, which a piece
to watch has (the `studio` skill's `references/sound.md`) and a loop or a backdrop goes without; a
scene that reacts to a sound hears it when its `sound` is the same tag. `loop` is for one shader only.
A `track` that is a narration takes its voice as the `studio` skill's `references/own-voice.md` says:
the person's own where they have one, else one question whose first option is "Use your own voice".

```text
{"scenes": [{"source": "<tunnel>", "sound": "@beat", "seconds": 3},
            {"name": "sunset-lake", "seconds": 3},
            {"source": "...", "passes": [...], "channels": {...}, "seconds": 3, "transition": "cut"}],
 "transition_seconds": 0.6, "track": "@beat",
 "save_to": {"section": "Shaders", "name": "Three scenes", "tag": "@three-scenes"}}
```

## Rules the browser holds you to

The check refuses a shader that breaks one of the first six, and the renderer the seventh; the rest
come out as wrong pixels.

- No `#version` line, no `gl_FragColor`, `texture2D`, or `iGlobalTime`, and a `mainImage` in every
  pass.
- Float literals are written as floats: `2.0 * PI`, `clamp(x, 0.0, 1.0)`.
- No `fract(sin(...) * 43758.5453)` hash: use `hash12`, `hash22`, or `hash33`.
- `smoothstep`'s first edge is below its second.
- A channel reads one thing: a pass that exists, a tag of the library, or the sound of a shader
  that has `sound`.
- Your names are not the library's: a function, constant, or global of yours named like a library
  function takes its place, and the library functions that call it then fail to compile.
- No name `packed`: the check takes it, and the renderer refuses it.
- A uniform of your own stays zero: make it a constant.
- Every loop has a bound. Keep `dFdx` and `fwidth` out of branches and loops.
- Guard what makes NaN: `atan(0.0, 0.0)`, `pow` and `sqrt` of a negative, `normalize` of zero.
  [GPU pitfalls](references/gpu-pitfalls.md) has the rest.
- The scene's `map(vec3 p)` returns `vec2(distance, materialId)`; `raymarch`, `calcNormal`,
  `softShadow`, and `calcAO` read it.
- Coordinates: `vec2 uv = (2.0 * fragCoord - iResolution.xy) / iResolution.y;`, so a pixel is
  `2.0 / iResolution.y` and a vertical frame works as well as a wide one.

## Taste

- **First image fast**: the coordinates, a background, one form, one light. Then, in order:
  proportions, composition, separating the materials, light, atmosphere, color, antialiasing,
  speed. Each step is checked and seen before the next.
- **Light in linear, show in sRGB, once**: decode picked colors and sampled pictures with
  `srgbToLinear`, then exposure, then `tonemapAgX` per sample, then the average, then
  `linearToSrgb`, then `ditherTPDF`. A shader that skips this looks flat or burns out.
- **Name the art controls** as constants at the top (scale, softness, palette, light, speed, loop
  length), so a change the person asks for is one number.
- **Respect the distance tags** in the index: an `approx` or a bent distance needs a smaller step
  (`stepScale` of `raymarch`), or the surface tears.
- **Move to the music, not on top of it**: big shapes on the bass, flashes on the beat, small detail
  on the treble, and a floor of motion that keeps going in a quiet passage.
- **It runs on their device.** Raymarch steps, volume samples, and AA multiply the work, and a
  phone does all of it. A shader that is cheap from the start looks better everywhere.
- **Say what it is.** A heightfield is not a cave, a foam mask is not a fluid simulation, and a
  glow is not volumetric light unless it integrates a volume.

## Which reference, when

| Read | When |
|---|---|
| [studies](references/studies.md) | Every new piece, first: 184 finished shaders in `studies/` to start from, by subject, with how heavy each is |
| [subject routing](references/subject-routing.md) | No study fits: subject to rendering model, functions, and template |
| [multipass layouts](references/multipass-layouts.md) | Running a `multipass/` study: its sources, passes, and channels |
| [example selection](references/example-selection.md) | Choosing which template or multipass study to start a mixed scene from, and checking the result; its catalog is [the studies](references/studies.md) here |
| [research studies](references/research-studies.md) | One of the templates built on a published method (a black hole, structural color, streamlines, reaction-diffusion, a tidal inlet): the physics behind it and how to review it; not the catalog of studies |
| [world rendering](references/world-rendering.md) | A scene the camera travels through (underwater, a coast over a day, a forest): what to build around the shot |
| [frame timing](references/frame-budgets.md) | Comparing two versions of a shader for speed, and where a world's time goes |
| [fast motion and loops](references/fast-motion-and-loops.md) | A clip with fast motion, or a seamless loop of smoke, ink, or cloud that drifts |
| [GPU pitfalls](references/gpu-pitfalls.md) | A render too slow or refused, or black rings, NaN holes, bands, or speckle |
| [library index](references/library-index.md) | Choosing functions: every one with its signature, exactness, and use |
| [SDF library guide](references/sdf-library-guide.md) | Modeling: blends, repetition, deformation limits |
| [rendering pipeline](references/rendering-pipeline.md) | Lights, shadows, sky and fog, volumes, tonemapping, AA, speed |
| [shader workflow](references/shader-workflow.md) | Planning a complex shader end to end, and its review list |
| [composition and debugging](references/composition-and-debugging.md) | The image reads poorly, or something is wrong in it |
| [noise use cases](references/noise-use-cases.md) | Choosing a noise and building fBm, ridges, or warps |
| [formula cookbook](references/formula-cookbook.md) | Multi-step recipes: lattices of cells, terrain, organic forms |
| [SDF formulas](references/formula-code-couples-sdf.md), [terrain formulas](references/formula-code-couples-terrain.md), [material formulas](references/formula-code-couples-materials.md) | The equation behind a feature, as code |
| [water](references/water-quality.md), [terrain](references/terrain-production.md), [buildings](references/procedural-buildings.md), [vegetation](references/vegetation-habitats.md), [material sampling](references/material-sampling.md) | A sea or coast, a mountain range, a city, woods, or a worn surface |

The references also name the skill's command-line tools, an offline viewer, and a browser timing
harness: you run none of them, and the viewer is not here. `shader_check` bundles and checks, the
library index is the search, a render's answer is the timing, and the live page is the viewer.

## Time

A check takes a second or two; showing takes a few more, since its first frame is drawn. A render
draws on CPUs, so these are rough guides, measured here, not promises: seconds a frame, on a quiet
renderer and on a busy one.

| Shader | 1280 by 720 | 1080 by 1920 |
|---|---|---|
| 2D field | 0.06 to 0.2 | 0.11 to 0.42 |
| Raymarched object | 0.08 to 0.43 | 0.17 to 1.0 |
| Volume (clouds, smoke) | 0.5 to 4.4 | 1.1 to 8.6 |

A study's page gives its own weight: the median study took 0.29 seconds a frame at 640 by 360,
and 30 of the 184 took over 2 seconds. A clip's frames are split across renderers, but a shader with
passes is drawn as one run from its first frame. Eight-second clips took, here: a 2D visualizer at
1080 by 1920, 17 seconds; a reaction-diffusion at 1280 by 720, 16; a raymarched study at 1280 by
720, 87 (0.64 seconds a frame). A render is timed on its first frames, and one that would take
more than 5 minutes is refused at once with how long a frame took: render fewer seconds, fewer
frames a second, a smaller size, or a cheaper shader (fewer steps or samples, AA of 1). Say how long a long render will take before you start it.

## What is not possible yet

- **No GPU for renders.** A render is drawn on CPUs, which bounds how heavy a clip can be (above).
- **The mouse moves only the live page**: dragging on it sets `iMouse`; a render has the mouse at
  rest, so give a render its camera in code.
- **Bounds.** 8 passes run in the order given, each once or `steps` times a frame; a pass cannot
  run its own number of times inside another's loop, so a solver that needs that, like
  `multipass/duct-smoke`, does not run. Clips are up to 60 seconds and 1920 by 1080 pixels; a
  sound is read for its first 60 seconds and loops; a library file a shader reads is up to 64 MB,
  a picture up to 4096 pixels a side, and a video's frame up to 1920 by 1080.
- **No text, cube maps, 3D textures, keyboard, webcam, or microphone** as inputs, and a video's
  own sound is not heard: a shader hears a sound entry of the library, by `sound` or `track`.
- **Nothing is posted** unless the person asks (`social_post`, to a social connected in the
  project). The person can download the file from the library, or copy the code (`bundled: true`).

## Show your work

- The live page, from `shader_check` with `show`, as soon as the first version compiles and its
  first frame looks right; each change updates the same page.
- Every render: look at its picture yourself, then show the file in a card. A clip that opens
  black is answered with a warning: start it later (`at`) or light its opening, since its tile in
  the library is drawn from its opening.
- Close as the `studio` skill's "A delivery ends the same way every time" says: a short paragraph
  of what you made, then the changes offered in one line.
