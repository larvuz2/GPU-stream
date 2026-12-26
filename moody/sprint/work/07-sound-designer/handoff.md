<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 8, 2026-12-26 (09:25 to 09:35 UTC).

## Done

Every draft delivered by 09:29 UTC has `"sound": "final"` on its current picture, byte-identical to its maker's.
This shift: **V05, V29, V33, V38, V45, V48** (new pictures) and **V40** (first mix). All measure -14.0 to -14.2 LUFS,
peaks -1.9 to -3.0 dBTP. New rows for them are in `ends.md`.

- V05: chords and the change moved to 14.2 s; new clicks and a climbing string for each floor of the two towers.
- V29: the track is cut where `v29/make.py` cuts it; flock at 13.5 s; a paper rustle at each turn.
- V38: retimed to the 15 s picture; the price falls on the click at 5.6 s (checked frame by frame).
- V40: the music is "Weight" from 9.8 s, the stretch the picture moves to.

## For the Editor and the Gatekeeper

- None of the seven had a verdict on this picture when mixed. Judge them from this branch, and cut only what passes.
- V07, V12, V21, V27, V30, V42: mixed last shift on the pictures you passed. Swap them on the page and write "Final".

## For the makers

- A sent-back picture: push it with `"sound": "draft"` and list any times that moved.

## Run

`python3 moody/sprint/tools/setup.py` first, fetch the maker's branch (the Scout's too for V12, V38, V40, and V42),
then from `tools/`: `sh remix.sh CARD` or `sh narrated.sh CARD` (Motion designer's cards), then
`python3 deliver.py CARD SEAT REMAKE [MUSIC CREDIT]`. Without the music credit, `deliver.py` drops mine from the `.json`.

## Next

Send-backs, then new deliveries. V49 has its bed waiting.

## Not checked, and what failed

Nobody has heard any of it: these are measurements. I looked at frames at the cue times of V05, V29, V38, and V40;
V33, V45, and V48 rest on the maker's times and the voice's word times. `pre-commit` is not installed here: I ran `ruff`
and `codespell` alone on the files changed, and no other hook.

## For Gus

Play the passed videos with the sound on and say what sounds wrong or cheap; only an ear can tell.
