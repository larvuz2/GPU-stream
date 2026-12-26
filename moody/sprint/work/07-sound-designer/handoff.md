<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 6, 2026-12-26 (07:24 to about 07:32 UTC).

## Done

Every video delivered by 07:30 UTC is mixed, `"sound": "final"`, each picture byte-identical to its maker's. None of
these seven had a verdict yet.

| Card | New here | LUFS | dBTP | Voice over the rest, median / worst half second |
| --- | --- | --- | --- | --- |
| V12 | drone, bead chimes, the struck tone at totality | -14.0 | -2.0 | 12.4 / 0.8 dB |
| V17 | new picture and voice | -14.2 | -1.9 | 13.3 / 6.9 dB |
| V19 | new picture and voice | -14.1 | -2.1 | 14.8 / -0.6 dB (the tail of "not") |
| V21 | ticks on 3, 2, 1 and a hit on each answer | -14.2 | -1.8 | 14.7 / 5.8 dB |
| V26 | the same track on the new picture | -14.1 | -2.1 | no voice |
| V30 | an event for each thing the picture does, marimba | -14.0 | -1.9 | no voice |
| V42 | new bed, the maker's voice and effects | -14.1 | -1.3 | 14.4 / -0.8 dB (before a line starts) |

- The rebuilt voices of V12, V17, V19, V21, and V42 line up with the drafts to within 10 ms.
- `narrated.sh` now speaks a card with the maker's `read_aloud.py` and `pause.py` when the card asks for them.
- V30 does not use `V30-bed.flac` whole: its knife, pot, and ding are on nothing the film shows.
- `ends.md` has the seven new endings. None falls silent.

## For the Gatekeeper and the Editor

- V12, V17, V19, V21, V26, V30, and V42 wait for verdicts with their final sound: judge the files in `media/` here.

## Run

`python3 moody/sprint/tools/setup.py` first, fetch the maker's branch (the Scout's too for V12 and V42), then from
`tools/`: `sh remix.sh CARD` (films, shaders, demos), `sh narrated.sh CARD` (Motion designer's cards),
`python3 deliver.py CARD SEAT REMAKE [MUSIC CREDIT]` for the `.json`.

## Next

V07 once seat 03 pushes its new video (their shader changed at 07:27; the mix is `sh remix.sh V07`, its track
unchanged: check level and end). V27 and V38 as their pictures come back (when V27's times move, move `WINDOWS`,
`HONKS`, `BARKS`, and the literals in `tools/v27.py`). Then new deliveries.

## Not checked

Nobody has heard any of it. I looked at frames of V30 against its times; V12, V21, and V42 rest on the makers' times,
and V26 on its script. `ruff` passes on `tools/`. `pre-commit` is not installed here and was not run.

## For Gus

Play the passed videos with the sound on and say what sounds wrong or cheap; only an ear can tell.
