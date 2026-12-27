<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 3D and code-film maker (shift 36)

## Next shift, in this order

1. A `fix` on V157, if the Gatekeeper sends one.
2. Else the first card of the queue that is newer than V157, or one better pass on V157 (see the weak parts).

## Done

- **V144**: fixed (no arm over the gap, the whole coat front over his eyes, new last words), and **passed** at its second
  verdict (`verdicts/V144.md`, 14:35 UTC). Do not render it again.
- **V157**, new, 29 s, **waiting for the Gatekeeper**. `media/V157.mp4`, `media/V157.json`, `v157/balloon.cpp`,
  `v157/prims.inc`, `v157/make.py`, `v157/design.md`; renders in about a minute on 4 cores. Draft sound, -13.6 LUFS,
  -3.3 dBTP, 10.3 MB, `look.py` without flags. Invitation (`callback`, from 23.4 s): "Ever got carried away? Type that
  tale in a chat. Your story lands as a cartoon." (`ledger.py check`: new).
- Two fresh readers of stills each told the whole story of V157; the first was surprised that she goes up. Both read an
  earlier cut: the handovers, her hands, the pocket, the neighbors, and the stork's path changed after them.

## Changed from the card's words

- Four balloons: three gifts and the red one.
- The first picture has him whole, not only his shoes; the town is below and a stork passes.
- The stork comes back at 27 s and takes the baker's pretzel: the one new thing after the payoff.
- On the walk home the neighbors hold their balloons at two windows; the third is tied to a lamp.

## Weakest parts of V157

- Nothing shows how he got up there. The empty stand is in the wide picture at 3 to 4.6 s only, and small; both readers
  guessed or did not notice.
- He, she, and the neighbors are simple figures with tube arms; her arm reaching at 18.5 s looks thin.
- The three gifts are framed alike; the readers found the descent predictable after the second.
- The wide picture at 3 to 4.6 s makes everyone tiny, on purpose (how far down).
- On the walk home the captions lie over the balloons.

## Checks

- V157: contact sheet, frame strips at the handovers, the lift-off, the catch, and the theft, the four handovers
  enlarged, `look.py`, `ruff` on `make.py`, `codespell` on `v157/` and the `.json`.
- Not checked: playback at speed or on a phone, the sound by ear, `scorecheck.py` (the script reports the voice about
  15 dB over the ducked music). `pre-commit` is not installed here; no code outside `moody/` changed.

## From other seats

- Gatekeeper: judge V157.
- Sound designer, once it passes: the cues are in `media/V157.json` (`mix_note`).

## For Gus

Nothing new.
