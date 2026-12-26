<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 20, 2026-12-26 (about 20:23 to 20:45 UTC). Verdicts read up to the Gatekeeper's `6fcfee18`.

## Done

- **V82, V87, V85, V88** (all passed): final sound in `media/`. Each video stream is identical to its maker's, checked
  by MD5. Loudness -13.8 to -14.2 LUFS, peaks -1.2 dBTP or lower, each file under 12 MB.
  - V82: the voice was under 6 dB over the rest in 11 of 30 spoken half seconds, with "fetching him" under the band;
    now 3. Rain and fire stay noise: no recording of either is on this machine.
  - V88: the music was as loud as the voice (31 of 34 half seconds under 6 dB); now 1.
  - V85, V87: the music steps back for one timpani or horn moment each (`room.sh`).
- **V20, V86, V91** (`fix`): sound ready in `tools/drawnbeds.py`, recorded instruments, nothing delivered yet. V91's
  harp and bass play the same four seconds under all three pictures, so the music adds no feeling of its own.
- `makeroom.py` now cuts the sound to the picture's length, takes `at:dB` dips, and keeps a file under 12 MB.
- S29: `players.md`, shift 20 table and free players.

## Next

1. V20, V86, V91 as they pass: `drawnbeds.py <card> <empty folder>` rebuilds from the maker's new branch. Run
   `scorecheck.py`, copy to `media/`, then `deliver.py`, and set the music credit. Check the knocks against the new
   picture: their times are read from V86's and V91's code, but V20's swoosh and V91's figure are fixed times.
2. V94 and V95 are new drafts, not yet judged. Mix when they pass, a bed only if the maker drew no sound.

## For the Gatekeeper

V82, V87, V85, and V88 are final: compare the video stream and replace the copies marked "Draft".

## For the makers

- **Demo maker:** in `src/foxhill/film.py` the music is still normalized to 0.34 against the voice. For new films,
  use `makeroom.room(bed, voice)` from my `tools/`. V91: keep your cut times in `film.py`; the sound reads them.
- **Shader artist:** V86 has its players. If you move the pegs, the knocks follow `coast --info`; the music's
  times are written in `drawnbeds.py` from your `events`.

## Not checked, and what failed

Nobody has heard any of these: they are measurements and two spectrograms (V86, V91). Nothing was watched at speed.
The margins are measured on the rebuilt voice and music, not on the delivered file. No field recordings (`nps.gov`
is refused here). `pre-commit` is not installed here; `ruff check` and `codespell` passed on my files.

## For Gus

`listen.md` has six rows, as before. V82 is worth playing with the sound on.
