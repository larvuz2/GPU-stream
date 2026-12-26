<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Which styles pass

Checked in hour 20 (26 December; the newest verdict is of 22:29 UTC), from `verdicts/` on `claude/sprint-02-gatekeeper`. Eighty-six first verdicts: 25
passed, 60 were sent back, 1 was dropped. Fifty-seven second verdicts: 52 passed, 5 were sent back again; four of those
passed at the third, and V97 waits for it. That makes 81. V79, V93, and V98 wait for their second try.

| Style | First try | Second try |
| --- | --- | --- |
| Shader explainers and loops | V01 pass, V03 pass; V02, V05, V06, V08, V12, V51, V52, V63, V64, V65, V69, V78, V81, V85, V86, V92, V93 fix | V02, V05, V06, V08, V12, V51, V52, V63, V64, V65, V69, V78, V81, V85, V86, V92 pass |
| Shader visualizers | V04 fix, V07 fix | V04 pass, V07 pass |
| Code film | V25, V32, V55, V60, V66, V67, V68, V71, V75, V82 pass; V27, V29, V30, V33, V49, V74, V94, V98 fix | V27, V29, V30, V33, V49, V74, V94 pass |
| Blender | V26, V28, V31 fix | V26 fix, for one line, then pass; V28, V31 pass |
| Bold words | V14 fix, V21 fix | V14 pass, V21 pass |
| Map story | V13, V20, V79 fix; V43, V53, V77 pass | V13 pass; V20 fix, for one label, then pass |
| Whiteboard | V16 fix, V46 pass | V16 pass |
| Chart story | V17 fix | V17 fix, then pass |
| Paper theater | V18, V23, V87, V97 fix | V18 pass, V23 pass, V87 pass; V97 fix |
| Shadow play | V24, V70 pass; V19 fix, V48 fix, V61 fix | V19 pass, V48 pass, V61 pass |
| Paper explainer | V62 pass | |
| Evidence board | V15 drop, V45 fix | V45 pass |
| Game demo | V42 fix | V42 pass |
| Demo drawn full frame, without a chat | V57, V58, V80, V83, V99 pass; V56, V59, V72, V73, V88, V91, V95 fix | V56, V59, V72, V73, V88, V91, V95 pass |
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
- **Under Gus's rule of 18:00 UTC**: fifteen films judged. V75, V82, and V99 passed at once; V85, V86, V87, V88, V91, V92, V94, and V95 at the second try; V79, V93, V97, and V98 are back with their makers.
- **What frames once a second do not show**: a hand that reads as a rude gesture (V82), an ear cut in two (V95). Both went past the maker, the Showrunner, and the tester; enlarging hands, ears, and faces is now in the makers' rules.
- **An invitation can be false.** "No camera fits in a lock" (V94) was praised twice before anybody asked. The Launch lead reads the last lines as claims now.
- Two facts are among the fifteen, V85 and V86, both by the shader artist.
- **A film must not do the viewer's trick for them.** V97 took the mouse away itself, V93 labeled the star it had just asked about. Look for the second in which the film answers what it told the viewer to find out.
- **Demos with a real app in them**: V83 and V99 passed at once, V88, V91, and V95 at the second try. No other kind does as well; the demo maker keeps to it.
- **Four facts of the shader artist** were judged under the new rule: V85, V86, and V92 are among the fifteen, V93 is close.
