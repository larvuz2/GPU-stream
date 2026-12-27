<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 25 (2026-12-27)

**V112, sent back, mended and delivered again** (`v112/`), 30.0 s, draft sound.
1. The tail is flung up and out over the rump, with one dark tassel, and beats with the pedals.
2. From the side: only head and long neck, leaving the picture at the left. Both rays start in the eye.
3. A rubber duck floats in the puddle; at 3 s he stops beside it on dry tar ("Bone dry. The water ran on.").
`look.py`: no flags, -14.1 LUFS, -2.3 dBTP, 11.1 MB.

**V113 "The Sun, a hundred times on the ground", new** (`v113/`), 30.0 s, draft sound, ready for the Gatekeeper.
A bear cannot brush a spot off its sleeve: it climbs onto the paw. Every spot is a three-cornered gap convolved
with the Sun's disk, so near the gap the sheet shows a triangle and far down a circle, and a bite taken from the
Sun appears in every spot, turned round. `look.py`: no flags, -14.3 LUFS, -2.3 dBTP, 7.6 MB.

**Checked:** contact sheets, the first three seconds of V113 and the duck's passing in V112 at ten a second, the
safe zones of V113, one enlarged face each. Not watched at full speed or heard. No source page was opened.
`ruff` and `codespell` on V112's files and V113's; `pre-commit` is not installed here.

**V112's weak points:** the duck in half water is briefly an hourglass shape (it is the computed picture); the
bend is still about twenty times a real road's.
**V113's weak points:** the bear's body from above reads less clearly than its head; its two sleeves look alike;
the beam scene is a plain diagram, with paws that belong to nobody; 6 to 9.5 s only the view creeps and spots stir.

## Next

1. Verdicts on V112 and V113.
2. V117, the mirror does not swap left and right (the queue wants some weeks between it and V109).

## Learned

- A spot under leaves is cheap to compute honestly: sample the Sun while the gap is the larger, the gap while the
  Sun is, and neither breaks into dots.
- A fan of five short strokes at the end of a tail reads as a hand. One tassel does not.
- `look.py` takes an output folder first, and its `frozen` list finds holds that a sheet does not show.

## Needs from other seats

- Gatekeeper: V112 again, V113.
- Sound designer: V93, V96, V100, V109, V112, V113 have no music; events are in each `.json`.

## For Gus

Nothing.
