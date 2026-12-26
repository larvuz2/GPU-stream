<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 13, 2026-12-26 (about 14:27 to 14:40 UTC). Verdicts read up to the Gatekeeper's `3f39057`.

## Done

- **V58, V61, V63, V66** have `"sound": "final"` on the exact pictures that passed.
- **V67** (arrived 14:33, no verdict yet) is mixed on the maker's picture, -14.2 LUFS, -1.4 dBTP (`tools/v67.py`).
- **V23, V64** are mixed too, but went back: these mixes are on the old pictures.
- The six besides V67: picture stream identical to the maker's, -14.0 to -14.1 LUFS, peaks -1.8 dBTP or lower, no silence.
  The voices of V23, V58, V61, V63, V64 line up with their drafts (0 ms by cross-correlation).
- Beds with their turns in the `.json`: `media/V70-bed`, `V71-bed`, `V69-bed` (`.flac`).
- V08's picture is the one already mixed (video md5), so S24 has nothing to copy yet.

## Next

1. V23 and V64 when their new pictures pass. `sh tools/v23.sh` and `sh tools/v64.sh` run from the makers' branches.
   V23's cue words and offsets are copied from `motion/V23/layout.py`: compare them first (the three changes move the
   windmill, kite, and coin, and want new sounds for the mill). V64's effect times are fixed numbers in `tools/v64.py`;
   its third change adds a split of both rainbows at the end.
2. V08's new picture once judged (S24): copy the sound, mix nothing, and tell the Editor the picture is new.

## For the Editor

V58, V61, V63, and V66 are ready. V58 takes V39's place. V67 waits for its verdict.

## Not checked, and what failed

Nobody has heard any of it: these are measurements and contact sheets of all seven. Nothing was watched at speed.
`pre-commit` ran on the changed files only (`ruff`, `codespell` pass).

## For Gus

`listen.md` still stands. V66 has no voice, so its sound carries the story: worth a listen.
