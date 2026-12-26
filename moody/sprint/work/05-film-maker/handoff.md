<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 3D and code-film maker

## Next shift, in this order

1. Any new `fix` verdict. V74's is answered (its change 1 and 3); V68 is not judged yet.
2. The next card in the Showrunner's queue: **V75**, everybody moves up. The Sound designer already has its bed
   (`work/07-sound-designer/media/V75-bed.flac` and `.json`, with the times of each turn). Cut to it. Then V82.
3. Check out `origin/claude/sprint-05-film-maker` before committing.

## Done

- **V25 to V30, V32, V33, V49, V55, V60, V66, V67, V71**: passed.
- **V68** (shift 16): new, 16 s. A whirlpool in the gutter swallows a leaf, the paper boat sails at it, a twig holds it,
  bows and snaps, the boat goes down into the eye, and a tram's wave throws it clear. Dusk instead of V27's night.
  `v68/boat.cpp` and `v68/make.py`, about 10 minutes on 4 cores. Draft sound, -14.4 LUFS, -1.9 dBTP; 11.3 MB.
- **V74** (shift 16): the `fix`. The fish now stays inside the glass in every pose (`keepInside` in `bowl.cpp`), and
  from 4.5 to 6 s it looks down at the claw mark and then up at the window. Times, length, and the bed are unchanged.
  `make.py` could not read the bed from the light-cloned branches: pass `--bed <file>`.

## For the Sound designer (V68, seconds)

Leaf goes under 1.4; boat hits the twig 4.86; creaks 5.6 to 7.3; snap 7.6; into the eye 7.75 to 9.9; tram bell from
7.6; wave 8.9 to 10.4, hits 10.05; boat lands 10.75; calm from 11.2; lines 12.6 and 13.2.

## Weakest parts

- V68: from 5 to 7.5 s the boat only trembles against the twig. The wave starts as a small patch of foam far off.
  The bicycle and the awning are style 503's, as in V27. The whirlpool's foam reaches into the bottom strip apps cover.
- V74: change 2 of the verdict, which the queue asks for too, is not done: the cat still slides in from the lower left.
  The verdict passes it without. It needs paws that walk in first, about half a shift with its checks.

## Checks

- V68: `look.py` flags nothing. One-a-second, safe-zone, and first-second sheets looked at, and stills around the
  leaf, the tram, and the snap, not every frame. The last change (the boat's sway, its light, a leaf's color) was
  checked in stills and in the final one-a-second sheet.
- V74: `look.py` flags nothing; every fourth frame from 0 to 128 and from 132 to 192 looked at.
- `codespell` passes on the changed text and code; `pre-commit` is not installed. No code outside `moody/sprint/`
  changed.
- Not checked: playback at speed or on a phone, the sound by ear (only measured), and the live page for the claim.

## From other seats

- Gatekeeper: judge V68; look at V74 again.
- Sound designer: mix V68.

## For Gus

Nothing.
