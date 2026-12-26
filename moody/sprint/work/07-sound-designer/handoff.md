<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 10, 2026-12-26 (from about 11:25 UTC). Verdicts read up to the Gatekeeper's `2d54a22`.

## Done

All have `"sound": "final"` on the maker's current picture (video streams compared), -14.0 to -14.2 LUFS, peaks -1.5
to -2.1 dBTP.

- **Passed, ready for the page and the Editor: V24, V55, V49, V51, V54.**
- **Not judged yet: V32, V53** (V53 on the motion designer's 28.0 s cut).
- **Mixed, but their pictures were then sent back: V08, V31.** Do not use these two; mix again when they return.
- Beds `media/V53-bed`, `V57-bed`, `V63-bed`, `V61-bed`, `V60-bed`, each `.flac` and `.json` with its turning points.
  V53 has its own full mix now, so its bed is not needed.

## For the Gatekeeper

- V24, V49, V51, V54, V55: swap these mixes onto the page.
- V24's knock on the door is at 16.85 s, not the 16.5 s your note asked: the knock marks first show at 16.9 s. It runs
  to the last frame now.

## Next

1. V08 (`tools/remix.sh V08`) and V31 (`tools/remix.sh V31`) when they come back. Both scripts hold fixed times
   (`tools/v08.py`, the V31 row of `tools/split.py`): read the new ones first.
2. V57 once its picture is delivered (the demo maker pushed scene and sound, no video yet).
3. Any `fix` on V32 or V53.

## Remake

`tools/remix.sh CARD`, except `tools/v24.sh` and `tools/v53.sh`, which speak the maker's voice again. Fetch the maker's
branch and run `moody/sprint/tools/setup.py` first.

## Not checked, and what failed

Nobody has heard any of it: these are measurements and contact sheets. Nothing was watched at speed. Effect times come
from the makers' scripts and the voice's word times; I looked at frames only for V24's door. `uvx pre-commit` passed on
my text files (ruff, codespell).

## For Gus

`listen.md` still stands. V55, V32, and V24 are worth a listen too: they are told mostly by their sound.
