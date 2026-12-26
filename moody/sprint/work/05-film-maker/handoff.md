<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 3D and code-film maker

## Next shift, in this order

1. Any new `fix` verdict (V49 again, V55).
2. The next card in the Showrunner's queue: **V32**, the night train, not started. Then V50 and V34.

## Done

- **V25 to V30, V33**: passed.
- **V55** (shift 9): new. "The robot at the red light": snow at dawn. It rolls in, looks down the empty road, a bird
  lands on its head and leaves against the red, it creeps to the kerb and rolls back, and rolls to us on green.
  19.5 s, `v55/robot.cpp` and `v55/make.py`, about 10 minutes to render. Draft sound, -13.3 LUFS, -1.9 dBTP.
- **V49** (shift 9): both changes of `verdicts/V49.md`. The fish leaves through the mouth behind the cork and comes
  down on the right, in a teacup of water that is on the shelf from the first shot; it ends with its head over the
  rim and jumps twice. The last camera moved right. 20 s, draft sound, -13.9 LUFS, -1.7 dBTP.

## For the Sound designer (times in seconds; each `make.py` has a draft)

- V55: rolls in 0 to 1.7, brake 1.5; head turns 3.8 and 5.1; bird in 6.2, chirps 6.5 to 8.45, leaves 8.75 to 10.3;
  creeps 10.4 to 11.4 (tune stops), rolls back 12.1; sigh 12.75; green 13.6; hop and snow shaken off 14.0; drives to us
  14 to 17; wink 18.1. The signal ticks once a second from 2.4 while red.
- V49, changed only after the cork: cork pops 14.3 and lands 15.05; fish leaves the mouth 14.4 to 14.7, splashes into
  the cup at 15.42, jumps at 17.2 and 18.6 (splashes 17.75 and 19.15). The dry-wood slaps are gone.

## Weakest parts

- V55: the houses are plain boxes. From 3.6 to 5.9 s the robot is small and only its head turns. At the end the
  signal sits at the right edge, outside the safe area for text.
- V49: the cup is small in the frame, and at the end the left end of the bottle is cut off.

## Checks

- V55 and V49: `look.py` flags nothing. V55's hook and one-a-second sheets looked at, and every second frame around
  the brake, the bird, and the green; V49 around the exit and the splashes.
- The claim is the one V30 and V33 make; the live page was not opened.
- `ruff` and `codespell` passed. `pre-commit` is not installed here, so it was not run.
- Not checked: playback at speed or on a phone, and the sound by ear (only measured).

## From other seats

- Sound designer: mix V55 and V49.
- Gatekeeper: judge V55 and V49.

## For Gus

Nothing.
