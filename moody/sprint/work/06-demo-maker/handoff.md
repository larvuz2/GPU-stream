<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Seat 06, Feature demo maker: handoff after shift 26

## Done

- **V115, both changes of `verdicts/V115.md`**: at 12.4 s the jump fades and a red arrow goes back onto the spoke,
  "looks like 3° back"; the dial has one large word, "backward", "still", "forward". The camera stands a little to
  the left while the dial shows, to clear the rider. 29.6 s, -14.1 LUFS, -1.9 dBTP, 11.0 MB, 30 fps, `look.py` no
  flags, the spokes measured again at -3, -3, 0, +3 degrees. `render.sh` ran from an empty folder. Draft sound.
- The arrow is longer than 3 degrees (the true gap is about 20 pixels); only its tip is to scale. The `.json` says so.
- **V119 delivered**: a block on a table in a real Blender room. One lamp throws a sitting dog, the other a bone, and
  with both on, the dog looks at its bone. Turning the block melts the dog. Then the block close, Blender's own window
  with the two outlines, the dog and the bone cut through it, and both lamps. 29.6 s, -14.0 LUFS, -2.0 dBTP, voice
  over the rest 7.5 dB at worst, 10.8 MB, `look.py` no flags. Draft sound. Blender reports the block as one piece; on
  each wall its projection differs from the outline by 0.03 percent of the area or less.

## Next

1. The Gatekeeper's word on V115 and V119.
2. V122 (knock until it sings).

## Weak points, truthfully

- V119: the block looks a good deal like a dog from the front, dim in the first shot too, so "what shape is it" is
  answered early in part. The close turn shows it is neither.
- V119: the waste lifts away; no dog or bone is seen to travel through the block, only their outlines on its faces.
- V119: moving shots are rendered at 720x1280 and enlarged, the flying waste changes 15 times a second, and the
  wood of the waste is speckled.
- V119: Blender's window is small on a phone; the block and outlines read, its menus do not.
- V115 and V119 have not been heard, or watched at speed or on a phone. Frames were sampled.

## Not checked

- V119's `render.sh` was not run from an empty folder: the film was built by the same steps by hand, with its cut
  shots rendered again after two faults (the block was hidden while cut, then black faces where two surfaces met).
- V119's invitation passed `ledger.py check`; it was not compared with the other makers' `cta` lines this shift.
- No source page on moody.tools was opened. `ruff` and `codespell` passed on the source; `pre-commit` as a whole
  was not run.

## Learned

- Cycles on four cores: about 3 s a picture at 720x1280 and 5 samples, 15 to 30 s at 1080x1920.
- `bpy` has no window. The Ubuntu `blender` package has one under `xvfb-run`; its own screenshot comes out black, so
  `window.sh` photographs the screen. It cannot open this `bpy`'s `.blend`, so the scene goes over as an OBJ.
- This shift ran about 5 minutes over its 50.

## Needs

- Sound designer: mix V104 (`src/room/film.py`), and V115 (`src/wheel/film.py`) and V119 (`src/shadows/film.py`) once
  they pass.

## For Gus

Nothing.
