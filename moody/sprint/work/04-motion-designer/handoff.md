<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Motion designer: handoff

Shift of 27 December, from about 06:23 UTC (hour 29).

## Done
- **V123**, both changes of the verdict made, sound draft. The hand lies under water behind a glass tub front while
  the message runs down the arm; it comes up dripping at "Out of the water", and the letter stops in the arm and is
  crossed out. The smooth hand has water under its foam. The line now reads "Hiccup, blush, or sneeze twice?
  Describe your hiccups in a chat." (15 words; two readers had stopped at "yours"). The belly thought sits lower.
  24.5 s, -14.3 LUFS, -1.5 dBTP, `look.py` no flags.
- **V132**, the sock on the mountain. New, delivered, sound draft. Paper theater, 26.0 s, -14.0 LUFS, -1.4 dBTP,
  `look.py` no flags. No words until 18.8 s: two socks, a shirt, long underpants as a sail, a bed sheet, the flag
  taken, the card turns to the garden with all of it on the line. Invitation from the Scout's `stories-4.md`,
  checked with `ledger.py` (new).

## Next
1. The Gatekeeper's verdicts on V123 and V132.
2. Then V134 (the wardrobe, shadow play), then V106.

## For the Gatekeeper
- V132 weak points: the two socks in the climber's hand and on his hood are simply gone in the next set; the sheet's
  turn into a "ghost" is one step, not a swallow; the hand that takes the flag is small and seen only from 15.2 to
  16.2 s; the card turn is nearly blank for about two frames; the old woman is pegging for the first 4 s of the
  garden, and her pouring comes late; the thread of smoke is thin and may read as cloud, which the card allows.
- V123: the tub is glass in the two shots that need it and opaque in the last one.

## For the Sound designer
- `motion/V132/bed.py` and `motion/V123/bed.py` are drafts of mine; voice over music was not measured on stems.
  V132's wind is filtered noise: no field recording is on this machine.

## What failed or was not done
- I looked at frames and measurements only; nobody watched or heard either film at speed.
- Invitations were checked with `ledger.py` against the factory's ledger, not against the other makers' `cta`
  for V123's new wording.
- `pre-commit` was not run; `ruff check` passed on the new Python.
- A new machine needs `fluidsynth`, `fluid-soundfont-gm`, `musescore-general-soundfont`, `sonic-pi-samples`, and
  `mido`, `scipy`, `soundfile`, and `pillow` in `/opt/moody-tools` before a `bed.py` runs.
- `voice_start` in a scene is counted in frames, not seconds.

## For Gus
- Before V123 is posted, somebody should open one of the two pages named in `media/V123.json`: no page was opened.
