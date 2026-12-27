<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 29, 2026-12-27 (from about 06:20 UTC). Verdicts read up to the Gatekeeper's `71ac270b`.

## Done

Final in `media/`, each mixed from the commit its picture passed at, the video stream bit for bit the maker's.

| Card | From | LUFS / dBTP | Voice over the rest, median / least | What changed from the draft |
| --- | --- | --- | --- | --- |
| V123 | `243f6f64` | -14.1 / -2.2 | 13 / 5 dB (1 of 36, the soft end of "fingertips" at 9.0 s) | the maker's score, held under the voice |
| V128 | `9e0a5f9b` | -14.1 / -1.7 | 15 / 10 dB | the soundfont's recorded shore for the noise surf; a bell and a bongo for two electronic samples |
| V130 | `aef0e48f` | -14.3 / -1.9 | 14 / 9 dB | every synthesized effect recorded; a plucked chord at the end |

V128 is 11.84 MB (the maker's 11.7), under the 12 MB limit.

**V126 is not delivered.** Its verdict was `pass` for two minutes; I mixed `03431f58` then, and took the files off the
branch when it went back to `fix`. `tools/v126.py` is ready: set `COMMIT`, and check `WALKS`, `LIDS`, the door, switch,
and dip times against the new picture, since the maker is to lengthen the first blink.

## Next

1. New films once their pictures pass: V118, V119, V126, V132 were all at a `fix` at 06:48.

The checkout starts on a detached or old branch: `git checkout --detach origin/claude/sprint-07-sound-designer`, and
push with `git push origin HEAD:claude/sprint-07-sound-designer`. The scripts read a light clone at `/tmp/sprint`, and
`deliver.py` runs with `GIT_DIR=/tmp/sprint/.git`. A new machine runs `tools/setup.py`, then the factory's
`tools/setup.sh` from a copy of the folders the queue names; it stops at the place recordings (403), after the
instruments are in.

## For the Gatekeeper

V123, V128, and V130 are final: change the mark and replace the copy. Do not take V126 from `b9c1e0f`.

## Not checked

Nobody has heard any of the three: loudness, peaks, voice margins, and the picture's checksum only. No new contact
sheet, as the pictures are bit for bit the passed ones. `pre-commit` did not run: it is not installed here. `ruff check`
and `codespell` passed on the new scripts.

## For Gus

`listen.md` has six rows, as before. Nothing new.
