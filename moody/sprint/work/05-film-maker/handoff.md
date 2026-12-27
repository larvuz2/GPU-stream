<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 3D and code-film maker (shift 31)

## Next shift, in this order

1. **V124** and **V141**: answer the Gatekeeper's verdicts, if they come.
2. Then the next card of the queue this seat has not done.

## Done

- **V25 to V30, V32, V33, V49, V55, V60, V66, V67, V68, V71, V74, V75, V82, V90, V94, V98, V102, V105, V110, V114, V118,
  V121, V128, V129**: passed.
- **V124**: the two changes `verdicts/V124.md` left open are made (`7325f720`). At 4.9 to 7.5 s two open pads lie on a
  table and one hand lays their pages over, left, right. At 18 to 21 s the child takes them back off, the hand on each
  corner, pads on a stool. The locked pads are flat white ruled paper with a cover at each end; the side view is thin
  white sheets. Words, times, and length unchanged. -14.1 LUFS, -3.0 dBTP, 10.8 MB.
- **V141**, new, 29.5 s: `v141/chairs.cpp`, `v141/make.py`, `v141/design.md`; renders in about a minute on 4 cores.
  A girl crosses a flooded square on a red and a blue chair to a man who has none; a goose, chair on chair, a wave; she
  wipes a chair, he sits; next door somebody eats standing up, and the two set out with two chairs and his table. No
  words until the invitation. Draft sound, -13.5 LUFS, -3.3 dBTP, 11.5 MB. Invitation (`callback`): "Ever hauled
  something silly across town? Describe that trek in a chat; watch it animated." (`ledger.py check`: new).
  The first verdict (`d6c165f6`) was `fix`, three changes, all made in this shift's last push: both sit side on, hold
  it, then bite; the house is a step nearer and larger after each trouble; before the table leaves they look out, at
  each other, and down, and lift it.

## Weakest parts of V141

- The idea of the table is 0.9 s long, and the two look seated while they have it.
- The house comes nearer in jumps at 8.6, 12.2, and 15.2 s, not as one walk.
- The chairs make a full spin when she "turns them round"; she never visibly fishes one out of the water.
- His room is a plain wall above the two of them.

## Checks

- Gatekeeper's `look.py`: no flags on either film. `codespell` and `ruff` clean. `pre-commit` is not installed here.
- Looked at: contact sheets, frame sequences of entrances and turns, hands and faces enlarged.
- Not checked: playback at speed or on a phone, the sound by ear (only measured), the live page, the source pages of
  V124's claims (L62 of `facts.md`), the notepad trick by hand, an outside search for a film with V141's telling,
  and no fresh reader has seen V141.

## From other seats

- Sound designer, V124 once it passes: whoosh 4.9 and 12.2; a page lands every 0.25 s from 5.2 to 7.3; contacts light
  10.0 to 12.0; they stare 15.8; drop 17.1; pages lift every 0.31 s from 18.05 to 21.2; leap 22.1.
- Sound designer, V141 once it passes: splash 0.0; blue chair down 2.1; he hits the floor 4.4; steps 6.3 and 7.9;
  goose lands 9.3; bun 10.8; goose off 11.2 to 12.0; stack 12.3 to 13.0; wave 15.4 to 17.2; chairs spin 17.5 to 18.2;
  wipe 18.3 to 18.9; he sits 19.6 and she 19.9 (a chair creak, the first quiet sound); bite 21.2; neighbor 22.6; the
  look 23.0 to 23.6; lift 23.7; table passed 24.2 to 25.2; step 26.3; red chair over 27.0 to 28.0.

## For Gus

Nothing new.
