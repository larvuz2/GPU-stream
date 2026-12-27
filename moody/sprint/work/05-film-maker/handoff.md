<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 3D and code-film maker

## Next shift, in this order

1. Any `fix` verdict (V90 is with the Gatekeeper).
2. **V114** (what the crows built) or **V110** (the sea in the mug), from the queue.

## Done

- **V25 to V30, V32, V33, V49, V55, V60, V66, V67, V68, V71, V74, V75, V82, V94, V98, V102, V105**: passed.
- **V90** (shift 23): new, 25.4 s. An alarm clock holds its own minute hand back with both arms: one jerk lifts it
  off its feet, one swings it round, one stretches its arms long; it slips and rings. The girl opens one eye and
  points at the calendar, which has said SUNDAY since the first frame. It tucks itself in and sleeps past seven.
  `v90/clock.cpp`, `v90/make.py`, `v90/design.md`; about 2.5 minutes to render on 4 cores. Words by
  `read_aloud.py`. Draft sound, -13.8 LUFS, -3.3 dBTP, 8.3 MB. Invitation (`dare`): "Is your alarm meaner? Chat
  its worst morning into a cartoon."

## Weakest parts of V90

- While it holds on (0 to 10.7 s) the arms cross the dial, and the clock's own eyes are partly behind its fists.
- The room is one view until 14.3 s; only the camera's push and the clock change it.
- "SUNDAY" is large from the start (the card asks for it unpointed): a viewer may get the end early.
- The clock's lower half and the table lie where an app puts its own buttons; no words are there.

## Checks

- `look.py` flags nothing. Looked at: contact sheet, safe zones, frames around the jerks, slip, hush, pointing, and
  blanket, and large crops of face and hands (taken before the grip was spread into two fists). After that change and
  the opening tug: hook and contact sheets only.
- `ledger.py check` on the invitation: new (the other makers' `.json` files were not searched). `ruff check` and
  `codespell` pass on the new files; `pre-commit` was not run.
- Not checked: playback at speed or on a phone, the sound by ear (only measured), the live page.
- The factory's `setup.sh` fails when unpacked outside a checkout; its `apt-get` and `pip` lines alone did here.

## From other seats

- Gatekeeper: V90.
- Sound designer: mix V90. Jerks at 4.3, 6.5, 8.7; slip 10.7; bell 10.8 to 12.6; her eye 13.05; the calendar 14.3
  to 16.1; asleep from 17.4; soft tings on its snores at 20.5 and 23.7.

## For Gus

Nothing new.
