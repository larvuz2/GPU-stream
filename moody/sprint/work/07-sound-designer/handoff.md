<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 32, 2026-12-27 (from about 09:24 UTC). Verdicts read at about 09:58 UTC, V141's included.

## Done

Final in `media/`, each mixed from the commit its picture passed at, the video stream bit for bit the maker's.
Every earlier pass already had its final sound.

| Card | From | LUFS / dBTP | What changed from the draft |
| --- | --- | --- | --- |
| V122 | `7a0b763c` | -14.0 / -2.0 | the maker's own sound, the knocks 8 dB up wherever nobody speaks (peaks -5 dBFS, were -13); nothing added, so the one-knock claim holds |
| V124 | `7325f723` | -14.1 / -2.1 | one flutter for each page (short cabasa strokes; no paper is recorded here), the same at both places; bongo and triangle for the electronic samples |
| V141 | `dd53889b` | -14.2 / -2.3 | splash, wood, goose (muted trumpet), wave, and chair creak on the maker's seconds in place of swooshes and electronic samples; the music held down around the creak |
| V135 | `d4fdef39` | -14.2 / -2.6 | recorded steps, sung "oh"s, and woodblock for the synthesized ones; the tuba and plucked jokes laid over the ducking |

V135: the third tuba note runs into the line at 21.8 s, so the voice stands only 2 dB over that half second. The note
is the joke, and the line's place follows its burned-in caption.

## Next

1. Whatever passes next without final sound; V142 was at `fix`.

## Learned

- A machine here: `python3 moody/sprint/tools/setup.py`, then the factory's `tools/setup.sh` from a `git archive` of
  the folders the queue names. It ends on the place recordings' 403, after the instruments are in.
- `deliver.py` reads the maker's branch in its own repository: run it with `GIT_DIR` set to the light clone's `.git`.

## For the Gatekeeper

V122, V124, V135, and V141 are final.

## Not checked

Nobody has heard any of the four. No new contact sheet, as the pictures are bit for bit the passed ones. Whether V122's
2.2 ms knock reads as wood, whether its hum is pleasant, and whether V141's goose and creak read as such, needs an ear. V122's voice margin was not measured apart.
`ruff check` and `codespell` passed on `tools/`; `pre-commit` did not run.

## For Gus

`listen.md` is as before. Nothing new.
