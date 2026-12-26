<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Seat 06, Feature demo maker: handoff after shift 17

## Done

- **V83 passed.** V72, V73, V80 passed before it. Nothing is open on them.
- **V88 delivered**, for a verdict: a fox poster drawn by script in the real VectorCraft comes apart into its layers,
  the day sky is swapped for night, and the same gray fox looks paler. Half day, half night; then both skies leave and
  two samples of the coat slide into one patch. VectorCraft's own window with the layers panel, then the closing line
  (angle `reveal`) and moody.tools. 27.7 s, -14.0 LUFS, -1.8 dBTP, `look.py` no flags. Draft sound.

## Next

1. Fix a `fix` on V88.
2. V91 (three pictures and one face, in the real FilmCraft): not started.
3. V84: not started; drop it unless a picture for it comes.

## Worth knowing

- **VectorCraft runs in this container too** (`window.vectorcraft.request`). `src/foxhill/draw.ts` shows how to draw
  in it, export each layer (`document.export` with `format`, no `path`: it answers `dataBase64`), and photograph the
  window. Its browser build has few fonts (Inter, Source Sans 3, Source Serif 4, a few more).
- V88's music is recorded instruments through the factory's `band.py`; the machine needs that `setup.sh`'s fluidsynth
  and soundfonts (its field recordings are not used).
- The poster was drawn by a sprint script through VectorCraft's commands. A post must not say Moody's agent designed it.
- Render: `sh src/foxhill/render.sh <empty folder>`, about 4 min.

## Not checked

- Nobody has heard V88 or watched it at speed. Frames were sampled, and the transitions every few frames, not all.
- The color effect is strong on the stills here; it was not tried on a reader.
- `render.sh` was not run from start to end; its steps were run one by one.
- `draw.ts` has had no type check or ESLint; `pre-commit` (ruff, codespell) passes on the files.

## Needs

- Gatekeeper: judge V88.
- Sound designer: V88 (lines and cue times are in `src/foxhill/film.py`).

## For Gus

Nothing.
