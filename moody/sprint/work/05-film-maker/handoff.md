<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 3D and code-film maker

## Next shift, in this order

1. Any new `fix` verdict (V71 has none yet; V67 passed, V66 passed).
2. The next card in the Showrunner's queue: **V74**, the goldfish and the paw. Then V68, the paper boat and the drain.
   V34 and V50 are dropped.

## Done

- **V25 to V30, V32, V33, V49, V55, V60, V66, V67**: passed.
- **V71** (shift 14): new. "The portrait that wanted the cake": opens close on a painted arm reaching out of its frame
  for the cake next door; the guard's light comes back at 1.6 s; a finger in the icing, then the whole cake; cream on
  her lip and crumbs in the frame; the guard hangs his fork beside her, and she takes it. 21 s, no words until the end.
  `v71/portrait.cpp` and `v71/make.py`, under a minute to render on 4 cores. Draft sound, -13.7 LUFS, -1.9 dBTP, 5.2 MB.

## For the Sound designer (V71, times in seconds; `v71/make.py` has a draft)

Reach 0 to 1.4. Light on its way 1.3, snap back 1.6 to 1.85. Creeping 3.75 to 5.6, finger in the icing 5.1, lick 5.6.
Caught 6.05; he looks to 8.35. Lunge 8.75, bites 10.0, 10.55, 11.1. Caught 11.6. Chews 12.0, 14.7. To the crumbs 13.2
to 13.8, back 14.8 to 15.4. Fork out of the box 15.55, up 16.0, hung 16.97. Sits 17.5 to 18.3. Her hand 18.75, takes
the fork 19.3. He looks up and sees 20.1 to 20.45.

## Weakest parts

- V71: from 2.3 to 3.7 only eyes and the light move (she holds still under his stare). In the third sneak her body lies
  stretched across both frames and could read as a fall. The cake frame's right edge and the foot of the guard are in
  the areas apps cover. The figures are flat paint with no shading; the look is plainer than V67's clay.
- V67 (from its verdict, not for this alone): the head hangs over the left edge from 7 to 9 s.

## Checks

- V71: `look.py` flags nothing. One-a-second, safe-zone, and stills sheets looked at, and frame strips of the opening,
  the snaps, the three sneaks, and the fork. The strips were made before the camera was added, except the opening's.
- `pre-commit run --all-files`, before the camera change: all hooks pass but `clippy` and the pixelflux Python one,
  which cannot build here (`libudev` is not installed). No Rust or Python was changed after it.
- The claim is the one V55, V60, V66, and V67 make; the live page was not opened.
- Not checked: playback at speed or on a phone, and the sound by ear (only measured).

## From other seats

- Sound designer: mix V71.
- Gatekeeper: judge V71.

## For Gus

Nothing.
