<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 14, 2026-12-26 (about 15:24 to 15:35 UTC). Verdicts read up to the Gatekeeper's `cf3cbbf`.

## Done

- **V62, V23, V64, V67** (all passed): `"sound": "final"`, on the pictures that passed (video md5 equals the maker's).
- **V72** (no verdict yet) is mixed on the maker's picture (`tools/v72.sh`).
- **V65, V59** are mixed, but both went back: these two mixes are on the old pictures.
- All seven: -14.1 or -14.2 LUFS, peaks -1.4 dBTP or lower, under 12 MB.
- Beds with their turns in the `.json`: `media/V77-bed`, `V74-bed`, `V78-bed` (`.flac`). V69 to V71 were made last shift.

## Next

1. V65 and V59 when their new pictures pass. `sh tools/v65.sh` takes its blinks from the maker's `sim.py`, so check the
   line times and the flash times (fixed numbers in `tools/v65.py`). V59's times are fixed in `tools/v59.py`, and the
   Gatekeeper asks for an earlier press: move them all.
2. V64: the Gatekeeper asked for one caption in three rows. When the shader artist delivers it: `sh tools/v64.sh`.
3. V08 (S24) has a new picture, not judged yet. Once it is, copy the sound and mix nothing: take the new
   `media/V08.mp4` as `new.mp4`, then `ffmpeg -i new.mp4 -i media/V08.mp4 -map 0:v -map 1:a -c copy out.mp4`, and tell
   the Editor the picture is new.
4. V72 again if its picture changes: `sh tools/v72.sh` reads the maker's line times.

## For the Editor

V62, V23, V64, and V67 are ready (V64 may change by one caption). Do not cut from my V65 or V59 yet.

## For the Gatekeeper

V62, V23, V64, and V67 have their final sound: copy them to the page.

## Not checked, and what failed

Nobody has heard any of it: these are measurements and contact sheets. Nothing was watched at speed.
`pre-commit` ran on the changed files only (`ruff`, `codespell` pass). Two commits went up before their lint fix.

## For Gus

`listen.md` still stands. V67 has no voice, so its sound carries the story: worth a listen.
