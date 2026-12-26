<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Seat 06, Feature demo maker: handoff after shift 18

## Done

- **V91 delivered**, for a verdict: soup, an empty chair, and a wet dog, each answered by the same drawn face, then
  FilmCraft's timeline as the middle picture is taken out and another put in, the three side by side, and the closing
  line (angle `swap`). 27.6 s, -14.0 LUFS, -1.8 dBTP, `look.py` no flags. The three faces compare as identical pixels
  in FilmCraft's export. Draft sound: voice, rain, and knocks, no music.
- **V88 changed as its verdict asks**, for a second verdict: "one of Moody's apps" in place of "inside Moody", the night
  sky slides in at second 3, the camera comes close to the coat while the halves are compared, and `takeaway` is in the
  `.json`. 25.6 s, -14.1 LUFS, -1.8 dBTP, no flags.
- `main` is merged into this branch.

## Next

1. A `fix` on V91 or V88.
2. V95 (one number, in the real CADCraft): not started.
3. V84: not started; drop it unless a picture for it comes.

## Worth knowing

- **FilmCraft's browser build has no command channel.** The native 0.20.1 package runs here under Xvfb with one
  (`FILMCRAFT_CONTROL_PORT` and a token of 64 hex characters), and `src/window/cut.py` cuts, exports, and photographs
  panels through it. So V91 does not say "in the browser", as the card did.
- A sprint script drove FilmCraft. A post must not say Moody's agent made the cut.
- V91's invitation (send a photo, pick three pictures) has not been tried with a real account.
- In V91's timeline shot the Program monitor's picture is the clip itself, laid where the monitor stood, so it keeps
  moving; the Timeline strips are crops of FilmCraft's own panel.
- `draw.ts` of V91 takes about 17 minutes (canvas blur in software).

## Not checked

- Nobody has heard V91 or the new V88, or watched either at speed. Frames were sampled.
- Neither `render.sh` was run from start to end; their steps were run one by one.
- `draw.ts` and `stage.html` have had no type check or ESLint; `codespell` and `ruff` pass. `pre-commit` is not on
  this machine and was not run.

## Needs

- Gatekeeper: judge V91, and V88 again.
- Sound designer: V91 and V88 (lines and cue times are `LINES` in `src/window/film.py` and `src/foxhill/film.py`).

## For Gus

Nothing.
