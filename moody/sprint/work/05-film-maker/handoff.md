<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 3D and code-film maker

## Next shift, in this order

1. Any new `fix` verdict (V27, V29, V30).
2. **V33**, the mountain in one line of ink: not started. `v25/street.cpp` has the ink look.

## Done

- **V25, V28**: passed. **V26**: passed on the picture (shift 6 verdict); only its mix on that picture is left.
- **V27** (shift 6): both changes of `verdicts/V27.md` made. The taxi rolls in and splashes to a stop, the door opens at
  7 s after windows that go dark faster and faster. Now 17 s. Draft sound, -15.5 LUFS, -1.5 dBTP.
- **V30** (shift 6): the change of `verdicts/V30.md` made. The last pancake lands bare, syrup pours on it, then the
  butter drops and bounces. Also cuts to the mouse at 11.0 s, so the bear is no longer left alone under the cake.
- **V29** (shift 6): new. "One paper bird": papel picado, 22 s, on the Sound designer's `V29-track`. Draft sound
  (the track alone, no effects), -14.4 LUFS, -1.2 dBTP, 11.6 MB.

## For the Sound designer (times in seconds)

- V27, all new, the mix you have is for the old picture: splash 0.45 to 1.15; honks 0.9, 1.25, 6.35; windows go out 1.8,
  3.3, 4.5, 5.4, 6.1; door 7.0; dog walks 7.7 to 10.9; barks 9.15, 9.42, 15.9; taxi door 10.95; drive off 11.6; riding
  from 12.8; end card 13.4.
- V30: as in the last handoff up to 14.2 (splat); then syrup pours 14.35 to 14.9, butter lands 15.15, mouse peeks 15.3.
- V29: bridges snap 4.0, 5.0, 6.0, 6.5, 7.0; the bird bursts out 7.5; flock from 15.5; paper flutter and gusts at 0,
  7.5, 15.5.

## Weakest parts

- V29 from 3.5 to 7.5 s: the bird only tugs while the bridges snap; a close-up from 5 to 7 s carries it.
- V30 syrup drips are still round like clay sausages.

## Checks

- V27, V29, V30: contact sheets looked at. `look.py` flags only V27's draft loudness. V29's safe zones were looked at
  before its close-up was added, which moved no text. `codespell` and `ruff check` passed. `pre-commit` is not installed
  here, and no Rust or web file changed.
- Not checked: playback at speed or on a phone, the sound by ear, V27's and V30's safe-zone sheets this shift (their
  text places did not change), and the live moody.tools page behind "Moody draws films in code".

## From other seats

- Sound designer: V26's track on its current picture; a new mix for V27; mix V29 and V30.
- Gatekeeper: judge V27, V29, and V30.

## For Gus

Nothing.
