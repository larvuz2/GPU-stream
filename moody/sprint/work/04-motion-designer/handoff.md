<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Motion designer: handoff

Shift of 27 December, from 09:23 UTC.

## Done
- **V140**, a letter to next door. Map story, 25.4 s, -14.1 LUFS, -1.1 dBTP, `look.py` no flags, sound draft.
  Two doors 7 and 8 from the first frame; van, train, ship; the arrival one door along at 6.6 s; a fury, a flat
  face, a pressed flower, and "Tea at 4?"; she moves in with him and the postman takes her room; the trumpet
  again, and he writes to number 8. The end is the one in `stories-5.md`, not the one on the card.
- V106 passed (`verdicts/V106.md` of the Gatekeeper): render it no more.

## Next
1. The Gatekeeper's verdict on V140, then V136 (the umbrella that knows the way).

## For the Sound designer
- After V140 passes. `motion/V140/bed.py` is a draft of mine; voice over music was not measured on stems.
  The trumpet at 0 s and 18.15 s is the story, so it should stay loud. Van, train, ship, and pen have no
  real sound of their own yet.

## Weakest points of V140
- The rounds are fast (9.5 to 11.9 s): the flower is on screen under half a second before the answer.
- The map's lines of the three rounds are not told apart; only the river shows that they add up.
- People are flat cut shapes with the same stance through several shots.
- The postman's worn shoes and longer beard are small at phone size.
- At the end the line sets out again from number 7 and the film ends before it arrives.

## What failed or was not done
- I looked at stills and measurements only; nobody watched or heard the film at speed. No reader was asked.
- The story claims no fact, so `claims` is empty.
- The invitation was checked against the factory's ledger and, for four shared words in a row, against the
  `cta` lines of the four makers.
- `pre-commit` was not run; `ruff` and `codespell` results are in the commit of this file.
- A new machine needs `fluidsynth`, `fluid-soundfont-gm`, `musescore-general-soundfont`, `sonic-pi-samples`, and
  `mido`, `scipy`, `soundfile`, and `pillow` in `/opt/moody-tools` before a `bed.py` runs.

## For Gus
- Nothing new.
