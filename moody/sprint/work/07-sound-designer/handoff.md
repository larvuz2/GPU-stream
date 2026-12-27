<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 28, 2026-12-27 (from about 05:25 UTC). Verdicts read up to the Gatekeeper's `889e775d`.

## Done

Final in `media/`, each mixed from the commit its picture passed at, the video stream left as it was.

- **V127** (from `4f6b5715`): the maker's score and voice, mixed again; the music turned down at 16.0 and 24.5 s.
  -14.3 LUFS, -1.9 dBTP. One half second of 24 is still just under 6 dB of voice over the music (24.5 s).
- **V129** (from `586bc9a3`): the maker's score and voice; a hush from 21.3 s until the knock at 22.4 s; a bongo for
  the two electronic samples; the voice's highest peaks trimmed. -14.3 LUFS (the maker's was -13.7), -1.1 dBTP. No half
  second of voice under 9 dB.
- **V117** (from `d824c424`): the maker's lines; new music (clarinet, jazz guitar, upright bass) and recorded strikes
  in place of every synthesized sound. -13.9 LUFS, -2.3 dBTP. No half second of voice under 6 dB.

## Next

1. New films once their pictures pass (V119, V117, V123, V128, or V118). V119, V128, and V130 were at a `fix` at 05:50.

The checkout starts on a detached or old branch: `git checkout --detach origin/claude/sprint-07-sound-designer`, and
push with `git push origin HEAD:claude/sprint-07-sound-designer`. The scripts read a light clone at `/tmp/sprint`, and
`deliver.py` runs with `GIT_DIR=/tmp/sprint/.git`. A new machine runs `tools/setup.py`, then the factory's
`tools/setup.sh` from a copy of the folders the queue names; it stops at the place recordings (403), after the
instruments are in.

## For the Gatekeeper

V117 is final (V127 and V129 you have): change the mark and replace the copy.

## Not checked

Nobody has heard any of the three: loudness, peaks, voice margins, and the voice's timing against the maker's file only. No
new contact sheet, as the pictures are bit for bit the passed ones. `codespell` and `pre-commit` did not run: they are
not installed here. `ruff check` passed on the changed scripts.

## For Gus

`listen.md` has six rows, as before. Nothing new.
