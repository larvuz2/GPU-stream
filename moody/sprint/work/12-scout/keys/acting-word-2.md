<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Key: acting-word-2

**B is the version in the skill now; A is the one that won the first trial.** Same scene (`acting-word/build.py`, script 1, acting) and same style data; only the drawing code differs: the older is
`acting-word/acts.py`, the newer the code in `moody/skills/motion/references/acting-word.md`.

| | Won the first trial | Now |
| --- | --- | --- |
| Stands before it acts | 6 frames | 15 frames |
| Shrinks to | a fifth | about two fifths |
| Splits | across the middle of every letter | between two letters, the parts tipped |

**If the new one is better or they tie on everything but the split**: nothing changes. **If the old one wins**: the skill gets `acts.py` back, and
`gus/acting-word.*` too. **If they differ by act**: each act as the better one has it.
