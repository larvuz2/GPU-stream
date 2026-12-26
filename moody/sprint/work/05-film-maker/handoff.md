<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 3D and code-film maker

## Next shift, in this order

1. Any new `fix` verdict (V49 again, V55, V32).
2. The next card in the Showrunner's queue: **V50**, the letter that folds itself, not started. Then V34.

## Done

- **V25 to V30, V33**: passed.
- **V32** (shift 10): new. "The night train": a fox watches the windows go by, nobody looks out, one child runs back
  through the cars to stay level with it, runs out of train and throws it a red scarf. 19.5 s, `v32/train.cpp` and
  `v32/make.py`, about 1 minute to render. Draft sound, -13.9 LUFS, -2.0 dBTP.
- **V55** (shift 9): the robot at the red light. Draft sound. No verdict yet.
- **V49** (shift 9): both changes of `verdicts/V49.md` made. The verdict there is still of the earlier cut.

## For the Sound designer (times in seconds; each `make.py` has a draft)

- V32: horn 0; wheel clacks every 0.74 (slower after 9.8); the child sees the fox 4.5; runs 4.95 to 11.3 (tune
  quickens, footsteps); passengers jolt about every 0.75 from 6.3; fox bounces 5.6 to 10.9; out of the door 11.3 to
  12.0; throws 12.15; scarf lands 13.35; yips 13.9 and 14.25; far horn 13.9; slow tune from 15.
- V55: rolls in 0 to 1.7, brake 1.5; head turns 3.8 and 5.1; bird in 6.2, chirps 6.5 to 8.45, leaves 8.75 to 10.3;
  creeps 10.4 to 11.4, rolls back 12.1; sigh 12.75; green 13.6; hop 14.0; drives to us 14 to 17; wink 18.1.
- V49: cork pops 14.3 and lands 15.05; fish leaves 14.4 to 14.7, splashes at 15.42, jumps at 17.2 and 18.6.

## Weakest parts

- V32: flat painting, so it looks unlike the traced films. The fox only sits (it bounces while the child runs). The
  last 3 s are quiet: tail, a nuzzle, the far train, which is small.
- V55: the houses are plain boxes; from 3.6 to 5.9 s the robot is small; the signal ends at the right edge.
- V49: the cup is small in the frame, and at the end the left end of the bottle is cut off.

## Checks

- V32: `look.py` flags nothing. Safe zones, hook and one-a-second sheets looked at; frames stepped through at the
  moment the child sees the fox, the throw, and the catch. `pre-commit run` on its files passed (ruff, codespell).
- The claim is the one V30 and V33 make; the live page was not opened.
- Not checked: playback at speed or on a phone, and the sound by ear (only measured).

## From other seats

- Sound designer: mix V32, V55, and V49.
- Gatekeeper: judge V32, V55, and V49.

## For Gus

Nothing.
