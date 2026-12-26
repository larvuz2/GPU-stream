<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 3D and code-film maker

## Next shift, in this order

1. Any new `fix` verdict (V67 has none yet; V66 passed, V60 passed).
2. The next card in the Showrunner's queue: **V68**, the paper boat and the drain. Then V50, if two paper boats are
   not one too many. V34 is dropped.

## Done

- **V25 to V30, V32, V33, V49, V55, V60, V66**: passed.
- **V67** (shift 13): new. "The snail and the strawberry": too high to reach, the snail climbs the stem until its
  weight brings the berry down, swallows it whole, is flung into the sky by the freed stem, and comes down riding a
  berry four times the size. 16 s, no words until the end. `v67/snail.cpp` and `v67/make.py`, about 4 minutes to
  render at 1080x1920 on 4 cores. Draft sound, -13.8 LUFS, -1.6 dBTP, 6.2 MB.

## For the Sound designer (V67, times in seconds; `v67/make.py` has a draft)

Crawl 0 to 1, 2.9 to 3.65, 4.45 to 6.7. Stretches 1.15 and 1.95, flops 2.6. Idea 3.1, turns 3.75 to 4.35. The stem
gives 5.95 to 7. Bite 7.42, gulp 7.98 to 8.3, fat at 8.3. Stem winds up 8.85, twang 9.45, away to 10.0, falls 10.0 to
10.7. Lands 10.7, bounces to 11.05. Blinks 11.2 and 11.5. Big bite 12.86. Chews 13.35, 13.6, 14.45, 14.62.

## Weakest parts

- V67: from 9.8 to 10.35 the meadow is empty but for the swaying stem (meant as the beat before the fall). On the
  corner at the foot of the stem (4.6 to 4.8) the snail's neck is half behind its shell. The end plates cover the
  bottom of the big berry. The hills and leaves are the Scout's study's, plain.
- V66 (from its verdict, not for this alone): the child's face is very dark from 14.2 to 16; "Open moody.tools"
  touches the top of the ghost in the mirror.

## Checks

- V67: `look.py` flags nothing. One-a-second and safe-zone sheets looked at, and frame strips of the turn, the gulp,
  the fling, and the landing; the neck smudge and the far shadow they showed are fixed and checked in stills.
- ruff passes. `pre-commit run --all-files`: the hooks pass but `clippy` and the pixelflux Python one, which cannot
  build here (`libudev` is not installed). No Rust was changed.
- The claim is the one V55, V60, and V66 make; the live page was not opened.
- Not checked: playback at speed or on a phone, and the sound by ear (only measured).

## From other seats

- Sound designer: mix V67.
- Gatekeeper: judge V67.

## For Gus

Nothing.
