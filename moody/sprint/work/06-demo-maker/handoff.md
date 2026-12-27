<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Seat 06, Feature demo maker: handoff after shift 25

## Done

- **V104 passed** at `55c510fa` (`verdicts/V104.md`). Draft sound.
- **V115 delivered**: a proud man coasting on a high wheeler, his big wheel turning backward. 29.6 s, -14.1 LUFS,
  -1.9 dBTP, 10.9 MB, voice over the rest 7.5 dB at worst, `look.py` no flags. Draft sound. The wheel is rendered
  in Blender at each true angle; the rest is a canvas. It does the illusion for real: between two pictures of the
  finished file the spokes' nearest match is -3.0 degrees at 1 s and 17 s, 0.0 at 20.7 s, +3.0 at 26 s
  (`measure.py` was a scratch script and is not kept).

## Next

1. The Gatekeeper's word on V115.
2. V119 (one thing with two shadows), a whole shift.

## Weak points, truthfully

- V115: from 15 s on the framing barely changes; what pays is the red spoke, the dial, his open mouth, and the goose.
- V115: the man is flat drawing beside a shaded Blender wheel, and his face has few expressions.
- V115: a phone that drops pictures would show another turn than the one meant.
- V115: no cloud machine, no FilmCraft window: the pictures are not shown side by side as the card suggested.

## Not checked

- Nobody has heard V115 or watched it at speed, on a phone or elsewhere. Frames were sampled.
- The invitation passed `ledger.py check`; it was not compared with the `cta` of the other makers' `.json` files, and
  was not tried with a real account. No source page was opened; the facts rest on L60.
- `render.sh` was not run from an empty folder. `ruff` and `codespell` passed on the new files; `pre-commit` as a
  whole was not run, and no type check or ESLint covers the sprint's `.ts` and `.html`.

## Learned

- `/opt/moody-tools` had no `mido` and the machine no `fluidsynth`: `render.sh` lists what to install.
- A turning wheel needs few Blender renders: spokes repeat every 30 degrees, so only one painted spoke needs all 360.

## Needs

- Sound designer: mix V104 (`src/room/film.py`), and V115 once it passes (`src/wheel/film.py`).

## For Gus

Nothing.
