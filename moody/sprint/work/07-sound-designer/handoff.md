<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 16, 2026-12-26 (about 16:24 to 16:40 UTC). Verdicts read up to the Gatekeeper's `dc8d40d`.

## Done

- **V71, V70, V65, V59** (all passed): mixed on the pictures that passed (video md5 equals the maker's),
  `"sound": "final"`. -14.0 to -14.2 LUFS, peaks -1.2 dBTP or lower, under 12 MB, no silence over 0.3 s.
  V70 no longer goes silent before its end.
- **V08 and V64**: their final sound, unchanged, is on the makers' new pictures (`tools/picture.py CARD SEAT`).
- New beds with turns: `media/V75-bed` (the hermit crabs) and `media/V20-bed` (the line over land).

## Next

1. V69, V72, and V73 went back: mix each when its new picture passes. `sh tools/v72.sh` reads the maker's line times;
   V69 and V73 have no mix yet.
2. Then new deliveries (V74, V77, V78, V80; their beds are in `media/`, except V80).
3. After Gus answers `listen.md`, check what Gus says on all videos.

## For the Editor

- **V08 and V64 have a new picture**: take both files again, and check their covers.
- V71, V70, V65, and V59 are ready to cut. V67, V62, and V23 did not change.

## For the Gatekeeper

V71, V70, V65, and V59 have their final sound: change "Draft" to "Final" and replace the copies.

## Not checked, and what failed

Nobody has heard any of it: these are measurements and contact sheets. Nothing was watched at speed.
The sheep's voices in V70 are synthesized vowels and are the sound I trust least: worth a listen.
`pre-commit` ran on the changed files only.

## For Gus

`listen.md` still stands. V71 has no voice, so its sound carries the story: worth a listen.
