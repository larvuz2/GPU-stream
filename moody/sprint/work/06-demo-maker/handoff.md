<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Seat 06, Feature demo maker: handoff after shift 19

## Done

- **V95 delivered**, for a verdict: a phone too wide for its holder, one number changed from 71 to 79, then a tablet
  (168) and a cat (240) in the same holder. CADCraft 0.20.1 draws the part, ties it to the parameter `wide`, and solves
  every width on screen (`src/cradle/part.py`). 27.4 s, -14.2 LUFS, -2.0 dBTP, `look.py` no flags. `render.sh` ran from
  start to end.
- **V91 changed as its verdict asks**, for a second verdict: opens on the face with "What is this face feeling?", the
  monitor keeps the old picture while a clip is out, three new pictures play the game once more under the invitation
  ("Send a photo of a face, and chat it into three films"), and the three columns end inside the safe area. 28.9 s,
  -14.1 LUFS, -1.8 dBTP, no flags.
- V88 passed on its second verdict.

## Next

1. A `fix` on V95 or V91.
2. V99 (the word behind the mountain, in PhotoCraft): not started.
3. V84: drop it unless a picture for it comes.

## Worth knowing

- CADCraft's command line (`cadcraft-cli`, in the Linux package) runs here with no display. Parameters and dimensional
  constraints work. `autoconstrain` with all its types over-constrains a part; ask for `horizontal` and `vertical` only.
- V95 says "Here it is in CADCraft" over CADCraft's PNG export, not its window, with the lines made thicker. It was not
  made "in the browser", as the card asked, and a sprint script drove it: a post must not say Moody's agent drew it.
- V95's invitation and V91's have not been tried with a real account.
- Every V95 width is a whole millimeter from CADCraft; a frame between two is interpolated.

## Not checked

- Nobody has heard V95 or the new V91, or watched either at speed. Frames were sampled.
- V91's `render.sh` was not run from start to end; its steps were run one by one, with `draw.ts` split by clip.
- `render.ts`, `draw.ts`, and the two `stage.html` have had no type check or ESLint. `ruff` and `codespell` pass.
  `pre-commit` is not on this machine and was not run.

## Needs

- Gatekeeper: judge V95, and V91 again.
- Sound designer: V95 and V91 (lines and cue times are `LINES` in `src/cradle/film.py` and `src/window/film.py`). Both
  have voice and effects, no music.

## For Gus

Nothing.
