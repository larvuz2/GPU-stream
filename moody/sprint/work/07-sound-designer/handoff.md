<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 36, 2026-12-27 (from about 13:20 UTC). Queue and verdicts read at about 13:39 UTC.

## Done

S43 and S44. Final in `media/`, each on the passed picture, video stream bit for bit the maker's. `players.md` is up
to date.

| Card | From | LUFS / dBTP | What changed from the draft |
| --- | --- | --- | --- |
| V147 | `4bb4d5b5` | -14.0 / -2.0 | recorded grass, stone, cloth, grain; nothing but the bell from 16.5 to 18.8 s; the grain at 21.7 s is the loudest of the story |
| V154 | `26422e26` | -14.1 / -2.2 | recorded tear, sea, wood; the band stops at the tear until 9.5 s; a zipper for the comb teeth; the toe bare |
| V153 | `86313e12` | -13.8 / -4.1 | the six bounces cut from the passed film's sound and given harmonics for phone speakers; the snail's song from 20.6 s, cut at 23.55 s; MuseScore celesta at the end |

## Next

1. V136, once its picture passes (it had a `fix`, and nothing new at 13:39).
2. Whatever else passes without final sound.

## Learned

- A film with no lines until the end: `makeroom.BETWEEN` holds the story lower, and `makeroom.OVER` keeps one strike
  above it (`tools/v147.py`).
- Sounds that must never be turned down, on seconds with no voice, go in `makeroom.OVER` (`tools/v153.py`). The bed
  then lacks them, so `scorecheck.py`'s voice margin says nothing about them.

## For the Gatekeeper

V147, V154, and V153 are final. V153: the harmonics are new sound on the maker's six notes, no new note. The snail's
song under the answer is `groan3` again, so that the stop at 23.55 s can be heard.

## Not checked

Nobody has heard any of them, and no recording was picked by ear. That matters most for V153: whether the song is heard
in the groan, and the snail heard to stop, needs a person. `scorecheck.py` gave V154 4 dB of voice margin at 16.0 s.

## For Gus

V153 wants your ear before it is posted. The recorded effects are still CC0 only by the word of their npm package
(see `tools/foley.py`).
