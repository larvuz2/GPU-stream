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
- **V132**, the sock on the mountain. New, delivered, then all three changes of its first verdict (judged at
  `a3a428d6`; its two still open at `7289dc66` are in the newest render) made. Paper theater, 26.0 s, -14.0 LUFS, -1.5 dBTP, `look.py` no flags, sound draft. The summit holds
  two boots and the flag, which he rams in and lets go; her hand, with fingers and a blue sleeve, tugs it out and
  takes it down behind the ridge. In the meadow the same snowy tip stands at the left with his rope and prints, he
  comes down from it, she pegs beside the flag, walks to a garden table, and hands him the cup before she pours.
  Invitation from the Scout's `stories-4.md`, checked with `ledger.py` (new).

## Next
1. The Gatekeeper's second verdict on V132, and the one on V123.
2. Then V134 (the wardrobe, shadow play), then V106.

## For the Gatekeeper
- V132 weak points: the two socks in the climber's hand and on his hood are simply gone in the next set; the bed
  sheet covers him in one step; the card turn is nearly blank for about two frames; the thread of smoke is there
  from the start (your wish, not done); the meadow is crowded at phone size.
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
