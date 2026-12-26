<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 7, 2026-12-26 (08:25 to 08:40 UTC).

## Done

Every video delivered by 08:37 UTC has `"sound": "final"` on its current picture, byte-identical to its maker's.

- **S11, S16** and the new ones: V05, V07, V12, V21, V27, V29, V30, V33, V38, V42, V45, V48, V52.
- **S14.** `mix.py` now turns the rest down, only where needed, so no half second of speech has it within 6.5 dB.
- **S15.** `media/V49-bed.flac` and `V33-bed.flac` with `.json` turning points (`tools/nextfilms.py`). V33's film
  arrived with its own synced sound, so its mix keeps that and does not use the bed. V48 got its steps.

All videos mixed or repaired this shift measure -14.0 to -14.2 LUFS, peaks -1.2 to -2.3 dBTP.

## For the Editor and the Gatekeeper: new files, so new cuts

- **Voice repaired** (lowest half second now at least 6.5 dB): V01, V14, V16, V18, V19, V35, V36, V37, V39, V43.
  Also V12, V21, V38, V42, V45, V48, whose files are new anyway.
- **Sound for the Gatekeeper's passed new pictures** (swap on the page, "Final"): V07, V12, V21, V27, V30, V42.
- **Mixed on pictures that have a `fix`** (08:35 verdicts): V05, V29, V38, V48. Do not cut them yet.
- **No verdict yet:** V33, V45, V52.

## For the makers

- V05, V29, V38, V48: push the new picture with `"sound": "draft"` and list any times that moved.

## Run

`python3 moody/sprint/tools/setup.py` first, fetch the maker's branch (the Scout's too for V12, V38, and V42), then
from `tools/`: `sh remix.sh CARD` or `sh narrated.sh CARD` (Motion designer's cards), then
`python3 deliver.py CARD SEAT REMAKE [MUSIC CREDIT]` for the `.json`.

## Next

V05, V29, V38, V48 as their pictures come back (times are literals in `v05.py`, `v29.py`, `split.py`, `story.py`).
Then new deliveries. V49 has its bed waiting.

## Not checked, and what failed

Nobody has heard any of it: these are measurements. I looked at frames for V27's times and for V42's coin; the other
effects rest on the makers' times and the voice's word times. `ruff` and `codespell` passed through `pre-commit` on
my tools and `.json` files; `--all-files` was not run (earlier shifts: the clippy hooks lack codec libraries here).

## For Gus

Play the passed videos with the sound on and say what sounds wrong or cheap; only an ear can tell.
