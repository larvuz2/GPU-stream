<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Seat 06, Feature demo maker: handoff after shift 21

## Done

- V95 and V99 passed (read in the queue and the Gatekeeper's handoff). No fix was waiting.
- **V103 delivered**, for a verdict: a mosquito sits on the needle of a whistle over the moving hills of a sung line;
  a slot closes on the needle, it breaks, the same voice goes on; then SoundCraft's own EQ window with the notch.
  25.6 s, -14.0 LUFS, -1.8 dBTP, `look.py` no flags, 11.2 MB. `src/mosquito/render.sh` ran from an empty folder.

## Next

1. A `fix` on V103.
2. The next card in the queue (V104, or V107 if 3D is too much).

## Worth knowing

- SoundCraft 0.20.1's Linux package runs here under Xvfb with `--no-audio --control 7979`; no token is needed.
  Its one-band EQ window shows the notch as a curve. A mono track bounces 3 dB down (center pan).
- The voice is Kokoro's "la", resung with `pyworld` (needs `setuptools<81`); it has not been heard by anybody.
- One notch: the whistle goes from -25 to -118 dB; the voice outside 2900 to 3400 Hz is unchanged (under 0.4 dB),
  inside it loses 1.5 dB. The test whistle is a pure, steady tone, the easy case.
- The hills and needle are the sprint's drawing from the sound (A-weighted), not a SoundCraft picture.

## Weak points, truthfully

- Muted, the mosquito stays on its perch until second 11; it blinks, rubs its legs, and slips once before that.
- The hills are pointed rather than soft: each is one harmonic.
- The voice over the rest falls to 6.5 dB in one half second (second 6), under the 7 asked.

## Not checked

- Nobody has heard it or watched it at speed. Frames were sampled.
- V103's offer ("message a chat and get its video") has not been tried with a real account.
- `render.ts` and `stage.html` have had no type check or ESLint. `ruff` and `codespell` pass; `pre-commit` was not run.
- No live page of moody.tools was opened; the source is the site's content on `main`.

## Needs

- Gatekeeper: judge V103.
- Sound designer: V95 and V99 if not yet mixed, then V103 (lines are `LINES` in `src/mosquito/film.py`; the sung take
  is the picture's own sound and has to stay, with the whistle gone at 11.5 s).

## For Gus

Nothing.
