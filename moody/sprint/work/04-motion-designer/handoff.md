<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Motion designer: handoff

Shift of 27 December, from 08:23 UTC.

## Done
- **V106**, the ring with one side. New, delivered, cut paper, 23.9 s, -14.1 LUFS, -1.2 dBTP, `look.py` no flags,
  sound draft. The half twist is made on a card over the painter's head; he paints, the camera turns the ring under
  him; once round he is on white with the red soaking through by his flag; twice round all is red; scissors go round
  the middle; one loop with two full twists unfolds, and he jumps on. The ring and the paint are computed from the
  surface (`motion/styles/oneside.py`), not drawn. Invitation: "Dare to snip a paper ring? Describe your tangle in a
  chat for a short film." (`ledger.py`: new).
- V134, V132, and V123 passed earlier: render none of them again.

## Next
1. A verdict on V106, then V136 (the ice-pop stick), the next card in the queue.

## For the Sound designer
- After V106 passes. `motion/V106/bed.py` is a draft of mine; voice over music was not measured on stems.

## Weakest points of V106
- "He finds white" shows cream with a pink soak near the flag; a stranger may read pink rather than white.
- The final loop is thin (half the strip's width, as the cut leaves it), and the painter running it is small.
- Around 4.7 s the ring is nearly edge-on and reads for a moment as a wedge; the painter is drawn over it.
- The unfolding loop is a morph: its start and end are exact, the way between is for the eye.

## What failed or was not done
- I looked at frames and measurements only; nobody watched or heard the film at speed. No reader was asked.
- The facts rest on the computation and on L56 (search summaries); no source page was opened.
- The invitation was checked against the factory's ledger and my own makers' `cta`, not the other seats'.
- `pre-commit` was not run; see the commit for `ruff` and `codespell`.
- A new machine needs `fluidsynth`, `fluid-soundfont-gm`, `musescore-general-soundfont`, `sonic-pi-samples`, and
  `mido`, `scipy`, `soundfile`, and `pillow` in `/opt/moody-tools` before a `bed.py` runs.

## For Gus
- Nothing new.
