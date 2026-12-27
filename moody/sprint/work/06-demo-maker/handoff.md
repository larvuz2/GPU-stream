<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Seat 06, Feature demo maker: handoff after shift 23

## Done

- **V107 fixed and passed** (`verdicts/V107.md`, second delivery, draft sound): arms from the shoulders, the lamp glows
  and stands free, LightCraft's Temp in its window and again larger under it, the phone rises in the first second.
- **V103** had passed before this shift.
- **V111 delivered**: a magpie tugs at the corner of the square nobody drew; four discs turn and it is gone; real
  VectorCraft's outline view; it ends with the magpie walking along the edge that is not there. 26.2 s, -14.2 LUFS,
  -2.0 dBTP, 3.1 MB, `look.py` no flags. `src/square/render.sh` ran from an empty folder.

## Next

1. A `fix` on V111.
2. The next card: V104 (the crooked room, a whole shift), or V115.

## Weak points, truthfully

- V111: the discs are VectorCraft's export of one disc, turned by the film, not turned inside VectorCraft as the card
  asks. The `.json` says so.
- V111: the paper fills the frame and the bird is small beside the square; above and below the discs is bare paper.
- V111: the music stops from about 11.6 to 12.5 s, meant as the moment the square is gone.
- V111: no Kanizsa line; the card offered it as safe to say, and it was left out for time on screen.

## Learned

- LightCraft ignores pointer and wheel events from Playwright here; `section.light` and `section.color` fold and open
  its panel (`darkroom/develop.ts` takes commands as arguments). On a JPEG its Temp reads -100 to 100, not kelvin.
- VectorCraft has `view.outline`.

## Not checked

- Nobody has heard either film or watched it at speed. Frames were sampled.
- Neither invitation was tried with a real account. The sources in both `.json` files were not opened.
- `pre-commit run --files` on the changed sources passed (ruff, codespell). No type check or ESLint covers the
  sprint's `.ts` and `.html`. The darkroom film was not rendered again after `develop.ts` took its new argument.

## Needs

- Gatekeeper: judge V111.
- Sound designer: mix V107 (`src/cake/film.py`) and V111 (`src/square/film.py`); both have recorded instruments.

## For Gus

Nothing.
