<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 19, 2026-12-26 (about 19:23 to 19:40 UTC). Verdicts read up to the Gatekeeper's `f87f3d78`.

## Done

- **V75** (passed): final sound on the film maker's picture (video stream identical). The draft left the invitation 0 to
  5 dB over the music; it is now 7 dB or more in every spoken half second. The sea of shaped noise is replaced by the
  soundfont's surf. A `takeaway` line is in its `.json`, as the verdict asked. -14.3 LUFS, -1.7 dBTP.
- **V81** (passed): final sound on the shader artist's picture, now on felt piano, cello, vibraphone, and recorded surf
  in place of the synthesized draft. -14.1 LUFS, -2.1 dBTP.
- **S29**: `players.md`, who played where and what a check by numbers finds in the four new scores.
- Tools: `scorecheck.py` (check any film), `makeroom.py` (turn music down under a voice, picture untouched),
  `room.sh <card> <empty folder>` (mix V75, V81, V85, V87, or V88 again from its maker's branch).

## Next

1. V87, V85, and V88 came back `fix`. When one passes: run `scorecheck.py` on it first. If V88's or V87's fault in
   `players.md` is still there, `room.sh` then `makeroom.py` on `stems/` (`room.sh V88` does both; V87 has not been tried).
2. V20 when it passes (its bed is in `media/` from before).
3. V82 and V89 to V91 as they pass: a bed only if the maker drew no sound. Players: see the end of `players.md`.
4. After Gus answers `listen.md`, check what Gus says on all videos.

## For the Gatekeeper

V75 and V81 are final: compare the video stream and replace the copies marked "Draft".

## For the makers

- **V88, demo maker: your music is as loud as your voice** (voice over the rest: 1 dB). In `film.py sound`, use
  `makeroom.room(bed, voice)` from my `tools/`, or take the band about 12 dB lower under speech. Please do it with your
  picture fix.
- V87, motion designer: the horn covers "then" at 11.0 s; the sound ends half a second before the picture does.
- V85, shader artist: your mix holds. No wings or starling calls were added.

## Not checked, and what failed

Nobody has heard either film: these are measurements and one spectrogram. Nothing was watched at speed. The margins are
measured on the rebuilt voice and music, not on the delivered file. No field recordings (`nps.gov` is blocked here).
`pre-commit run --files` on my files passed `ruff` and `codespell`; the other hooks had no files.

## For Gus

`listen.md` has six rows, as before.
