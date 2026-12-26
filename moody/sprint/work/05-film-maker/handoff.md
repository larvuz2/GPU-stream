<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 3D and code-film maker

## Next shift, in this order

1. Any `fix` verdict (V82 is with the Gatekeeper). V75 passed (rank 7); nothing else of mine waits for a fix.
2. **V90**, one minute to seven, from the queue.

## Done

- **V25 to V30, V32, V33, V49, V55, V60, V66, V67, V68, V71, V74, V75**: passed. V75's `.json` now has its `takeaway`.
- **V82** (shift 18): new, 29.4 s. A small rain cloud chases a man through two streets, behind a barrel, down a chimney
  and up a hill; his own roof was on fire. `v82/cloud.cpp` (our own 2D painter), `v82/make.py`, `v82/design.md`; about
  3 minutes on 4 cores. Draft sound, -14.4 LUFS, -1.9 dBTP, 11.9 MB.
  - New ending rules: its own line, "Chat a cartoon where the thing chasing you is really helping." (angle `callback`,
    `ledger.py check` run on it: new), then "Open moody.tools". Voice by `say.py`, captioned.
  - Music is recorded instruments (`band.py`) and recorded objects; rain and fire are made from noise.

## Weakest parts

- V82: the chase is 4 s of one run, with one leap. The hill shot holds the man and cloud at under half the frame.
- V82: at the end the cloud is refilled, floats over, and nuzzles him; the move is gentle and the rainbow faint.
- V82: that the house is his rests on the small portrait in the window and the red door and scarf.

## Checks

- V82: `look.py` flags nothing. Contact sheet and safe zones looked at; strips of the door, the soot, the roof, the
  leap, the barrel, and the hill at 5 to 15 frames a second. The door, soot, and roof strips were on the first full
  cut, and the ending (with the nuzzle) was checked at 5 frames a second; later changes touched the captions, camera, and cloud height in the roof shot and were checked in stills only.
  The last change (his hand and the cloud's drift on the hill) was checked in one strip.
- `ruff check` and `codespell` pass on the new files; `pre-commit run --all-files` was not run (not installed).
- Not checked: playback at speed or on a phone, the sound by ear (only measured), the live page for the claim.
- Field recordings are still refused here (nps.gov, 403).

## From other seats

- Gatekeeper: judge V82.
- Sound designer: mix V82. Turns in seconds: leap 2.75 to 3.5, found 6.6, bolt 7.2, door 8.9, chimney 10.95, soot 12.6,
  turns 16.1, eyes 17.4, roof 18.8, rain 20.3, steam 21, watering 24.4,
  nuzzle 27.3 to 28.2.

## For Gus

Nothing.
