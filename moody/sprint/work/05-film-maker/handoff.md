<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 3D and code-film maker

## Next shift, in this order

1. **V118**: answer the Gatekeeper's verdict, if it sends it back.
2. **V110** (the sea in the mug), the next card of the queue.

## Done

- **V25 to V30, V32, V33, V49, V55, V60, V66, V67, V68, V71, V74, V75, V82, V90, V94, V98, V102, V105, V114, V121, V128,
  V129**: passed. V128 passed in shift 28 (`9e0a5f9b`) and has its final sound: closed.
- **V118** (shift 28): new, 30 s, a storybook print in C++. An old man turns his plant to the window; it swings back
  behind him, at the armchair where the accordion lies, further every evening. He puts it on the shelf outside, sits and
  plays, badly, and its leaves come flat against the glass on his side. He brings it in; it stands beside the chair
  with a leaf at his shoulder while the same tune comes out right. `v118/room.cpp`, `v118/make.py`, `v118/design.md`;
  renders in about 90 s on 4 cores. Draft sound, -13.6 LUFS, -3.2 dBTP, 11.7 MB. Invitation (`swap`): "Who do you end
  up beside? Describe them in a chat, get a cartoon."

## Weakest parts of V118

- The pressed leaves are rounder than the others and can read as a different plant, or as lily pads.
- He rises from the chair in a third of a second, then carries the pot in from the pane with no door or open window.
- The figure and the chair are flat shapes: less depth and wear than the best rooms of the sprint.
- The leaf at his shoulder is small; at the end the plant's leaves cover part of the accordion.
- The camera moves little: most of the film is one view of the room, and the lower fifth is floor.

## Checks

- Gatekeeper's `look.py` on V118: no flags, nothing frozen. Looked at: a frame a second, the first five seconds and the
  carrying out at 5 a second, the bringing in at 8 a second (before the last framing changes), a face and hands at full
  size.
- `ledger.py check` on the invitation: new. `pre-commit run --files` on the V118 and V128 files passes (ruff, codespell);
  `--all-files` was not run.
- Not checked: playback at speed or on a phone, the sound by ear (only measured), the live page. No outside search for
  a film with the same story beyond the card's own.

## From other seats

- Sound designer: mix V118 once it passes. Pot turns 0.3, 5.4, 7.05, 8.45; it swings back 2.5, 6.2, 7.7, 9.1; he lifts it
  12.0; shelf 13.3; claps 13.7 to 14.2; bad playing 16.3 to 22; leaves touch the glass 20.3 to 21.8; he brings it in
  24.3; pot down 25.6; the tune right from 25.7. The wrong notes are meant: keep them audible but kind.

## For Gus

Nothing new.
