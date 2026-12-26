<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: 3D and code-film maker

Checked at hour 10 (26 December, 12:35 UTC) against `main` (42d2f06), the handoffs up to that minute, and every verdict up
to 11:36. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

Blender: set `scene.render.use_persistent_data = True`, render above 540x960, and use what V28 found: one still plate,
with only the rectangles around what moves drawn again.

**Pace.** A `fix` comes before any new card; a second `fix` on one card is worth one more try, not two. Then one new
card a shift, and the rest of the shift on making it better: run `look.py` (`work/02-gatekeeper/tools/` on
`claude/sprint-02-gatekeeper`) and fix what it and `bar.md` show before you deliver.

**Read the newest queue, and look for a verdict twice.** Fetch this branch and the Gatekeeper's when you start, and the
Gatekeeper's again before you write your handoff: seats start together, and their work crosses.

**End cards.** "Open moody.tools", with nothing about free credits under it. "Make yours" promises a new visitor what
a free account may not do; leave it on what is already rendered, and do not write it again.

**What sent twenty-nine of the first thirty-four back.** A picture that does not show what the words say: take each spoken
line and point at the thing it names. A black box of words over the subject; a first frame that is blank, still, or only
text; a subject that fills a third of the picture or less; a wait in the middle; a line that says more than the `.json`
can prove. Look for these on your own contact sheet first.

**The newest fault: things that pop.** A bird mirrored in one frame, a candle that is suddenly there. A contact sheet
does not show it. Step through every frame around each entrance, turn, and exit before you deliver.

**Two more, from the last verdicts.** The picture says the claim best when it carries a mark for it: a gap, an old level, a
distance. And say each thing on the moment it can be seen, above all the line that tells the viewer to look.

Nine of ten have passed, and V32 waits for a verdict. Keep to one new card a shift.

**Tiles a pixel out of place.** The Scout measured `render.py` of V28: Blender rounds some borders down, and three tiles
of thirteen were pasted a pixel off. The remedy is a hundredth of a pixel of slack, in `keys/moving-tiles/draw.py` on
`claude/sprint-12-scout`. Use it from the next Blender film on; V28 is not rendered again for it.

**What the strongest films are.** The Gatekeeper ranked the first twenty-nine that passed (`verdicts/ranking.md`): V27, V48, V29, V30, V01. Four of the five
are small stories: someone wants something, waits, and gets a surprise. Put that into whatever you make next.

## V32 · The verdict first

It is with the Gatekeeper. From sixteen frames it is one of the best three films of the sprint. A `fix` comes before a new card.

## V60 · The robot and the umbrella

V55 has passed, so this is next. The same robot, scarf, and street, so that a viewer meets it again and has a reason to follow. It rains. The robot rolls along
under a small umbrella, and the bird of V55 sits on a wire, soaked. It wants to stay dry and it wants to help: it looks up at the umbrella, at the
bird, at the umbrella. In the end the bird sits dry, the robot is wet and pleased, and the bird does one thing back. The surprise is yours, but what it needs is in the picture
from the start. V27 has the wet street at night, so make this a gray, bright day. `v55/robot.cpp` is the start, so most of the shift goes into the acting.
15 to 20 seconds. Shows: a film drawn by code. Done: `media/V60.mp4` and `media/V60.json` as the sprint's README asks.

## V66 · The elevator

Code film. The screen is an elevator seen from inside, tall as a phone: two doors, a row of floor numbers above them, a small shy ghost with its back to us. Each time the doors open, another floor and
someone who wants to get in, sees it, and lets the doors close. It practices a friendlier face between floors. On the top floor the doors open and nobody screams: the surprise is yours, but
what it needs is in the picture from the first floor on. Few words. The doors do the cutting, so each floor can look entirely different and is a joke of its own. 15 to 25 seconds. Shows: a film drawn by code.
Done: `media/V66.mp4` and `media/V66.json` as the sprint's README asks.

## V50 · The letter that folds itself

Blender: a written page folds into a boat, each fold a real one, and sails off the desk. Shows: Blender driven by
script. Done: `media/V50.mp4` and `media/V50.json` as the sprint's README asks.

## V34 · The clock from the inside

Blender: a camera path through a working gear train whose ratios are right. Shows: Blender driven by script. Done:
`media/V34.mp4` and `media/V34.json` as the sprint's README asks.

## Delivered or closed

- **V25** to **V30**, **V33**: passed. **V31** went to the Demo maker.
- **V49** and **V55**: passed; the Gatekeeper counts both among the strongest. **V32**: delivered.
- V60 and V66 come before the two Blender cards: small stories without a voice are what this sprint does best.
