---
name: shaders
description: Make shader art - a picture or a loop drawn by one GLSL fragment shader - that runs live in the person's browser beside the chat and renders to a still or a looping video kept in the library. Open it whenever a person asks for a shader, Shadertoy or GLSL code, generative or procedural art, a raymarched scene, a landscape, sea, or sky drawn in code, an animated background or texture made in code, or a looping abstract visual. A p5.js sketch, a flow field, or a particle system with seed controls is algorithmic-art's.
disciplines: all
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.

  glsl/, templates/, references/, scripts/glsl_tools.py, LICENSE, and CREDITS.md are gokayfem/shader-skills
  (MIT) at commit 69352bd2edcb4a1cdaeb023edcf4edb8d15a8862, in part: its multipass studies, worlds, gallery,
  evals, viewer, and adapters, the templates that need a texture or a second pass, and the references about
  those are left out. glsl_tools.py differs only in three loop variables it never read.
-->

# Shader art

A shader here is one fragment shader in GLSL ES 3.00, written the Shadertoy way:
`void mainImage(out vec4 fragColor, in vec2 fragCoord)`, with `iTime`, `iResolution`, `iMouse`, and
`iFrame` given. It runs live in the person's browser beside the chat, and renders to a PNG or a
looping MP4 kept in the library. You write it against this folder's library of tested GLSL
functions, calling them by name; `shader_check` inlines what you call.

Everything you need is in this folder. The links inside the references cite where an idea came
from; do not open them.

## When this applies

Any project, when the person wants a shader, a GLSL or Shadertoy piece, generative or procedural
art, a raymarched object or scene, a landscape, sea, sky, or cloud drawn in code, an animated
background, a texture or pattern, or a looping abstract visual for a post, a stage, or a site.

Not here: motion graphics with words that land on a voice are the `motion` skill's; a 3D scene to
model, light, and render in an engine is the `blender` skill's; a playable game is the `games`
skill's. A shader can still be a part of their work: render it, and hand on the file.

## The loop

1. **Say the picture in a line**: the subject, the framing, the main forms, the materials, the
   light, the motion. A request like "glass jellyfish in god rays" is enough to start: start, and
   say in that line what you are making. Ask (`ask_user`) only what only the person can answer:
   which of two looks, or whether it is for a phone (vertical, 1080 by 1920).
2. **Route it** with [subject routing](references/subject-routing.md): the subject gives the
   rendering model (2D distance fields, raymarched distance fields, a heightfield, a volume), the
   library functions that carry it, and the template to start from. Only the templates in
   `templates/` are here: where a row names one that is not, or a `multipass/` study, take the
   nearest template that is.
3. **Write it from the template.** Read the template (`templates/NAME.glsl`), keep its structure
   (art constants at the top, `DEBUG_MODE`, the scene's `map`, the camera, the light, the color
   pipeline), and change the scene. Call library functions by their names; find them in the
   [library index](references/library-index.md), by name or by what each says it is used for.
   Never paste a library function's body or write your own under its name: `shader_check` brings
   the tested one in.
4. **Check it**: `shader_check(source)`. A problem comes back with the line of your source it is
   on, or the library function it surfaced in (a name of yours that is also a library function's,
   or a call with the wrong types). Fix those lines and check again. Two rounds on the same error:
   simplify the part it is in.
5. **Show it**: `shader_check(source, show: true, title)` publishes it as a page the person
   watches run beside the chat, and hands you its first frame. Look at that frame before you say
   anything: black, empty, or not the subject is fixed first. Then say in a line what it is and what
   to watch for. To change it, check it again with `show`, the same `name`, and the new source:
   the page updates in place.
6. **Offer a render**, with `ask_user`: a still, a looping clip, or both, at the size the work is
   for. Recommend the loop for anything that moves.
7. **Render it**: `shader_render(name, kind, ..., save_to)` with the shown shader's name. Look at
   the picture it hands you, then show the file to the person in a card (`show_ui` with an `image`
   or a `video` and its tag in `media`; the `cards` skill has the shape).

Checkpoints, always asked first: a look the person has not chosen between, and the size and length
of a clip for a place it plays (a post, a stage, a site). Everything else, decide and say.

## Recipes

- `shader_check(source)`: checks and answers the library functions used, warnings, and the
  line count. `bundled: true` also hands you the paste-ready single file, for a person who asks
  for the code itself.
- `shader_check(source, show: true, title, name?)`: the live page, kept in the library under
  Artifacts by its name, with its first frame for you.
- `shader_render(name | source, kind: "still", at, width, height, save_to)`: a PNG of the frame at
  `at` seconds, 1280 by 720 unless given.
- `shader_render(name | source, kind: "clip", at, seconds, fps, width, height, loop, save_to)`: an
  MP4 from `at`, 4 seconds at 30 fps unless given. `loop: true` crossfades its last second into its
  opening so it plays round with no jump. A shader whose motion repeats exactly over the clip's
  length loops without it: drive every motion by whole cycles of `6.28318 * iTime / LOOP_SECONDS`,
  with `LOOP_SECONDS` the clip's length, and leave `loop` off.
- A refused render says how long one frame took and why it stopped. Lower the size, the seconds,
  or the frame rate, or make the shader cheaper (fewer raymarch steps, fewer volume samples, AA
  of 1), and render again.

## Rules the browser holds you to

- No `#version` line, no uniforms of your own, no `gl_FragColor`, `texture2D`, or `iGlobalTime`.
- No textures: `iChannel0` to `iChannel3` sample nothing here. Everything is procedural.
- Float literals are written as floats: `2.0 * PI`, `clamp(x, 0.0, 1.0)`.
- No `fract(sin(...) * 43758.5453)` hash: use `hash12`, `hash22`, or `hash33`. The check refuses
  a sine hash.
- No `?:` on structs. The scene's `map(vec3 p)` returns `vec2(distance, materialId)`; `raymarch`,
  `calcNormal`, `softShadow`, and `calcAO` read it.
- Guard what makes NaN: `atan(0.0, 0.0)`, `pow` and `sqrt` of a negative, `normalize` of zero.
- Every loop has a constant bound. Keep `dFdx` and `fwidth` out of branches and loops.
- Coordinates: `vec2 uv = (2.0 * fragCoord - iResolution.xy) / iResolution.y;`, so a pixel is
  `2.0 / iResolution.y` and a vertical frame works as well as a wide one.

## Taste

- **First image fast**: the coordinates, a background, one form, one light. Then, in order:
  proportions, composition, separating the materials, light, atmosphere, color, antialiasing,
  speed. Each step is checked and seen before the next.
- **Light in linear, show in sRGB, once**: decode picked colors with `srgbToLinear`, then
  exposure, then `tonemapAgX` per sample, then the average, then `linearToSrgb`, then
  `ditherTPDF`. A shader that skips this looks flat or burns out.
- **Name the art controls** as constants at the top (scale, softness, palette, light, speed), so a
  change the person asks for is one number.
- **Respect the distance tags** in the index: an `approx` or a bent distance needs a smaller step
  (`stepScale` of `raymarch`), or the surface tears.
- **It runs on their device.** Raymarch steps, volume samples, and AA multiply the work, and a
  phone does all of it. The page draws fewer pixels on a slow device rather than fewer frames, but a
  shader that is cheap from the start looks better everywhere.
- **Say what it is.** A heightfield is not a cave, a foam mask is not a fluid simulation, and a
  glow is not volumetric light unless it integrates a volume.

## Which reference, when

| Read | When |
|---|---|
| [subject routing](references/subject-routing.md) | Every new piece: subject to model, functions, and template |
| [library index](references/library-index.md) | Choosing functions: every one with its signature, exactness, and use |
| [SDF library guide](references/sdf-library-guide.md) | Modeling: blends, repetition, deformation limits |
| [rendering pipeline](references/rendering-pipeline.md) | Lights, shadows, sky and fog, volumes, tonemapping, AA, speed |
| [shader workflow](references/shader-workflow.md) | Planning a complex shader end to end, and its review list |
| [composition and debugging](references/composition-and-debugging.md) | The image reads poorly, or something is wrong in it |
| [noise use cases](references/noise-use-cases.md) | Choosing a noise and building fBm, ridges, or warps |
| [formula cookbook](references/formula-cookbook.md) | Multi-step recipes: lattices of cells, terrain, organic forms |
| [SDF formulas](references/formula-code-couples-sdf.md), [terrain formulas](references/formula-code-couples-terrain.md), [material formulas](references/formula-code-couples-materials.md) | The equation behind a feature, as code |
| [water](references/water-quality.md), [terrain](references/terrain-production.md), [buildings](references/procedural-buildings.md), [vegetation](references/vegetation-habitats.md), [material sampling](references/material-sampling.md) | A sea or coast, a mountain range, a city, woods, or a worn surface |

The references also name the skill's command-line tool (`scripts/glsl_tools.py search`, `bundle`,
`check`): you do not run it. `shader_check` bundles and checks, and the library index is the search.

## Time

A check takes a second or two; showing takes a few more, since its first frame is drawn. A render
draws on the CPU: a 2D piece or a simple raymarched object takes a fraction of a second a frame at
1280 by 720, so a four-second loop takes about a minute; a volume, a sea, or a terrain takes
seconds a frame, and a clip of it may take minutes or be refused. The answer says how long a frame
took: use it to size the next render, and say how long it will take before a long one.

## What is not possible yet

- **One pass.** No buffers that carry a picture from one frame to the next (feedback, trails,
  simulations that grow), and no textures, video, or sound as input.
- **The mouse moves only the live page**: dragging on it sets `iMouse`; a render has the mouse at
  rest, so give a render its camera in code.
- **Renders have no sound**, and nothing is posted unless the person asks (`social_post`, to a
  social connected in the project). The person can download the file from the library, or copy
  the code (`bundled: true`).

## Show your work

- The live page, from `shader_check` with `show`, as soon as the first version compiles and its
  first frame looks right; each change updates the same page.
- Every render: look at its picture yourself, then show the file in a card. A clip that opens
  black is answered with a warning: start it later (`at`) or light its opening, since its tile in
  the library is drawn from its opening.
- Close as the `studio` skill's "A delivery ends the same way every time" says: a short paragraph
  of what you made, then the next steps as `ask_user` with no `recommended`.
