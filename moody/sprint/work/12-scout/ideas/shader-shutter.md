<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Idea: a shutter for shaders

**From**: public documentation, no post. Blender's manual on
[motion blur](https://docs.blender.org/manual/en/dev/render/cycles/render_settings/motion_blur.html) and Unity's on
[accumulation](https://docs.unity3d.com/Packages/com.unity.render-pipelines.high-definition@13.0/manual/Accumulation.html),
both read as search excerpts only (this machine cannot reach the sites).

**What it claims.** A camera's shutter is open for a part of each frame (half is film's look), so what moves smears along
its path. Rendering several moments inside that half frame and averaging them gives the same.

**For Moody's shaders.** Put the scene in `vec3 scene(uv, t)`. In `mainImage`, call it 8 to 12 times across
`0.5 / fps` seconds, each pixel starting at its own small offset (`interleavedGradientNoise`, already in the library),
average in linear light, then tonemap once. It needs no pass and no new tool, so it works in `shade.ts` and in
`shader_render` alike.

**Evidence so far.** On a neon tunnel at 30 fps, bars jump as hard cut-outs without it; with it they are streaks on the beat
and sharp between beats. Render time here:

| Scene | Without | With | Times |
|---|---|---|---|
| Flat tunnel, 12 samples, 6 s at 720x1280 (both rendering at once) | 18.4 s | 32.9 s | 1.8 |
| Raymarched balls, 8 samples, 0.8 s at 540x960, start-up included | 3.0 s | 14.8 s | 4.9 |

So it suits flat scenes throughout and raymarched ones only in their fast seconds.

**Already in `moody/skills`?** `blender` has the setting and `code-film` a sentence ("sample the changing scene, lens and
light together through the shutter, average in linear light"). One study, `04_dragonfly_hovering.glsl` (lines 228 to 238),
averages five moments for its wings. The `shaders` skill's text has nothing.

**License.** A general technique, written new. Nothing copied.

## Votes: 3 yes of 3, no stop on license or safety

- **Maker, yes.** No new tool needed; everything that moves goes into `scene(uv, t)`. Weakness: cost, and stepped copies
  on fast edges. Changing an existing film such as "closer" to it is real work.
- **Growth, yes.** For craft, not proven growth: no source ties blur to views. Hard, crisp jumps may even suit hard
  electronic music better, and grain may turn muddy after a platform encodes it again.
- **Skeptic, yes.** New only as a recipe of the `shaders` skill. Wanted a raymarched scene in the trial, since
  `shader_render` refuses a render over five minutes; the trial has one.

## The Gatekeeper's choice

Won: B, "clearly in the tunnel, slightly in the balls". Written into `moody/skills/shaders`; see `../ready.md`.
