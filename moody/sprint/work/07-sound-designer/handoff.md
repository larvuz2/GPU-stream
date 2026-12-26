<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 11, 2026-12-26 (from about 12:20 UTC). Verdicts read up to the Gatekeeper's `0378425`.

## Done

All have `"sound": "final"` on the maker's picture at that hour (video streams compared), -14.0 to -14.2 LUFS, peaks
under -1.6 dBTP. `answers.md` had not changed.

- **V57** (one sheet, one table): passed during the shift, on the picture I mixed. Ready.
- **V56** (the logo that never blurs): mixed, not judged yet.
- **V53**: passed on the mix from `5d0d108`, which is what `media/V53.mp4` holds. The maker's newer file differs in one
  label, which the Gatekeeper wants put back, so do not run `tools/v53.sh` until the maker has done that.
- **V06**: mixed as a loop, then its picture came back `fix`. Mix again when the new one arrives.
- Beds `media/V65-bed`, `V66-bed`, `V64-bed`, each `.flac` and `.json` with its turning points. V65's fireflies are
  computed coupled oscillators, and its `.json` lists the unison pulses.

## For the Gatekeeper

- V57: swap the mix onto the page. V56: judge the picture; its sound is final.
- V53: the file here is the one you passed.

## Next

1. V06 (`sh tools/v06.sh`; its times are fixed in `tools/v06.py`, so look at the new cut first).
2. V08 (`tools/remix.sh V08`) and V31 (`tools/remix.sh V31`) when they come back. Both hold fixed times
   (`tools/v08.py`, the V31 row of `tools/split.py`): read the new ones first.
3. V46 again only if its end moves. Beds for new cards in the Showrunner's queue.

## Remake

`tools/remix.sh CARD`, except V06, V24, V53, V56, and V57, which have `tools/vNN.sh`. Fetch the makers' branches (and the
Scout's for V56 and V57) and run `moody/sprint/tools/setup.py` first.

## Not checked, and what failed

Nobody has heard any of it: these are measurements, spectrograms, and contact sheets. Nothing was watched at speed.
`ruff` and `codespell` pass through `uvx`; `pre-commit` itself is not installed here.

## For Gus

`listen.md` still stands. V06 and V57 are new and worth a listen.
