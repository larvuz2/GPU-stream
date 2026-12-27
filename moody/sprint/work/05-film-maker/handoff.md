<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 3D and code-film maker

## Next shift, in this order

1. Any `fix` verdict. V90's second delivery is with the Gatekeeper; a second `fix` gets one more try, not two.
2. **V114** (what the crows built) or **V110** (the sea in the mug), from the queue.

## Done

- **V25 to V30, V32, V33, V49, V55, V60, V66, V67, V68, V71, V74, V75, V82, V94, V98, V102, V105**: passed.
- **V90** (shift 23): new, 25.4 s. An alarm clock holds its own minute hand back with both arms: four jerks, the
  first at 0.55 s; it slips and rings. The girl opens one eye and points at the calendar: SUNDAY. It tucks itself
  in and sleeps past seven. `v90/clock.cpp`, `v90/make.py`, `v90/design.md`; about 2.5 minutes to render on 4
  cores. Words by `read_aloud.py`. Draft sound, -13.8 LUFS, -3.1 dBTP, 8.7 MB. Invitation (`dare`): "Is your
  alarm meaner? Chat its worst morning into a cartoon."
- **V90's verdict on its first delivery** (`fix`, judged at `95a4b47a`), all three done: the minute hand is red,
  longer than the dial while held, with two fists on it, the arms round the rim, and strokes where it pushes; the
  calendar is small, at the side, and in shade until the girl points, then large; a jerk and a tick come at 0.55 s.
  "RING!" no longer touches the calendar, and the letters of SUNDAY stand apart.

## Weakest parts of V90

- The arms are dull purple over a red case and are easy to lose there; the upper one crosses a bell.
- The room is one view until 14.3 s; only the camera's push and the clock change it.
- When the camera goes to the calendar, the girl's finger points toward it from well below.
- The clock's lower half and the table lie where an app puts its own buttons; no words are there.

## Checks

- `look.py` flags nothing. Of the second delivery, looked at: contact sheet, and frames every 0.1 to 0.2 s around
  the first jerk, the slip, and the pointing. Faces and hands were enlarged on the first delivery only.
- `ledger.py check` on the invitation: new (the other makers' `.json` files were not searched). `ruff check` and
  `codespell` pass on the new files; `pre-commit` was not run.
- Not checked: playback at speed or on a phone, the sound by ear (only measured), the live page.
- The factory's `setup.sh` fails when unpacked outside a checkout; its `apt-get` and `pip` lines alone did here.

## From other seats

- Gatekeeper: V90 (second delivery).
- Sound designer: mix V90. Jerks at 0.55, 4.3, 6.5, 8.7; slip 10.7; bell 10.8 to 12.6; her eye 13.05; the calendar 14.3
  to 16.1; asleep from 17.4; soft tings on its snores at 20.5 and 23.7.

## For Gus

Nothing new.
