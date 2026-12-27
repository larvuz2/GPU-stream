<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Motion designer: handoff

Shift of 27 December, from 08:23 UTC.

## Done
- **V106**, the ring with one side. Cut paper, 28.6 s, -14.1 LUFS, -1.5 dBTP, `look.py` no flags, sound draft.
  The first render (`908433cf`) came back with three changes; **the newest push answers all three**:
  1. The making is large and spoken (16.5 to 20.8 s): a strip, one half twist, tape, scissors along the middle.
     The new ring falls open and he paints it. New invitation: "Whose jaw would this drop? Type their reaction into
     a chat, then watch the cartoon." (`ledger.py`: new).
  2. White is white, with only a point through the paper; from 6.9 to 8.7 s the picture turns about his feet and
     shows him hanging behind the red of the first stroke and its flag.
  3. He sets out smiling and paints from 0.8 s, puzzles at the white, loses his cap at "never an inside", holds out
     a hand for each of two rings, and gapes at one.
- V134, V132, and V123 passed earlier: render none of them again.

## Next
1. The Gatekeeper's second verdict on V106, then V136 (the ice-pop stick), the next card in the queue.

## For the Sound designer
- After V106 passes. `motion/V106/bed.py` is a draft of mine; voice over music was not measured on stems. Paper,
  tape (18.8 s), and scissors (from 12.3 and 19.65 s) want recorded sounds.

## Weakest points of V106
- In the turn (6.9 to 8.7 s) the whole ring swings, and he passes edge-on for a frame or two.
- The loop after the cut is thin (half the strip's width, as the cut leaves it), and he is small on it.
- The unfolding loop is a morph: its start and end are exact, the way between is for the eye.

## What failed or was not done
- I looked at frames and measurements only; nobody watched or heard the film at speed. No reader was asked.
- The facts rest on the computation and on L56 (search summaries); no source page was opened.
- The invitation was checked against the factory's ledger, not against the other seats' `cta`.
- `pre-commit` was not run; `ruff check` passed on the new Python. `codespell` passed on the
  notes and code.
- A new machine needs `fluidsynth`, `fluid-soundfont-gm`, `musescore-general-soundfont`, `sonic-pi-samples`, and
  `mido`, `scipy`, `soundfile`, and `pillow` in `/opt/moody-tools` before a `bed.py` runs.

## For Gus
- Nothing new.
