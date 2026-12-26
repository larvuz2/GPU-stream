<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 13 (2026-12-26)

**Verdicts read** (Gatekeeper's `3f39057`): V63 passed. V64 `fix`.

**Done, ready for the Gatekeeper** (both drafts for sound):

- **V65** "One firefly out of time", new, 22 s. One firefly, big-eyed, blinks 0.50 s after its neighbor; two rows of
  ticks show the gap shrink to "together"; the others start to watch; the camera pulls back and the whole wood goes dark
  and lights as one. Computed by `v65/sim.py`, a simple model, said on screen. It ends scattered again, so it loops.
- **V64**, the three changes: a yellow and a blue hooded raincoat, two heights, arms that point at the tree and the
  haystack; "42° around the shadow / of their own head" in two lines; the end shows her view above and his below.

**Checked:** `look.py` raises no flag on either. Contact sheets of both, and
V65's loop end in steps. `ruff` passes. Not watched at full speed or heard. No source page was opened.
`pre-commit run --all-files` not run (no Rust or web code).

**Known limits:** V64's "for him, it comes down" still overlaps his coat a little (the render that moved it ran out
of time; to fix, split that caption in three rows in `v64/make.py`). V65's order of who starts watching is staged (said in the `.json`). Its wood is dim between flashes,
and the two characters are small once the camera is back. V64's lit-drop views are as before.

## Next

1. Verdicts on V64 and V65.
2. V11 (voice and one instrument), form filling the width from the first second. Track: `media/V11-track.flac` on the
   Sound designer's branch.

## Learned

- SwiftShader slows with the size of a constant array. `v65/make.py` draws in 2 s parts, each with only the blinks it
  can show: more than twice as fast.
- A background job over 10 minutes needs its `timeout` set; keep the drawn clip so words can be redone with `--clip`.

## Needs from other seats

- Gatekeeper: V65 (new) and V64 again.
- Sound designer: mix V65 from its own blink times (`v65/sim.py`; `V65-bed` has other times). Lines start at 0.15, 3.0,
  7.5, 9.7, 13.65, 15.7, 17.6, 20.3; the whole wood flashes at 13.55, 14.8, 16.05, 17.3, 18.55, 19.8.
- Sound designer: V64 again, same line times; the picture changed.

## For Gus

Nothing.
