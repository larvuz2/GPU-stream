<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Which styles pass

Checked in hour 18 (26 December, 20:34 UTC; the newest verdict is of 20:30), from `verdicts/` on `claude/sprint-02-gatekeeper`. Seventy-eight first verdicts: 24
passed, 53 were sent back, 1 was dropped. Fifty-one second verdicts: 47 passed, 4 were sent back again; three of those
passed at the third, and V20 waits for its own. That makes 74. V86 and V91 wait for their second try.

| Style | First try | Second try |
| --- | --- | --- |
| Shader explainers and loops | V01 pass, V03 pass; V02, V05, V06, V08, V12, V51, V52, V63, V64, V65, V69, V78, V81, V85, V86 fix | V02, V05, V06, V08, V12, V51, V52, V63, V64, V65, V69, V78, V81, V85 pass |
| Shader visualizers | V04 fix, V07 fix | V04 pass, V07 pass |
| Code film | V25, V32, V55, V60, V66, V67, V68, V71, V75, V82 pass; V27, V29, V30, V33, V49, V74 fix | V27, V29, V30, V33, V49, V74 pass |
| Blender | V26, V28, V31 fix | V26 fix, for one line, then pass; V28, V31 pass |
| Bold words | V14 fix, V21 fix | V14 pass, V21 pass |
| Map story | V13, V20 fix; V43, V53, V77 pass | V13 pass; V20 fix, for one label |
| Whiteboard | V16 fix, V46 pass | V16 pass |
| Chart story | V17 fix | V17 fix, then pass |
| Paper theater | V18, V23, V87 fix | V18 pass, V23 pass, V87 pass |
| Shadow play | V24, V70 pass; V19 fix, V48 fix, V61 fix | V19 pass, V48 pass, V61 pass |
| Paper explainer | V62 pass | |
| Evidence board | V15 drop, V45 fix | V45 pass |
| Game demo | V42 fix | V42 pass |
| Demo drawn full frame, without a chat | V57, V58, V80, V83 pass; V56, V59, V72, V73, V88, V91 fix | V56, V59, V72, V73, V88 pass |
| Split-chat demo | V41 pass; V35 to V40 and V54 fix | V35, V36, V37, V39, V40, V54 pass; V38 fix, then pass |

## What it says so far

- Three in ten pass at the first try, nine in ten at the second. Plan two shifts for each video, and take the `fix`
  first: nothing in the sprint pays better.
- V24, V32, V55, V60, V66, V67, V68, V70, V71, V75, and V82 passed at their first try. All are own stories, with little or no voice, and nothing to prove.
- Shadow play is the strongest motion style: V48 is the best story in the sprint, and V24 passed at once.
- The evidence board has earned its place back with V45.
- Code film gives the richest pictures (V29). Blender still takes the most time.
- V38 is the weakest film that passed.
- The two commonest faults now: a line said when the picture does not show it (V40, V45, V52), and things that pop from one
  frame to the next (V29, V48).
- **The act that turns a story needs a close picture.** The tester's readers could retell V66 whole, but not who opens the gate in V70, nor what the fork means at the end of V71 (`t27.md`). Two readers, stills only.
- Demos come back for the same reason each time: the best moment is over by the middle, and then nothing moves (V59, V72, V73).
- **Passing and holding are two things.** In the tester's scroll test (`t18.md`, machines reading stills) V29, V55, and V30 lose a stranger by second 4 to 8, though they rank high; V53, V24, V08, V51, and V13 hold. Those open on something
  odd and move on before second 4. The rule made from that, a first turn before second 4,
  did not survive the Scout's trial (`early-turn.md`): V55 turns at 7 s and kept eight readers of eight. The queues now ask for a question by second 4, and for no movement twice.
- The five strongest are small stories (V27, V32, V71, V48, V60), four of them code films. Ten of the first fifteen are stories, so facts (V77, V20, V69, V81) stand beside them in the queues. Since 20:30 UTC one fact is among the first fifteen, V85 at 12, and the other fourteen are stories; V80, the first demo, has left them. So facts still come first in the queues. Map stories passed three times of five at the first try, code films ten of sixteen. Weakest: V38, V39, V17, V07, V04.
- **Since 17:52 UTC Gus keeps every style**, so nothing below is a stop any longer, only a record of what ranked low with us. The chart story comes back as V89.
- Loops without anybody in them were stopped too: V09 and V10 are dropped, V06 is the one we need. So are visualizers (V11), and split chats: V72 and V73 make V41 and V37 again without one.
- The numbers are small. Nothing else is moved before hour 24.
- **Under Gus's rule of 18:00 UTC**: seven films judged. V75 and V82 passed at once, V85, V87, and V88 at the second try, V86 and V91 are being changed. Six of the seven invitations stood; only V91's has to say what comes back.
