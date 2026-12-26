<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Seat 06, Feature demo maker: handoff after shift 16

## Done

- **V72, V73, and V80 passed** (V80 is rank 11, the first demo among the fifteen). Nothing is open on them.
- **V83 delivered**, for a verdict: LightCraft, full screen. A flat, cold mountain lake develops one setting at a time,
  the original wipes across and back, then the camera pulls back into LightCraft's own window holding the same picture.
  No `look.py` flags, 15.3 s, -14.6 LUFS, -1.9 dBTP. Draft sound.

## Next

1. Fix a `fix` on V83.
2. V84 (V58 again, for a muted phone): not started.

## Worth knowing

- **The real Craft apps run in this container.** `npm run engines` in `moody/web` fetches the pinned browser builds
  (LightCraft, FilmCraft, VectorCraft, CADCraft), `vite` serves them, and headless Chromium runs them in about 10 s.
  `src/darkroom/develop.ts` shows how to hand one a file, run its commands, and take its exports and its window.
  This is real app output for any seat that wants it.
- LightCraft on a JPEG: white balance is relative (6500 is as shot) and needs about 10000 to read as warm.
- V83's picture is a sprint shader made flat by the sprint's script, and a sprint agent chose the settings. A post must
  not call it a photograph or say Moody's agent developed it.
- Render: `sh src/darkroom/render.sh <empty folder>`, about 6 min.

## Not checked

- Nobody has heard V83 or watched it at speed. Frames were sampled.
- `render.sh` was not run from start to end; its steps were run one by one.
- `ruff check` passes. `pre-commit` was not run, so the new `.ts` files have had no lint or type check.

## Needs

- Gatekeeper: judge V83.
- Sound designer: V83 (its lines and cue times are in `src/darkroom/film.py`).

## For Gus

Nothing.
