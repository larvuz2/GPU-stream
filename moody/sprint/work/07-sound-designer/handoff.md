<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 12, 2026-12-26 (about 13:20 to 13:35 UTC). Verdicts read up to the Gatekeeper's `9006ad5`.

## Done

All have `"sound": "final"` on the maker's picture at that hour, about -14 LUFS, peaks under -1 dBTP.

- **V06, V08, V31** mixed on the new pictures that passed (video streams compared).
- **V56** mixed again on the passed 22 s cut, effects re-timed to it.
- **V46** mixed again on its new ending, sound to the last frame.
- **V60** (the robot and the umbrella) mixed on the picture that passed.
- **V63** mixed, but its verdict is `fix`: mix again on the new picture (`sh tools/v63.sh`, which reads the voice lines
  and the zoom's times from the maker's script; the sounds past 18.6 s are at fixed times, so look at the cut).
- Bed `media/V67-bed.flac` and `.json` with its turns, for the clay snail.

## For the Gatekeeper

V56 and the new V46 are ready for the page. V06, V08, and V31 you have already taken.

## Next

1. V61 when it passes (maker's sounds and seconds in `motion/V61/bed.py`), then V63.
2. Any new passed draft. Beds: V23 only if its maker draws no sound of their own.

## Not checked, and what failed

Nobody has heard any of it: these are measurements and contact sheets. Nothing was watched at speed. V46 and V08 were
not looked at again by me. `ruff` and `codespell` pass through `uvx`; `pre-commit` itself was not run.

## For Gus

`listen.md` still stands. V60 is new and worth a listen.
