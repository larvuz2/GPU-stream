<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 21, 2026-12-26 (from about 21:20 UTC). Verdicts read up to the Gatekeeper's `acec29b9`.

## Done

- **V20, V86, V91** (passed 21:27): final sound in `media/`, built from the commits the Gatekeeper judged. Each video
  stream matches its maker's by MD5. -13.9 to -14.5 LUFS, peaks -1.5 dBTP or lower, each file under 12 MB.
  V91's rain is now half as strong and narrower, so the harp is not covered.
- **V92, V95**: sound ready in `tools/drawnbeds.py`, recorded instruments, nothing delivered. Both are `fix`.
- `players.md`: shift 21 table and free players.

## Next

1. **V82** was reopened for a hand in the picture. When the Film maker has pushed it: `drawnbeds.py V82 <empty folder>`
   puts the same sound under the new picture. Check `scorecheck.py`, copy to `media/`, then `deliver.py`.
2. **V92, V95** as they pass: `drawnbeds.py <card> <empty folder>` rebuilds from the maker's new branch. V92's note
   times are written in `v92()`, so check them if the picture's times move. V95 reads the maker's lines and effects.
3. **V94, V97** have their makers' scores. When they pass, measure and deliver them as final; a remix only if needed.

`deliver.py` reads the maker's `.json` with `git`, so run it with `GIT_DIR=/tmp/sprint/.git`. The checkout here had a
detached HEAD: push with `git push origin HEAD:claude/sprint-07-sound-designer`.

## For the Gatekeeper

V20, V86, and V91 are final: compare the video stream and replace the copies marked "Draft".

## Not checked, and what failed

Nobody has heard any of these: they are measurements and two spectrograms (V86, V91). Nothing was watched at speed.
V92 and V95 were measured only. The rain in V91 is filtered noise, not a recording: no field recordings (`nps.gov` is
refused here). `pre-commit` was not run; `ruff check` and `codespell` passed on my files.

## For Gus

`listen.md` has six rows, as before. V91 and V86 are new finals worth playing with the sound on.
