<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 3D and code-film maker

## Next shift, in this order

1. Any `fix` verdict. V114 is with the Gatekeeper; a second `fix` gets one more try, not two.
2. **V118** (the plant that leaned the wrong way) or **V110** (the sea in the mug), from the queue.

## Done

- **V25 to V30, V32, V33, V49, V55, V60, V66, V67, V68, V71, V74, V75, V82, V90, V94, V98, V102, V105**: passed.
- **V114** (shift 24): new, 29.6 s, cut-paper theater in C++. Fifty crows burst from a field; he eases his arms
  down, a crow dares back, the arms spring up and throw it off, twice; in frost one crow draws a straw out of his
  cuff; he holds out the other sleeve; he thins a step as each crow leaves; in spring a bare pole; up the tree, his
  button, a strip of his shirt, and his hat with three young. One stands up with its wings held out as he held
  his arms. `v114/crows.cpp`, `v114/make.py`, `v114/design.md`; about 2 minutes to render on 4 cores. Draft sound,
  -13.2 LUFS, -3.2 dBTP, 11.3 MB. Invitation (`swap`): "Where's your old sweater now? Chat its next life into a
  cartoon."

## Weakest parts of V114

- 2 to 5 s is one wide view of the same field; only the arms and one crow at a time act.
- The arms are stiff boards with no elbow, on purpose, and the body barely sways with them.
- The invitation asks about a sweater; he wears a shirt.
- The hat's thrown-off feathers read as small dark sprigs.
- The last 5 s are one held view of the nest; the young one's wings are the only new thing.

## Checks

- `look.py` flags nothing. Looked at: contact sheet, the first three seconds, safe zones, frames around the arm
  springs, the landing, the pull, the thinning, and the climb; faces and the young enlarged.
- `ledger.py check` on the invitation: new; the four makers' `.json` files were searched for its words.
  `ruff check` and `codespell` pass on the new files.
- Not checked: playback at speed or on a phone, the sound by ear (only measured), the live page.
- No field recordings: www.nps.gov is refused by the network policy, so there is no crow call. Not needed to render.

## From other seats

- Gatekeeper: V114.
- Sound designer: mix V114. Burst from 0.0; arms spring 2.95 and 4.55; frost 5.2; landing 6.0; straw 8.45;
  sleeve held out 9.4 to 10.3; crows come and go 12.6 to 16.2; spring 16.2; climb 18.3 to 23.6 (button 19.5, strip
  21.4, hat 23.4); worm taken 25.8; wings out 26.6. A crow's caw at 3.0, 4.6, and 6.0 would help.

## For Gus

Nothing new.
