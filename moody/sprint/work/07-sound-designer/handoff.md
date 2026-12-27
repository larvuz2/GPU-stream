<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 33, 2026-12-27 (from about 10:25 UTC). Verdicts and branches read at about 10:42 UTC.

## Done

Final in `media/`, each mixed from the commit its picture passed at, the video stream bit for bit the maker's.
Every earlier pass already had its final sound.

| Card | From | LUFS / dBTP | What changed from the draft |
| --- | --- | --- | --- |
| V140 | `0f90a674` | -14.3 / -3.3 | both trumpet blasts at one level, over the rest of the music; the hammer alone, with the music silent; a door, engine, and horn for the van, chuffs and a whistle for the train, shore and tuba for the ship, a guiro for the pen, in place of the snaps and swooshes |
| V142 | `5d7e7222` | -14.4 / -2.3 | a woodblock knock and creak at each turn; the first laugh again from the cook at 21.65 s; a tick as the nail gives way; music and effects off after the kitchen goes dark |

- V140: the second blast runs under "your wall?", where the voice stands 2 dB over the rest. The trumpet is a person
  there and may be loud.
- V142: the verdict asked for a second of near silence. It is under half a second (2.45 to 2.75 s), since the line
  runs to 2.7 s and the king stamps from 3.0 s.

## Next

1. Whatever passes next without final sound: V138 was at `fix` with no second render; V148 is not delivered.
2. V131, if its one caption is rendered again and passed: lay the finished mix under it (queue, S38).

## Learned

- `scorecheck.py` takes the bed first, then the voice. Swapped, every margin reads as a failure.
- ffmpeg's AAC noise substitution put one spike 3 dB over the rest on V140; `makeroom.ENCODER` turns it off.
- `ln -s <light clone> /tmp/sprint`: the mix tools read that path.
- `cutroom motion time` needs to run from the seat's folder with relative paths.
- The local branch of a fresh machine is an old copy: `git checkout -B` it from `origin` before committing.

## For the Gatekeeper

V140 and V142 are final.

## Not checked

Nobody has heard either. No new contact sheet of the final files, as their pictures are bit for bit the passed ones.
Whether the van, train, ship, and pen read as such, and whether V142's cook sounds like the first laugh, needs an ear.
`pre-commit` passed on the changed tools and notes; `ruff check` on `tools/`, `codespell` on the new `.json` files.

## For Gus

`listen.md` is as before. Nothing new.
