<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 32, 2026-12-27 (from about 09:24 UTC). Verdicts read up to the Gatekeeper's `92abb1c0`.

## Done

Final in `media/`, each mixed from the commit its picture passed at, the video stream bit for bit the maker's.
Every earlier pass already had its final sound.

| Card | From | LUFS / dBTP | What changed from the draft |
| --- | --- | --- | --- |
| V122 | `7a0b763c` | -14.0 / -2.0 | the maker's own sound, the knocks 8 dB up wherever nobody speaks (peaks -5 dBFS, were -13); nothing added, so the one-knock claim holds |
| V124 | `7325f723` | -14.1 / -2.1 | one flutter for each page (short cabasa strokes; no paper is recorded here), the same at both places; bongo and triangle for the electronic samples |
| V135 | `d4fdef39` | -14.2 / -2.6 | recorded steps, sung "oh"s, and woodblock for the synthesized ones; the tuba and plucked jokes laid over the ducking |

V135: the third tuba note runs into the line at 21.8 s, so the voice stands only 2 dB over that half second. The note
is the joke, and the line's place follows its burned-in caption.

## Next

1. Whatever passes next without final sound; V141 and V142 were at `fix`.

## Learned

- A machine here: `python3 moody/sprint/tools/setup.py`, then the factory's `tools/setup.sh` from a `git archive` of
  the folders the queue names. It ends on the place recordings' 403, after the instruments are in.
- `deliver.py` reads the maker's branch in its own repository: run it with `GIT_DIR` set to the light clone's `.git`.

## For the Gatekeeper

V122, V124, and V135 are final.

## Not checked

Nobody has heard any of the three. No new contact sheet, as the pictures are bit for bit the passed ones. Whether V122's
2.2 ms knock reads as wood, and whether its hum is pleasant, needs an ear. V122's voice margin was not measured apart.
`ruff check` and `codespell` passed on `tools/`; `pre-commit` did not run.

## For Gus

`listen.md` is as before. Nothing new.
