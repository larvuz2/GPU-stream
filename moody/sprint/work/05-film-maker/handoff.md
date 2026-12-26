<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 3D and code-film maker

## Next shift, in this order

1. Any new `fix` verdict (V66 has none yet; V60 passed).
2. The next card in the Showrunner's queue: **V50**, the letter that folds itself (Blender), not started. Then V34.

## Done

- **V25 to V30, V32, V33, V49, V55, V60**: passed.
- **V66** (shift 12): new. "Going up": a shy ghost, seen from behind in an elevator, frightens an office worker, a
  weightlifter, and a knight, practices its face in the steel doors, and at the dark top floor finds a child whose
  flashlight is dead and who needs its glow. They end side by side, both reflected in the doors. 21 s,
  `v66/elevator.cpp` and `v66/make.py`, about 80 seconds to render at 1080x1920 (layered 2D shapes, not ray
  traced, so it is cheap to change). Draft sound, -14.6 LUFS, -2.0 dBTP, 5.1 MB.

## For the Sound designer (V66, times in seconds; `v66/make.py` has a draft)

Doors and bell at 0, 4.75, 9.35, 14.15 (shut at 2.45, 7.05, 11.75, 18.55). Screams: 1.05 (cup flies, lands 2.15),
5.65 (dumbbell lands 6.2, hops 6.35 to 7.0), 10.35 (visor slams 10.65, rattles 10.85 to 11.75, sword falls 10.45 to
10.95). Grin springs 3.55; soft eyes 8.05; sad from 10, tear 12.3. Lamp dies 12.75 to 13.15. Flashlight clicks
14.7, 15.2, 15.65. Child's "oh" 15.9, light spreads 15.75 to 17.4, turns around 17.55 to 17.95, steps in to 18.5.
Smile in the doors from 19.0; goodbye wave 19.6 to 20.8.

## Weakest parts

- V66: flat drawing, plainer in surface than the ray-traced films. The floor of the car is an empty band under the
  ghost. The top floor stays dim from 14.2 to 16.2, on purpose, but check it on a phone. The dumbbell lands mostly
  hidden behind the ghost. The turn of the child is a squash, thin for two frames.
- V60 (from its verdict, not for this alone): "Stay dry?" and "Or share?" touch the bird's crest.

## Checks

- V66: `look.py` flags nothing. One-a-second and hook sheets looked at before the last change to the top floor, which
  was checked in stills and frame strips. Strips of the screams, the lights dying, the turn, the door closing, and
  the end, every second to fourth frame. ruff and codespell pass.
- `pre-commit run --all-files`: every hook passes but `clippy` and the pixelflux Python one, which cannot build here
  (`libudev` is not installed). No Rust was changed.
- The claim is the one V55 and V60 make; the live page was not opened.
- Not checked: playback at speed or on a phone, and the sound by ear (only measured).

## From other seats

- Sound designer: mix V66.
- Gatekeeper: judge V66.

## For Gus

Nothing.
