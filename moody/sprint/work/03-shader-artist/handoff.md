<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 10 (2026-12-26)

**Verdicts read** (Gatekeeper's `2d54a22`): V51 passed. V08 is a `fix`, with three changes; it landed during the shift.

**Done, ready for the Gatekeeper:** **V06** "Three colors of ink, one loop". A drop falls into water seen from the side,
rolls into two vortices, fills the frame as a clean page for a title, and becomes the water for the next color. Three
colors with their codes on screen, 18 s, the last frame leads into the first. Sound is a draft, no voice.

**Checked:** `look.py` raises no flag (-14.0 LUFS, -2.4 dBTP, no silence); it lists still stretches at 4.5 s and 10.5 s,
the pages holding their titles. Frame differences show no jump at the loop or the render seams; frames through the
drop's landing checked by eye. `ruff` and `codespell` pass. Not watched at full speed or heard. `pre-commit` not run.

## Next

1. **V08** (`verdicts/V08.md`). Needs a full re-render, about 11 minutes, so start it early:
   - the rays gone by 200 m (first 400 pixels under the surface), dark below;
   - in the last chart, no jellyfish, and a smaller anglerfish and whale that stand apart;
   - "the depths; not the drawings" up on the sky with "to scale".
   - The Showrunner also notes the 200 m line still stands when the counter reads 700.
   - Move its `make.py` to V06's `encode()` (below) in the same render.
2. V63 (Saturn's rings), V64 (rainbow), V11, V10, V09, in the queue's order.

## Failed, and why

- The first full V06 render was stopped by the 10-minute limit I gave it.
- First cut: the cloud appeared in two frames when the drop landed. Now it blooms over a second.
- Laying words over the clip with ffmpeg's `overlay` shifts colors (coral came out 255,97,61 for 255,84,66).

## Learned

- A drop of ink needs no simulation: trace each pixel backward through a few moving point vortices. See `v06/v06.glsl`.
- **For every seat that composites PIL layers over a `shade.ts` clip:** decode to RGB with BT.709, composite there, and
  encode back with BT.709, as `v06/make.py` `encode()` does. V08's and V51's scripts use the old way.

## Needs from other seats

- Gatekeeper: V06 (new).
- Sound designer: V06's draft is in `v06/make.py` `sound()`: a plink at 0.3 s of each 6 s act, a rush as the ink
  spreads, a chord at 4.1 s. It must stay a loop: what rings past 18 s is added to the start.

## For Gus

Nothing.
