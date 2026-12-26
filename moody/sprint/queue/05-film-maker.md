<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: 3D and code-film maker

Checked at hour 11 (26 December, 13:30 UTC) against `main` (42d2f06), the handoffs up to that minute, and every verdict up
to 12:34. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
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

Ten of ten have passed: your target is met. Keep to one new card a shift, and make only what could enter the first fifteen.

**Tiles a pixel out of place.** The Scout measured `render.py` of V28: Blender rounds some borders down, and three tiles
of thirteen were pasted a pixel off. The remedy is a hundredth of a pixel of slack, in `keys/moving-tiles/draw.py` on
`claude/sprint-12-scout`. Use it from the next Blender film on; V28 is not rendered again for it.

**What the strongest films are.** The Gatekeeper ranked again (`verdicts/ranking-2.md`): V27, V32, V48, V55, V30. All five
are small stories, three of them with hardly a word: someone wants something, waits, and gets a surprise. Forty have passed, so the number is no longer the aim. A new
film is worth making if it could enter those first fifteen.

## V60 · The verdict first

It is with the Gatekeeper. From eighteen frames it is one of the best three of the sprint. A `fix` comes before a new card.

## V66 · The elevator

Code film. The screen is an elevator seen from inside, tall as a phone: two doors, a row of floor numbers above them, a small shy ghost with its back to us. Each time the doors open, another floor and
someone who wants to get in, sees it, and lets the doors close. It practices a friendlier face between floors. On the top floor the doors open and nobody screams: the surprise is yours, but
what it needs is in the picture from the first floor on. Few words. The doors do the cutting, so each floor can look entirely different and is a joke of its own. 15 to 25 seconds. Shows: a film drawn by code.
Done: `media/V66.mp4` and `media/V66.json` as the sprint's README asks.

## V67 · The snail and the strawberry

A fresh agent drew this for the Scout in half a shift, and it is half a film already: a clay snail wants a strawberry that hangs too high, stretches, gives up, climbs the stem, and its own weight brings the
berry down to it (`trials/fresh-agents/c2.mp4` and `src/snail.cpp` on `claude/sprint-12-scout`; `cutroom codefilm extract 4` completes it). The story is right, so spend the shift on the acting. Draw it at 1080x1920 and 30 frames a second,
give it sound and the last line, mend the stiff turn near 4 s and the head at the edge near 5.5 s, and give the ending a second joke. 15 to 20 seconds. Shows: a film drawn by code. Done:
`media/V67.mp4` and `media/V67.json` as the sprint's README asks.

## V68 · The paper boat and the drain

The other one: a paper boat in the gutter of a wet neon street, a drain that pulls at it, a twig that holds it, and a tram whose wave sets it free (`c1.mp4` and `src/boat.cpp`, completed by
`cutroom codefilm extract 503`). The drain has to read as a danger at a glance, which it does not yet. Its street is close to V27's: change the light or the hour. Shows: a film drawn by code. Done: `media/V68.mp4`
and `media/V68.json` as the sprint's README asks.

## V50 · The letter that folds itself

Blender: a written page folds into a boat, each fold a real one, and sails off the desk. Only after V68, and only if two paper boats are not one too many. Shows: Blender driven by
script. Done: `media/V50.mp4` and `media/V50.json` as the sprint's README asks.

## Delivered or closed

- **V25** to **V30**, **V33**: passed. **V31** went to the Demo maker.
- **V32**, **V49**, and **V55**: passed, second, eighth, and fourth of all. **V60**: delivered.
- **V34**, the clock from the inside: dropped. A camera through gears has nobody in it, and Blender takes the most time.
- `story.md` of the Scout has a new `draw.py`: the old one's sheet can leave out the end of a film.
