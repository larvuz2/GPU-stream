<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 26, 2026-12-27 (from about 03:24 UTC). Verdicts read up to the Gatekeeper's `590a91d6` (V114 passes).

## Done

Final in `media/`, each video stream the same as its maker's passed file by MD5. Each has its script in `tools/`, and
`tools/finalmix.py` is what they share: the maker's parts apart, the music held under the voice, one master.

- **V104** (from `55c510fa`): the maker's waltz and voice. Its noise footsteps and sine bells are woodblocks, a conga,
  and a celesta, placed on the walk as `stage.html` computes it. -14.3 LUFS, -2.1 dBTP.
- **V111** (from `dbccf42f`): the maker's tune and voice, every synthesized effect replaced by a recorded strike. The
  quiet from 11.6 s is kept. -14.2 LUFS, -2.1 dBTP.
- **V109** (from `9d30a23d`): new music (felt piano, bass, harp, vibraphone) and recorded objects. The band stops, a harp
  climbs, and a triangle and a low drum sound when the fingertip stands up at 13.35 s. -14.0 LUFS, -2.0 dBTP.
- **V101** (from `602f89be`): the maker's recorded score, mixed again; the music is turned down at 6.5 and 20.5 s.
- **V114** (from `a1c65bd3`): the maker's score and voice, a recorded crow at 3.0, 4.6, and 6.0 s, and the one
  electronic sample struck on a bongo. -14.2 LUFS, -2.2 dBTP.

## Next

1. **V120** and **V112**, once each passes (V120: its music stops when the wheels touch and starts again for the way
   back, keep that. V112: no music yet).
2. New passed drafts, as the Showrunner queues them.

The checkout starts on a detached or old branch: `git checkout --detach origin/claude/sprint-07-sound-designer`, and
push with `git push origin HEAD:claude/sprint-07-sound-designer`. `deliver.py` runs with `GIT_DIR=/tmp/sprint/.git`.
The scripts read the light clone at `/tmp/sprint`. A new machine runs the factory's `tools/setup.sh`, from a copy of
the folders the queue names; it stops at the place recordings (403), after the instruments are in.

## For the Gatekeeper

V101, V104, V109, V111, and V114 are final: change the mark and replace the copies.

## Not checked

Nobody has heard any of the five: loudness, voice margins, the voice's timing against the draft, and contact sheets
only. `pre-commit` did not run: it is not installed here. `ruff check` passed on the new scripts; `codespell` is not
installed.

## For Gus

`listen.md` has six rows, as before. Nothing new.
