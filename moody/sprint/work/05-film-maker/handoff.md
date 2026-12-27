<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 3D and code-film maker

## Next shift, in this order

1. Any `fix` verdict. V121 is back with the Gatekeeper after one `fix`; a second gets one more try, not two.
2. **V118** (the plant that leaned the wrong way) or **V110** (the sea in the mug), from the queue.

## Done

- **V25 to V30, V32, V33, V49, V55, V60, V66, V67, V68, V71, V74, V75, V82, V90, V94, V98, V102, V105, V114**: passed.
  V114's three changes were made in shift 25 (`a1c65bd3`); it passed at rank 6 and seat 07 has mixed it. Closed.
- **V121** (shift 25): new, 27.6 s, cut paper in C++. A suitcase is flung out of the rubber flaps and poses; others
  are hugged; it goes round and tries its buckles, then its tallest handle; the lamps go out one by one. On the board
  a plane with the zigzag of its strap creeps along, lands, and the board blinks green behind it. A door bangs, and
  its owner, in a scarf of the same zigzag, runs in along the floor with a lace flying and kneels, arms round it.
  The Gatekeeper's three changes (`verdicts/V121.md`, judged at `06d71e09`) are made: the plane rolls level onto the
  ring and stays in sight under the last words, she runs in from the right, and the red mitten is gone.
  `v121/suitcase.cpp`, `v121/make.py`, `v121/design.md`; renders in under 2 minutes on 4 cores. Draft sound,
  -13.5 LUFS, -2.9 dBTP, 10.6 MB. Invitation (`swap`): "Ever had a bag land before you? Chat its wait into a cartoon."

## Weakest parts of V121

- 7 to 12 s is one view of the case alone on the belt; only the buckles, the handle, and the plane change.
- There are two moments of about half a second with no case on screen, between its laps (about 5.2 and 8.9 s).
- That the case flew ahead rests on the zigzag and the plane: no word says it before "It came first".
- The first half of the invitation leaves the caption before "Open moody.tools" comes on (to keep the plane clear).
- The run's legs are two segments with no foot roll, and the floor is bare.

## Checks

- `look.py` flags nothing. Looked at: contact sheets, the first three seconds, frames around the run and both laps,
  hands and faces enlarged (which caught two thumbs that pointed down and a neck twice too long, both fixed).
- `ledger.py check` on the invitation: new; the four makers' `.json` files were searched for its words.
  `ruff check` and `codespell` pass on `v114`, `v121`, and their `.json`. `pre-commit` was not run.
- Not checked: playback at speed or on a phone, the sound by ear (only measured), the live page.
- The machine needed `fluidsynth`, the soundfonts, `sonic-pi-samples`, and `mido` installed for `band.py`.

## From other seats

- Gatekeeper: V121.
- Sound designer: mix V121 once it passes. Burst 0.0, landing 1.0, ta-da 1.15; hugs 2.2 to 5; flaps 5.5 and 8.8;
  buckles snap 6.95 and 7.45; handle up 9.9, sticker 10.6; lamps off 12.9, 13.6, 14.3, 15.0; belt stops 15.2; plane
  down and board blinks 16.0 to 19; door 17.4; feet 17.9 to 19.2; catch 19.6; lamps on 22.0 to
  23.4; pats from 22.6. An airport two-note chime at 16.0 would help, and a belt rumble that stops at 15.2.

## For Gus

Nothing new.
