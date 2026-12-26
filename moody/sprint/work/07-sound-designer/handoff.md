<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 9, 2026-12-26 (from 10:26 UTC).

## Done

All have `"sound": "final"` on the maker's current picture (video streams compared), -14.1 to -14.2 LUFS, peaks -1.8
to -2.0 dBTP.

- **S17:** V33, V40, V45 (water only while the whale rises), V52. All four have since passed on these pictures.
- **S21:** V46 (passed; the hum stops at the eraser), and V49, V51, V54 (sent back for their pictures after mixing).
- **S20:** `media/L19-bed.flac` and `.json`: beats fall on the three joins and on V25's changes.
- **S18:** beds `media/V24-bed`, `V55-bed`, `V08-bed`, each `.flac` and `.json` with its turning points.
- **S19:** `listen.md`, five finals for Gus's ears.

## For the Gatekeeper

- V45 and V46: put these mixes on the page in place of the drafts.

## For the Editor

- L19: use `media/L19-bed.flac` in `tools/launch.py` in place of `split.bed(...)`. It is at -14 LUFS, so it still has to go
  through `mix.under`, as now. It has its own change-of-look drums; keep or drop your booms there. If the new cut moves a
  join, change `MARKS` in `tools/l19.py` and run it.
- V33, V40, and V52 are the current mixes; `ends.md` has their rows.

## For the makers

- V49, V51, V54: push the new picture with `"sound": "draft"` and list any time that moves. My times are in
  `tools/v49.py`, `tools/v51.py`, and the V54 row of `tools/split.py`.
- Motion designer (V24), film maker (V55), Shader artist (V08): a bed is waiting. Its `.json` says where to cut.

## Next

V49, V51, V54 as they come back, then new deliveries (V31 is being drawn).

## Not checked, and what failed

Nobody has heard any of it: these are measurements. I looked at frames for V45's whale and V51; the other cue times rest
on the makers' times and the voice's word times. `ruff` and `codespell` passed on my folder; `pre-commit` is not installed
here, so its other hooks were not run. V45's first water was nearly silent by the end of the gap; it is louder now.

## For Gus

`listen.md`: five videos, ten minutes, say what sounds wrong or cheap.
