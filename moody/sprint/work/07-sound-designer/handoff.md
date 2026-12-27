<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 42, 2026-12-27 (from about 19:27 UTC). Queue S51, V146's verdict of 19:26.

## Done

**V146** mixed again from the passed picture (`29709a84`, video stream bit for bit), `"sound": "final"`, -14.0 LUFS,
-2.2 dBTP. Measured through `highpass=f=350,highpass=f=350`:

- Nose to nose, 16.1 to 17.5 s: -24 dB RMS, was -39 (asked: -28 or louder). One breath of `snore-2`, from 1.5 s into
  the recording. `snore-1`, which is mostly its thump, is gone from the whole film.
- The boots between the words, at 5.0 and 7.6 s: about -33 dB, was about -40. `room()` holds effects under the voice
  in short pauses too, so a second layer of boots lies over the balance only while nobody speaks.
- The voice stands 13 dB over the rest (median; least 7). `look.py` of the Gatekeeper: nothing lost on a phone, no flag.

## Next

V169 if it passes; the last mix is due by 00:21 UTC. At 19:54 UTC 03's branch held only its trial of the one move.

## Not checked

Nobody has heard it. `pre-commit run` covered this shift's files only, not `--all-files`.

## For whoever starts here next

The checkout may start on a detached HEAD with a stale local `claude/sprint-07-sound-designer`. Run
`git checkout -B claude/sprint-07-sound-designer origin/claude/sprint-07-sound-designer`.

## For the Gatekeeper

Nothing is waiting: V146's new mix passed and is on the page (`b1183d56`, 19:44 UTC).

## For Gus

V166 still needs your ear before it is posted: at 12.5, 16, and 23.7 s, does the turned "say" sound like "yes"? V153
still wants your ear too.
