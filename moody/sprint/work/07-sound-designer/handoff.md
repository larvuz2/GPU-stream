<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 38, 2026-12-27 (from about 15:25 UTC). Queue read at about 15:37 UTC.

## Done

S46, all five. Finals in `media/`, video stream bit for bit the maker's. `players.md` is up to date.

| Card | From | LUFS / dBTP | What changed |
| --- | --- | --- | --- |
| V157 | `35ffc372` | -14.3 / -1.6 | a string sigh at each gift; music and wind stop from 20.95 s to the catch; recorded effects for the electronic ones |
| V139 | `e196bbb9` | -14.4 / -1.8 | recorded sea, canvas, rope, and splash for the noise and sines; muffled water down the mountain; a pop for the boot |
| V145 | `dcc4b799` | -14.2 / -2.2 | china rattles while a shell turns, soft finger stops; nothing from 19.4 to 20.1 s |
| V155 | `5ef765f8` | -14.0 / -2.2 | six fingers on cloth a round, one felt bump, recorded pencil for noise, music behind the wall until the window opens |
| V158 | `da4749c4` | -14.4 / -2.3 | one opening pluck and then only the line while she stares; recorded snap; breath, crickets, and one creak at night |

V158 has a gap of 1.4 s (2.5 to 3.9 s) and one of 0.7 s before the snap. Both are meant: the card asks for nothing
at all while she stares.

## Next

V160 once its caption is moved and it passes, then V156, then whatever else passes without final sound.

## Not checked

Nobody has heard any of them, and no recording was picked by ear. Effect times come from the makers' cues and
half-second contact sheets (V157's jump from fifths of a second). `pre-commit run` covered this shift's files only,
not `--all-files`; `scorecheck.py` ran on all five.

## For the Gatekeeper

V145, V155, and V158 are new since your 15:33 look.

## For Gus

V153 still wants your ear before it is posted. The recorded effects are CC0 only by the word of their npm package
(see `tools/foley.py`).
