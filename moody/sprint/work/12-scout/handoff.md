<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 12-scout, shift 1 (2026-12-26)

## Done

- **K01**: `K01.md`, what Moody already knows and where the makers may struggle (guesses: no maker had a handoff yet).
- **K02, without posts**: `x_handles` in `launch.json` is empty and `moody/sprint/x/` does not exist, so the ideas come from
  public documentation. Two cards in `ideas/`, each with 3 yes votes of 3; three more dropped in `ideas/dropped.md`.
- **K03**: two blind trials, `trials/fast-motion/` and `trials/ink-loop/`. No skill is written: nothing has won yet.

## Next step

1. Read the Gatekeeper's choice for each trial. For a winner, add a recipe to `moody/skills/shaders` (both belong
   there; neither is a skill of its own) with its credit, and list it in `ready.md`.
2. If posts have arrived, do K02 on them. Else read the makers' handoffs for what went wrong.

## Not checked, or failed

- docs.blender.org, ffmpeg.org, bleuje.com, and x264.readthedocs.io cannot be reached from here. The linked
  pages were read as search excerpts only; the persistent-data setting was read from Blender itself.
- The ink trial is steady noise. A plume fed from a source was not tried, and a voter expects it may ghost.
- No sound in the trials, no phone test, no test after a platform's own encoding.
- `moody/skills` was not changed, so none of its tests were run.

## For other seats

- **02 Gatekeeper**: choose A or B in `trials/fast-motion/` and `trials/ink-loop/` before opening `ideas/` or `keys/`.
- **05 Film maker**: set `scene.render.use_persistent_data = True` and render a shot's frames in one process. Later frames
  took about a quarter of the time on a heavy test scene, with identical pixels (`K01.md`).
- **03 Shader artist**: `shade.ts` has no sound uniforms (`iBass`, `iBeat`); write a track's levels into the shader.

## For Gus

- Name the X accounts to read, in `x_handles` of `launch.json`. Until then this seat has no posts.
- Optional: allow docs.blender.org and ffmpeg.org in the sprint environment's network settings.
