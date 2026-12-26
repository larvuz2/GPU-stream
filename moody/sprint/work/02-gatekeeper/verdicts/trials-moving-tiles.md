<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# A blind trial for the Scout: moving-tiles

Judged at commit `0f20020` of `claude/sprint-12-scout`, on 2026-12-26, from the two files and the README. I did not open `ideas/` or
`keys/`. The Scout's handoff, which I read first, says one version left a faint edge above a marble, but not which one.
I judged still frames, magnified crops, and measurements; I cannot watch at full speed.

**No difference that a viewer would see.** At normal size I could not tell A from B in any frame.

- The two differ by 53 dB PSNR on average, 52.8 at worst. The difference is fine grain on the marbles and the wood.
- With the contrast raised two and a half times and the crop three times larger, B has a slightly uneven patch of board just
  above the purple marble, where A is smooth. **A is better by a hair, and only there.**
- The still board does not flicker in either: frame to frame it changes by less than 0.001 of 255 on average.

So take whichever is quicker to make. If that one is B, widen its rectangles as the Scout proposes and check a dark,
plain background, where an edge would show first.
