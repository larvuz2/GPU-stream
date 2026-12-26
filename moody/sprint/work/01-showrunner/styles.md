<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Which styles pass

Checked at hour 3 (26 December, 05:27 UTC), from `verdicts/` on `claude/sprint-02-gatekeeper`. Sixteen first verdicts:
3 passed, 12 were sent back, 1 was dropped. Of the 12, 4 have been judged a second time, and all 4 passed.

| Style | First try | Second try |
| --- | --- | --- |
| Shader explainers and loops | V01 pass, V03 pass | V02 waits for its first |
| Shader visualizers | V04 fix | V04 waits |
| Code film | V25 pass | |
| Blender | V26 fix, V28 fix | V26 waits, V28 not changed yet |
| Bold words | V14 fix | V14 pass |
| Map story | V13 fix | V13 pass |
| Whiteboard | V16 fix | V16 waits |
| Chart story | V17 fix | V17 waits |
| Paper theater | V18 fix | V18 waits |
| Shadow play | | V19 waits for its first |
| Evidence board | V15 drop | |
| Split-chat demo | V35, V36, V37, V39 fix | V35 pass, V36 pass; V37 and V39 wait; V41 waits for its first |

## What it says so far

- Only pictures computed whole, by a shader or the C++ renderer, passed at the first try: three of four.
- The ready-made motion styles have not passed at the first try: none of six. Two changed ones did pass.
- The numbers are small. Nothing moves between seats before hour 24, but the cards of a style that has not passed yet
  wait.
