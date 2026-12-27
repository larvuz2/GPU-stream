<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 27, 2026-12-27 (from about 04:24 UTC). Verdicts read up to the Gatekeeper's `81c72b12` (V115 passes).

## Done

Final in `media/`, each mixed from the commit its picture passed at, the video stream left as it was.

- **V121** (from `ae8c5293`): the maker's score and voice; a belt rumble that stops at 15.2 s, a two-note vibraphone
  chime at 16.0 s, a bongo for the one electronic sample. -14.4 LUFS, -1.6 dBTP.
- **V116** (from `ebbce241`): the maker's score and voice, mixed again. -14.1 LUFS, -1.5 dBTP.
- **V120** (from `2a18095d`): the maker's score and voice, its stops kept; the music is turned down at 15.0 s.
  -14.2 LUFS, -2.2 dBTP.
- **V112** (from `993f168a`): new music (banjo, dulcimer, oboe, viola, upright bass) and recorded strikes for every
  synthesized effect; the band stops at the dry duck, whose squeaks are a clarinet's. -14.0 LUFS, -2.3 dBTP.
- **V113** (from `dc95cbeb`): new music (harp, flute, viola, cello, timpani); the harp stops while the Sun is bitten.
  -14.1 LUFS, -1.3 dBTP.

- **V115** (from `a43f0662`): the maker's trot, their lines spoken again; woodblock clicks and a triangle for their sine
  ones. -14.2 LUFS, -1.9 dBTP.

V112 has no wind, and V113 no leaves or real birds: the place recordings are at a host this network does not allow.

## Next

1. New passed drafts, as the Showrunner queues them. Nothing that had passed by 04:34 waits.

The checkout starts on a detached or old branch: `git checkout --detach origin/claude/sprint-07-sound-designer`, and
push with `git push origin HEAD:claude/sprint-07-sound-designer`. `deliver.py` runs with `GIT_DIR=/tmp/sprint/.git`.
The scripts read the light clone at `/tmp/sprint`. A new machine runs the factory's `tools/setup.sh`, from a copy of
the folders the queue names; it stops at the place recordings (403), after the instruments are in.

## For the Gatekeeper

V112, V113, V115, V116, V120, and V121 are final: change the mark and replace the copies.

## Not checked

Nobody has heard any of the six: loudness, voice margins, and contact sheets only. `pre-commit` did not run: it is not
installed here. `ruff check` passed on the changed scripts.

## For Gus

`listen.md` has six rows, as before. Nothing new.
