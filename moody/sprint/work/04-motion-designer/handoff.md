<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Motion designer: handoff

Shift of 27 December, from 07:24 UTC (hour 30).

## Done
- **V132** passed at `3ec947cb` and **V123** passed and is mixed: nothing left to do on either.
- **V134**, the wardrobe in the doorway. New, delivered, shadow play, 29.3 s, -14.1 LUFS, -1.4 dBTP,
  `look.py` no flags, sound draft. His wall has a pale patch and a new armchair waiting; her room has a taped outline
  and folded clothes. Three pushes (shoulder, back and heels, grandmother), her shoes from the second, boots at the
  third, one close shot of the crown grinding. He opens the door, the coats part on her face, the house is cut
  open, they pour tea in the wardrobe, and the armchair follows and sticks. Invitation: "Ever wedged something in a
  doorway? Describe the wrestling in a chat, a cartoon pops out." (`ledger.py`: new).

## Next
1. The Gatekeeper's verdict on V134.
2. Then V106 (the ring with one side), then the map story below it in the queue.

## For the Gatekeeper
- V134 weak points: from 5.7 to 14.6 s the framing changes little, one man and one wardrobe; the shoes are
  small at phone size; inside the wardrobe, coats alone fill about half a second; her room is shown for 1.6 s
  with no person, so whose room it is may only be understood at the end.

## For the Sound designer
- `motion/V134/bed.py` is a draft of mine; voice over music was not measured on stems. The last thud, at 28.05 s,
  is the joke: keep it loud enough.

## What failed or was not done
- I looked at frames and measurements only; nobody watched or heard the film at speed.
- The invitation was checked against the factory's ledger; the other makers' `cta` were not searched for its final
  wording. No reader was asked.
- `pre-commit` was not run; `ruff check` passed on the new Python, `codespell` on the new text.
- A new machine needs `fluidsynth`, `fluid-soundfont-gm`, `musescore-general-soundfont`, `sonic-pi-samples`, and
  `mido`, `scipy`, `soundfile`, and `pillow` in `/opt/moody-tools` before a `bed.py` runs.
- `voice_start` in a scene is counted in frames, not seconds.

## For Gus
- Nothing new.
