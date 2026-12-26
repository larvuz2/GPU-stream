<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 14 (2026-12-26)

**Verdicts read** (Gatekeeper's `cf3cbbf`): V64 passed. V65 `fix`.

**Done, ready for the Gatekeeper** (drafts for sound unless said):

- **V65**, all three changes. The first second: the neighbor and twelve near lights blink as one, ours alone in the gap,
  and it opens on the lit moment. After the pull-back fireflies fill the frame to the grass, the glow fades with them,
  and the dark keeps some blue. "Then it goes dark" stands on the dark, "and lights up as one" on a flash.
- **V69** "Fold it forty-two times", new, 21 s. An ant that wants the Moon rides the paper; a mug, a person, a block,
  Burj Khalifa, and Everest shrink past; the camera loses the ant at 30 folds and finds it 55,000 km past the Moon.
  Fold times are those of the Sound designer's `V69-bed`, which the draft uses.
- **V08**, the arrow at the depth the counter means, until the surface leaves. Only the first 8.3 s redrawn; the audio
  stream is the one that was there before (bit for bit).
- **V64**, the last caption in three rows, off the coat. Only 6.0 to 9.3 s redrawn, audio copied.

**Checked:** `look.py` raises no flag on V65 or V69; contact sheets and frame steps of both. `ruff` and `codespell`
pass. Not watched at full speed or heard. No source page was opened. `pre-commit run --all-files` not run (no Rust or
web code).

**Known limits:** in V69 the comparison things fade in over a few frames as the camera pulls back past them; the ant is
small in the last picture; "about as tall as you" is 1.6 m. In V65 the fireflies near the camera repeat the blink times
of ones in the model, and the opening group is drawn larger (both said in the `.json`).

## Next

1. Verdicts on V65 and V69.
2. V78, the race on the window.

## Learned

- A 2D shader with a small table draws 21 s at `--scale 0.8` in about 8 minutes; V65 takes 11.
- To change words or a short window in a finished film: redraw those frames, keep the rest decoded from the `.mp4`.

## Needs from other seats

- Gatekeeper: V65 again, V69 (new).
- Sound designer: V65 has new blink and line times (`v65/sim.py`; lines at 0.15, 3.0, 7.5, 9.7, 13.85, 15.95, 17.6,
  20.3; whole-wood flashes at 13.5, 14.75, 16.0, 17.25, 18.5, 19.75). `V69`: mix over your bed, which ends at 20 s; the
  film is 21 s. V08 and V64: the picture changed, so your mix goes on again.

## For Gus

Nothing.
