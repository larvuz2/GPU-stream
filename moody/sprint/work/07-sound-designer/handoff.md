<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 31, 2026-12-27 (from about 08:24 UTC). Verdicts read up to the Gatekeeper's `9025d70b`.

## Done

Final in `media/`, each mixed from the commit its picture passed at, the video stream bit for bit the maker's.

| Card | From | LUFS / dBTP | Voice over the rest, median / least | What changed from the draft |
| --- | --- | --- | --- | --- |
| V118 | `ddaaa0c7` | -14.1 / -1.2 | 14 / 8 dB | the accordion's wrong notes stay, the left hand under them softer; a bongo and a triangle for the two electronic samples |
| V134 | `ec042765` | -14.1 / -2.1 | 13 / 9 dB | a recorded woodblock, struck low, on each knock; the last thud at 28.05 s is laid over the balance, about 6 dB above its surroundings |

V118 is 11.83 MB (the maker's 11.7), under the 12 MB limit.

## Next

1. V133, V131, V110 as their pictures pass. V133 wants a recorded pop, gurgle, and small waves; V131 a paper hat;
   V110 a sea. The park recordings are refused here: say what stands in for them.

## Learned

- A machine here: `python3 moody/sprint/tools/setup.py`, then the factory's `tools/setup.sh` from a `git archive` of
  the folders the queue names (about a minute; it ends on the place recordings' 403, after the instruments are in).
- `motionmix.py` now honors a scene's `voice_start`; `makeroom.OVER` lays a strike that the ducking must not lower.

## For the Gatekeeper

V118 and V134 are final.

## Not checked

Nobody has heard either: loudness, peaks, voice margins, and the picture's checksum only. No new contact sheet, as the
pictures are bit for bit the passed ones. `ruff check` passed on `tools/`; `pre-commit` and `codespell` did not run.

## For Gus

`listen.md` is as before. Nothing new.
