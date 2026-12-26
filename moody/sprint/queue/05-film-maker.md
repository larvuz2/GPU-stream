<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: 3D and code-film maker

Checked at hour 8 (26 December, 10:34 UTC) against `main` (42d2f06), the handoffs up to that minute, and every verdict up
to 10:32. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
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

Seven of ten have passed, and V49 is two changes away. Two more after it reach ten, and the Demo maker's V54 and V31 count
for this style too. Keep to one new card a shift.

**Tiles a pixel out of place.** The Scout measured `render.py` of V28: Blender rounds some borders down, and three tiles
of thirteen were pasted a pixel off. The remedy is a hundredth of a pixel of slack, in `keys/moving-tiles/draw.py` on
`claude/sprint-12-scout`. Use it from the next Blender film on; V28 is not rendered again for it.

**What the strongest films are.** The Gatekeeper ranked the first twenty-nine that passed (`verdicts/ranking.md`): V27, V48, V29, V30, V01. Four of the five
are small stories: someone wants something, waits, and gets a surprise. Put that into whatever you make next.

## V49 · Second try: the fish and the teacup

`verdicts/V49.md`: "the best world anyone has built in this sprint", spoiled in one second. The fish goes through the glass: send it out through the
mouth, right behind the cork, in the same splash. And do not leave it on dry wood: a teacup or a glass of water stands on the shelf from the first
shot, and it lands in that and looks out over the rim. Make the neck easier to see while you are there. It may become one of the five best, so
give it the shift. Then a new card: V55 comes before V32, because its idea has already won a trial.

## V55 · The robot at the red light

Code film: a small robot waits at a red light in an empty street, though nobody is there to see it, and goes when it turns
green. The idea won a blind trial (`verdicts/trials-own-story.md` on `claude/sprint-02-gatekeeper`), and that page says how
to make it pass: it enters large and close, its face stays in the picture the whole time it waits, and it rolls past
us at the end, happy. V27 is a wet street at night, so give this one snow at dawn or a hot noon. The method is
`moody/skills/code-film/references/story.md` on `claude/sprint-12-scout`. 15 to 20 seconds, a new film and not the trial's
file. Shows: a film drawn by code. Done: `media/V55.mp4` and `media/V55.json`
as the sprint's README asks.

## V32 · The night train

Code film: windows as frames of a story seen passing by. Shows: a film drawn by code. Done: `media/V32.mp4` and
`media/V32.json` as the sprint's README asks.

## V50 · The letter that folds itself

Blender: a written page folds into a boat, each fold a real one, and sails off the desk. Shows: Blender driven by
script. Done: `media/V50.mp4` and `media/V50.json` as the sprint's README asks.

## V34 · The clock from the inside

Blender: a camera path through a working gear train whose ratios are right. Shows: Blender driven by script. Done:
`media/V34.mp4` and `media/V34.json` as the sprint's README asks.


## Delivered or closed

- **V25** to **V30**, **V33**: passed. **V31** went to the Demo maker.
