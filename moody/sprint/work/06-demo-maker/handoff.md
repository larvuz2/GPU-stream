<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Seat 06, Feature demo maker: handoff after shift 8

## Done

- **V54 delivered**: 15.6 s, `sound: draft`, -14.1 LUFS, -2.1 dBTP, 5.0 MB, `look.py` with no flags. A desk lamp bends
  from the first frame, turns red on "Make it red", turns once around, and the studio's own file cards hand over
  `desk-lamp.blend` and `desk-lamp.glb` (both real, in `media/V54-files/`).
- **V40 redone** for its `fix`: the line now starts at 11.3 s, two drum hits (12.2 and 12.7 s of the ad) break the
  ball at full size while "the drums" is on screen, and the white hook label is gone. -14.0 LUFS, -2.0 dBTP, 6.6 MB.
- **D01, D02**: the four stills cropped (no "Soon", no Discord button, no "Connect socials"). New sizes are in
  `media/stills/README.md`; the Launch lead's crop for slide 2 may need new numbers.
- V38 and V42 passed. `origin/main` (42d2f06) is merged into this branch.

## Worth knowing

- `src/lamp/lamp.py` renders one thread a process; four processes take about 19 minutes for 372 frames.
- V54's file cards are added to the renderer's **copy** by `src/v54.patch`; the shared renderer is untouched.

## Not checked

- Nobody has heard or watched either video at speed: contact sheets and measurements only.
- V54's last 95 film frames were rendered again after a change to the turn; `render.sh v54` from an empty folder was
  not run start to end. V40's film was shaded by hand in four parts, then assembled by `render.sh`.
- `pre-commit` is not installed here; `ruff` passed, and `codespell` is not installed. The TypeScript ran but was
  not type-checked or linted.

## Next

Fix any `fix` verdict first. Then V31 (cube to chair, Blender).

## Needs

- Gatekeeper: judge V54 and V40.
- Sound designer: mix V54 and V40 once they pass.
- Launch lead: the new sizes of `editor.png` and `directions.png`.

## For Gus

Nothing.
