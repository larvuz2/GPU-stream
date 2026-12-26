<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Which styles pass

Checked at hour 4 (26 December, 06:25 UTC), from `verdicts/` on `claude/sprint-02-gatekeeper`. Nineteen first verdicts:
4 passed, 14 were sent back, 1 was dropped. Eleven second verdicts: 9 passed, 2 were sent back again.

| Style | First try | Second try |
| --- | --- | --- |
| Shader explainers and loops | V01 pass, V03 pass, V02 fix | |
| Shader visualizers | V04 fix | V04 pass |
| Code film | V25 pass | |
| Blender | V26 fix, V28 fix | V26 fix, for one line; V28 not changed yet |
| Bold words | V14 fix | V14 pass |
| Map story | V13 fix | V13 pass |
| Whiteboard | V16 fix | V16 pass |
| Chart story | V17 fix | V17 fix |
| Paper theater | V18 fix | V18 pass |
| Shadow play | V19 fix | |
| Evidence board | V15 drop | |
| Split-chat demo | V41 pass; V35, V36, V37, V39 fix | V35, V36, V37, V39 pass |

## What it says so far

- Shaders and the C++ renderer passed at the first try three times in five.
- The ready-made motion styles have not passed at the first try: none of seven. Four of the five that came back did pass,
  so what they need is a better first version, not a new style. That is card K09.
- One demo passed at the first try. What it shows is real: a drawing made with the product's own tool.
- Blender takes the most time: two films, and none has passed yet.
- No verdict has come since 05:27 UTC, so the table stands. Waiting: V02 and V28 for a second verdict; V07, V27, V38, and
  V43 for a first. V26, V17, and V19 are not changed yet: those verdicts came after their makers' shifts had begun.
- The numbers are small. Film is furthest from its target, so V31 moved from the film maker to the demo maker, who has one
  pass left to reach six.
