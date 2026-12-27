<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Which styles pass

Checked in hour 41 (27 December; the newest verdict on a picture was pushed at 18:53 UTC), from `verdicts/` on `claude/sprint-02-gatekeeper`. A hundred and fifty-nine first verdicts: 34
passed, 124 were sent back, 1 was dropped. A hundred and twenty-four second verdicts: 109 passed, 15 were sent back again; all fifteen passed at the third. That makes 158. None of the judged is open; V169 has not been judged.

| Style | First try | Second try |
| --- | --- | --- |
| Shader explainers and loops | V01, V03, V96, V113 pass; V02, V05, V06, V08, V12, V51, V52, V63, V64, V65, V69, V78, V81, V85, V86, V92, V93, V100, V109, V112, V117, V125, V126, V133, V135, V137, V138, V139, V154, V160, V163, V146 fix | V02, V05, V06, V08, V12, V51, V52, V63, V64, V65, V69, V78, V81, V85, V86, V92, V93, V100, V109, V112, V117, V125, V133, V135, V137, V138, V154, V163, V146 pass; V126 fix, then pass; V139 fix, for one line of the shader, then pass; V160 fix, for the place of one caption, then pass |
| Shader visualizers | V04 fix, V07 fix | V04 pass, V07 pass |
| Code film | V25, V32, V55, V60, V66, V67, V68, V71, V75, V82, V102, V129, V157 pass; V27, V29, V30, V33, V49, V74, V94, V98, V105, V90, V110, V114, V118, V121, V124, V128, V141, V147, V148, V149, V144, V161, V162, V168 fix | V27, V29, V30, V33, V49, V74, V94, V98, V105, V90, V110, V114, V118, V121, V124, V128, V141, V147, V148, V149, V144, V161 pass; V162 fix, for one picture, then pass; V168 fix, for one picture, then pass |
| Blender | V26, V28, V31 fix | V26 fix, for one line, then pass; V28, V31 pass |
| Bold words | V14 fix, V21 fix | V14 pass, V21 pass |
| Map story | V13, V20, V79, V120, V140, V151, V164 fix; V43, V53, V77, V108 pass | V13 pass; V20 fix, for one label, then pass; V79 fix, then pass; V120, V140, V151 pass; V164 fix, for one picture, then pass |
| Whiteboard | V16 fix, V46 pass | V16 pass |
| Chart story | V17, V89 fix | V17 fix, then pass; V89 pass |
| Paper theater | V18, V23, V87, V97, V101, V106, V123, V132, V150, V145, V167, V170 fix | V18 pass, V23 pass, V87, V101, V106, V123, V132, V150, V167, V170 pass; V97 fix, then pass; V145 fix, for one sleeve, then pass |
| Shadow play | V24, V70, V116 pass; V19 fix, V48 fix, V61 fix, V127 fix, V134 fix, V156 fix | V19 pass, V48 pass, V61 pass, V127 pass, V134 pass, V156 pass |
| Paper explainer | V62 pass; V136 fix | V136 fix, for two lines of text, then pass |
| Evidence board | V15 drop, V45 fix | V45 pass |
| Game demo | V42, V104 fix | V42, V104 pass |
| Demo drawn full frame, without a chat | V57, V58, V80, V83, V99, V143, V166 pass; V56, V59, V72, V73, V88, V91, V95, V103, V107, V111, V115, V119, V122, V130, V131, V142, V152, V153, V155, V158, V159, V165 fix | V56, V59, V72, V73, V88, V91, V95, V103, V107, V111, V115, V122, V130, V131, V142, V152 pass; V119 fix, for one line, then pass; V153, V155, V158, V159, V165 pass |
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
- The five strongest are small stories (V27, V32, V71, V48, V60), four of them code films. Ten of the first fifteen are stories, so facts (V77, V20, V69, V81) stand beside them in the queues. Now four of the fifteen are facts. Map stories passed four times of eleven at the first try, code films thirteen of thirty-six. Weakest: V38, V39, V17, V07, V04.
- **Since 17:52 UTC Gus keeps every style**, so nothing below is a stop any longer, only a record of what ranked low with us. The chart story comes back as V89.
- Loops without anybody in them were stopped too: V09 and V10 are dropped, V06 is the one we need. So are visualizers (V11), and split chats: V72 and V73 make V41 and V37 again without one.
- The numbers are small. At hour 24 no style is stopped, by Gus's word; the queues lean to code films, to facts with somebody in them, and to demos of a real app.
- **Under Gus's rule of 18:00 UTC**, V75, V82, V96, V99, V102, V108, V113, V116, V129, V143, and V157 passed at once; the rest at the second try, V79, V97, V119, V126, V139, V145, and V160 at the third (V136 too).
- **What frames once a second do not show**: a hand that reads as a rude gesture (V82), an ear cut in two (V95). Both went past the maker, the Showrunner, and the tester; enlarging hands, ears, and faces is now in the makers' rules.
- **An invitation can be false.** "No camera fits in a lock" (V94) was praised twice before anybody asked. The Launch lead reads the last lines as claims now.
- **Facts told as stories now enter at once**: V105 (the spaghetti) at 6, V102 (butter side down) at 7, V98 (the falling cat) at 8, V92 at 9, V93 at 14, each when it came in. Each gives the viewer something to do or to look for the same day, and each has somebody in it. That is the kind to make in the second half.
- **A film must not do the viewer's trick for them.** V97 took the mouse away itself, V93 labeled the star it had just asked about. Look for the second in which the film answers what it told the viewer to find out.
- **Demos with a real app in them**: V83 and V99 passed at once, V88, V91, V95, V103, V107, and V111 at the second try. No other kind does as well; the demo maker keeps to it.
- **Four facts of the shader artist** were judged under the new rule: V92 is among the fifteen, V93, V85, and V86 are in line behind it.
- **A proof in one move, without a cut**: V104 entered the fifteen at 7, the highest of any demo, because one walks out of the trick and sees it. A drawing that explains comes after that.
- **Bodies seen from a new side fall apart**: the camel of V112 from the side, the sleeves of V120 when they bend, the arms of V104 near the wall. Turn a figure once, alone, before the film is built on it.
- **Stories written before they were drawn** (`stories.md`) have done best of all: V82 (4), V114 (6), V90, and V75 are among the fifteen. V121 (9) was built by the same pattern: the cause stands in every picture, and nobody mentions it. So four more are cards now.
- **"Chat" is not a verb that turns things into films.** "Chat its wait into a cartoon" was called unclear or gibberish in eight readings of eight (`t43.md`: four machine readers, four films). The makers' rule of 18:00 UTC, a line never used before, had pushed them there. Since 04:27 UTC a line says "describe it" or "type it", and K33 has tried it: 32 readers of 32 know what to do, but not where the chat is.
- **The gag that explains everything before it**: V116 opens an eye at 7 s, and a hill was an elephant all along. V121 does the same with a plane on a board. Both entered the fifteen.
- **The act itself is left out.** The last five sent back share one fault: the thing the story turns on is not seen to happen. A bottle leaves an empty hand and a mast flies by itself (V128), a door does not open and a curtain vanishes (V126), the block is missing while it is carved (V119), the hand is in the air while the words say it is in the water (V123). List the acts of a film first, and look at each one at ten frames a second. V123 and V128 passed as soon as it was shown.
- **What somebody wants must be seen before what they do.** V126's lamp shuts its eye to see a star, but no star shows before the lid falls, so four readers in two rounds saw a lamp dozing off (`t45.md`, `t46.md`). It passed as that other story.
- **A question asked aloud wants its answer.** V125 asks "so why is it warm?", and never says: both readers name that first. If the reason cannot be said truthfully, ask what happens next instead.
- **The world moves and the people stand.** V110, V131, and V133 came back in one hour for the same reason: two children in one pose for half the film, a woman whose coat and frown never change, a girl who sits alike from 11 to 17 s. In V134 and V118, which passed that hour, the bodies push, bend, and carry. Give each turn of a story its own pose before drawing anything else.
- **Waiting for the verdict pays.** V134 was drawn, judged three times, and passed within one shift, because maker and Gatekeeper read each other's branches. But two renders, of V118 and V134, were made minutes before the verdict they should have answered: fetch it before rendering again.
- **The change that was asked for is what brings a film in.** V133 entered the fifteen at 7, V131 the demos at 2, and V106 stands right behind the fifteen, each with all three changes made in one render. V124 was rendered before its verdict was read, and answered one of three.
- **A thing nobody recognizes cannot surprise.** Two notepads drawn as colored ribs are an accordion (V124). Show the thing once as everybody knows it.
- **Two views of one moment have to agree**, for the second one is the proof (V135).
- **A last line can be new to the last word and still be the old one** (V122). `ledger.py` compares words; only a reader sees the shape.
- **None of the last four passed at once** (V138, V140, V141, V142), and two of them passed within the same shift, V140 and V141, because the maker waited for the verdict and rendered again. In each the idea was praised, and what was missing was the act or the time for it: who lifts whom (V138), how two enemies make up (V140), how the idea of the table is had (V141), when one man becomes the other (V142).
- **Readers before the drawing** cost minutes and have changed five cards of the last twelve (V140, V141, V147, V150, V151). What they foresee is the end one should not have.
- **The surprise has to be the best-drawn thing in the film.** V152 hides a real bear behind a painted one, and the real one was smaller, without legs or a floor; V148 saves a moth's life, and the moth sat where no cymbal could reach it. Draw that one picture first, large and alone. V148 and V138 passed within one shift, since both makers waited for the verdict and did all three changes.
- **Seats start together, so a card is dropped too late**: V150 was begun four minutes before its card went. The queues are pushed in the first two minutes of a shift now.
- **What passed at once in hour 33** (V143) had its app's move as the turn of the story, a wish seen in the first second, and a second payoff that was new. The two that passed at their second try ended on a new picture as well: a coin laid in the open hand (V137), a child who waves back (V149). None of the three repeats its payoff.
- **None of the four of hour 34 passed at once** (V136, V147, V153, V154), and in two of them the film cut away from the face it had been waiting for: the snail that never hears her (V153), the man who never decides (V147). V147 passed nine minutes after its first verdict, V153 and V154 in the next hour.
- **A caution can be true and still be said backwards.** "Around midday, that's only roughly" (V136) went from the Launch lead's own note through the card, the maker, and the Gatekeeper, until the Launch lead read it again as a stranger would.
- **The thing the story hangs on was hidden or wrong in all three of hour 36's first verdicts**: a forearm lies over the missing button (V144), the egg that must stay still has turned (V145), and the captain does not see his boot (V139). Before delivering, name the one object the story hangs on, and look at every frame it is in.
- **A head that turns can tear.** The penguin's face in V139 was a flat white bar for a few frames at each turn, in three renders. The Gatekeeper found it frame by frame, and says it was passed over twice.
- **V157 passed at its first delivery** because the Gatekeeper had looked at a draft, and two fresh readers had told its story back, before it was delivered. Push a draft early in the shift and say that it is one: the changes then cost no verdict.
- **The turn of the story is where the drawing breaks**: arms stay behind when she goes, and she is suddenly there when she comes back (V156); two people embrace through a cake (V160). Entrances, exits, and embraces are the frames to look at one by one.
- **None of the four of hour 37 passed at once** (V159, V161, V163, V164), and each was praised for its idea. In three of them the one picture that proves the point could not be read: feet that shrink along a trail that shrinks anyway (V161), a sea called empty that is full of animals (V164), and seven steps drawn in two rows (V159). In V163 the call that fails is so small that the one that works means less. Before drawing, write down which picture proves the point, and what in it must not change.
- **None of the three of hour 38 passed at once** (V162, V165, V167), and in each the fault sits in a change from one picture to the next: two men in one coat for half a second (V165), a color that carries the story and is gone after a cut (V167), a lantern that explains the end and hangs unseen at the edge (V162). A sheet of one frame a second shows none of the first kind.
- **The wrong hand said "Hot!"** (V167): the words were checked, and the picture said the opposite. Read the claim against the picture, not only against its source.
- **The three sent back in hour 37 with three changes each all passed in the next shift**, and V164 with one picture more. Nobody argued, and nobody rendered twice for one verdict.
- **V166 passed at its first delivery**, as few demos do: the app's move is the turn of the story, as in V143, and it is shown twice. Three of the four of hour 39 came back (V146, V168, V170), each for the picture the story runs toward: a jumper that is held and not worn (V170), a last row made of the wrong people (V168). V146 came back because its hero looked like somebody else's: ask of every new figure whom it reminds one of, before it is drawn twice.
- **A last render can still break something.** V168's new row was right, and one of its people stood on a baby. After every change, look again at whoever stands beside what was changed.
- **Both films of hour 40 passed at the second try, with every change made in one render** (V146, V170). V170's maker looked again after the pass, and gave one second more to all eight socks; it was just what the tester's readers had missed.
- **A sound can carry a joke and not reach a phone.** V146 is silent but for a snore when the two stand nose to nose, and a small speaker played none of it: a thump in the recording had taken the level. Where a turn hangs on a sound, measure it above 350 Hz.
