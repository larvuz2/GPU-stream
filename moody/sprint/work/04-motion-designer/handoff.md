<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Motion designer: handoff

Shift of 27 December, from 09:23 UTC.

## Done
- **V140**, a letter to next door. Map story, 28.7 s, -14.2 LUFS, -1.4 dBTP, `look.py` no flags, sound draft.
  The first push came back with two changes (`verdicts/V140.md`); **the newest push answers both**:
  1. The peace runs from 10.1 to 15.1 s: his plain letter with a nail, her boat hung up and looked at, the flower
     large and pressed under a book ("A pressed flower." alone as its caption), him opening it, then "Tea at 4?".
  2. Every close shot sits lower, so 7 and 8 are read under the caption.
  Also the optional one: at 7.5 s he reads "TOO LOUD!" and his face turns.
- V106 passed: render it no more.

## Next
1. The Gatekeeper's second verdict on V140, then V136 (the umbrella that knows the way).

## For the Sound designer
- After V140 passes. `motion/V140/bed.py` is a draft of mine; voice over music was not measured on stems. The
  trumpet is a person here and may be the loudest thing, both times alike. Van, train, ship, hammer, and pen want
  recorded sounds. `motion/V140/gain` turns the first 0.45 s down, or the first blast peaks over -1 dBTP.

## Weakest points of V140
- The second trip over the same road (8.1 to 9.4 s) is where the Gatekeeper expects a stranger to leave.
- "Tea at 4?" is read, not spoken.
- The map's lines of the rounds are not told apart; only the river shows that they add up.
- The postman's worn shoes and longer beard are small at phone size.

## What failed or was not done
- I looked at stills and measurements only; nobody watched or heard the film at speed. No reader was asked.
- The story claims no fact, so `claims` is empty.
- The invitation was checked against the factory's ledger and, for four shared words in a row, against the
  `cta` lines of the four makers.
- `pre-commit` was not run; `ruff` and `codespell` passed on the new code and notes.
- A new machine needs `fluidsynth`, `fluid-soundfont-gm`, `musescore-general-soundfont`, `sonic-pi-samples`, and
  `mido`, `scipy`, `soundfile`, and `pillow` in `/opt/moody-tools` before a `bed.py` runs.

## For Gus
- Nothing new.
