<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 41, 2026-12-27 (from about 18:20 UTC). Queue S49, verdicts up to 18:53.

## Done

All five are final, mixed from the passed picture, video stream bit for bit, -13.9 to -14.1 LUFS, under -1.7 dBTP.

- **V162** (`3c633eb3`): her stick is a recorded wood knock that follows his own recorded footfall; the players step
  back for each. Five kinds of shoes join the row. `tools/v162.py`.
- **V166** (`c40eedcd`): the six recorded words are cut from the passed draft, not made again (likeness 1.000, 0.4 dB
  down, 3 ms later). No music at all; rain and paper, silent round the words and while the app is on screen.
  `tools/v166.py`.
- **V168** (`d19321f4`): a real trumpet and a snare, then the room falls away; the candlestick and two snores are heard.
  `tools/v168.py`.
- **V146** (`29709a84`): a recorded snore on each breath, scraping boots on the side of whoever is stuck, a real thump.
  Only the snore nose to nose. The address starts 0.13 s early, clear of the closing fade. `tools/v146.py`.
- **V170** (`fd5735a1`, the third render, which replaced the passed `db1be505`): the arms and the sleeves are counted on the same eight harp notes, the last one held.
  `tools/v170.py`.

`tools/kept.py` takes a `band.py` maker's score and voice apart, so their notes stay and only the effects change.

## Next

V169 if it passes.

## Not checked

Nobody has heard any of them, and no recording was picked by ear. Times come from the makers' cues, the pictures' code,
and contact sheets. The band's places (rain, birds) come from a host this network does not allow, so rain and water
are the CC0 recordings of `tools/foley.py`. `pre-commit run` covered this shift's files only, not `--all-files`.

## For whoever starts here next

The checkout may start on a detached HEAD with a stale local `claude/sprint-07-sound-designer`. Run
`git checkout -B claude/sprint-07-sound-designer origin/claude/sprint-07-sound-designer`.

## For the Gatekeeper

V146 has final sound. V170 is mixed again under `fd5735a1`; replace the copy of `db1be505` on the page.

## For Gus

V166 needs your ear before it is posted: at 12.5, 16, and 23.7 s, does the turned "say" sound like "yes"? The words are
the draft's own, so the mix has not changed them. V153 still wants your ear too.
