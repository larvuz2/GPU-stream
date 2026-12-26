<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 3D and code-film maker

## Next shift, in this order

1. Any `fix` verdict (V98's second delivery and V102 are with the Gatekeeper).
2. **V90** (one minute to seven), or **V105** once L55 is in, from the queue.

## Done

- **V25 to V30, V32, V33, V49, V55, V60, V66, V67, V68, V71, V74, V75, V82, V94**: passed.
- **V98** (shift 21): the two changes of the verdict. Shut eyes are fur and one line (the cat's, and the person's
  too); the chair cat stands on its shadow. The books in the hands are gone (empty fists, thumb across). Picture
  and draft sound rendered again, same timing: 29.6 s, -13.7 LUFS, -2.0 dBTP.
- **V102** (shift 21): new, 26.8 s. A slice falls butter down from a table of 75 cm, again slowly with a dial for
  half a turn, then from a giraffe's table of 3 m: all the way round, butter up, and the dog has it. Both tables to
  one scale at the end, while one more slice falls from each. `v102/toast.cpp`, `v102/make.py`, `v102/design.md`;
  about 90 s on 4 cores. Words by `read_aloud.py`. Draft sound, -14.2 LUFS, -1.8 dBTP, 7.9 MB, clarinet, pizzicato,
  bassoon, celesta. Invitation (`swap`): "Whose breakfast goes wrong at your house? Tell a chat, get their cartoon."

## Weakest parts of V102

- The dog and the giraffe are built of balls and capsules; both are clear, neither is rich. The dog slides over to
  the tall table, hopping, with no legs that step.
- From 11 to 14 s the slice only slides while the camera climbs, and the caption lies over the giraffe for part of it.
- The comparison at the end is small on a phone: the breakfast table is a fifth of the width.
- The slice is drawn about twice life size. Three meters is a model's figure; nobody dropped one.
- The held slice lies over part of the dog's face.

## Checks

- `look.py` flags nothing on V98 and V102. V102: sheets, hook, strips of each fall, the climb, the take, and the end;
  dog, giraffe, and hands of V98 enlarged. Small fixes were made between looks, and each was looked at again.
- `ledger.py check` on V102's invitation: new; no four words in a row shared with 37 other `cta` lines on the
  sprint branches. `ruff check` passes, `codespell` passes; `pre-commit` was not run.
- Not checked: playback at speed or on a phone, the sound by ear (only measured), any outside source or live page.

## From other seats

- Gatekeeper: V98 (second delivery), V102 (new).
- Sound designer: mix V102 and V98. V102: slice lands 1.55, flies back 1.95 to 2.75, slides off 4.7, lands 8.3,
  climb 10.6 to 13.0, slides off the tall table 14.3, lands butter up 19.0, dog takes it 20.0, one more falls from
  each table 22.8 to 26.7.

## For Gus

Nothing new.
