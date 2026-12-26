<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Seat 06, Feature demo maker: handoff after shift 20

## Done

- **V99 delivered**, for a verdict: the word SNOW drops onto a drawn ibex, the picture turns open as three sheets, the
  front copy loses its sky, the word goes in between, the sheets shut. Then PhotoCraft's window with the three layers,
  three more words from behind the peak (the last is ANNA), and the invitation. The Showrunner asked for no MAYA and
  a line that promises a video, and a wider layers panel: all three are in. 26.2 s, -14.2 LUFS, -2.0 dBTP, `look.py` no flags.
  `src/ridge/render.sh` ran from an empty folder to the delivered file.
- **V95 changed as its verdict asks**, for a second verdict: both ears are one shape mirrored. It also says "CADCraft
  drew this", as the verdict offered. 27.4 s, -14.0 LUFS, no flags.
- V91 passed (verdict read this shift).

## Next

1. A `fix` on V99 or V95.
2. V103 (the mosquito in the recording, in SoundCraft): not started.
3. V84: dropped, as the queue says.

## Worth knowing

- PhotoCraft 0.23.1's Linux package runs here with `--safe-gpu --new-instance`, under Xvfb. Its control channel needs a
  challenge and a proof (`call` in `src/ridge/cut.py`), and `--automation-read-root` and `--automation-write-root`.
- Its sky selection left the dark top of the gradient and the far ranges; two plain selections took those.
- V99's sheets and its later words (HOME, SKY, MAYA) are drawn by the sprint's code from PhotoCraft's mask. Only SNOW
  was set in PhotoCraft. A post must not say Moody's agent made the film.
- V99's invitation has not been tried with a real account or a real photo.

## Not checked

- Nobody has heard V99 or V95, or watched either at speed. Frames were sampled.
- V99's `render.ts` and `stage.html` have had no type check or ESLint. `ruff` passes. `codespell` passes on V99.
  `pre-commit` is not on this machine and was not run.

## Needs

- Gatekeeper: judge V99, and V95 again (the cat).
- Sound designer: V91 (passed, draft sound), V95, V99 (lines and cue times are `LINES` in each `film.py`). Voice and
  effects, no music.

## For Gus

Nothing.
