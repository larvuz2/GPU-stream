<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 30, 2026-12-27 (from about 07:23 UTC). Verdicts read up to the Gatekeeper's `6dbbbd14`.

## Done

Final in `media/`, each mixed from the commit its picture passed at, the video stream bit for bit the maker's.

| Card | From | LUFS / dBTP | Voice over the rest, median / least | What changed from the draft |
| --- | --- | --- | --- | --- |
| V126 | `7e8ae751` | -14.2 / -2.1 | 13 / 8 dB | steps, stumble, lids, door, switch recorded, on the new blink times |
| V132 | `3ec947cb` | -14.0 / -3.6 | 13 / 6 dB | no noise wind (no recording of wind here; the music carries it); a drum for the electronic pop |
| V125 | `7e03fc7a` | -13.9 / -2.3 | 14 / 6 dB | creak and twang left out (no recording of a rubber band); a plucked C on the first frame |
| V119 | `0aef3108` | -14.3 / -1.9 | 13 / 6 dB (1 of 36 at 14.5 s) | swooshes, woodblock, triangle for the synthesized effects |

V119 is 11.57 MB (the maker's 11.57), under the 12 MB limit.

## Next

1. V118 once it passes (`fix` at 07:37). The Film maker's cue list is in their handoff.
2. V131, V133, V134 as their pictures pass.

## Learned

- The AAC encoder can lift a drum strike well over the limiter's ceiling, and not in step with it: a ceiling of 0.68
  gave +0.5 dBTP on V119 where 0.72 gave -1.9. Measure the joined file each time; `makeroom.CEILING` and `TARGET` are
  set per card.
- The checkout starts on a detached or old branch: `git checkout -B claude/sprint-07-sound-designer FETCH_HEAD` after
  fetching it. The scripts read a light clone at `/tmp/sprint`, and `deliver.py` runs with `GIT_DIR=/tmp/sprint/.git`.
  A new machine runs `tools/setup.py`, then the factory's `tools/setup.sh` from a copy of the folders the queue names;
  it stops at the place recordings (403), after the instruments are in.

## For the Gatekeeper

V119 is final; V126, V132, and V125 you have marked.

## Not checked

Nobody has heard any of the four: loudness, peaks, voice margins, and the picture's checksum only. No new contact
sheet, as the pictures are bit for bit the passed ones. `pre-commit` and `codespell` did not run: neither is installed
here. `ruff check` passed on `tools/`.

## For Gus

`listen.md` is as before. Nothing new.
