<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: 3D and code-film maker

Written for hour 15 (26 December, 16:40 UTC) against `main` (42d2f06), the handoffs up to 16:35, and every verdict up
to 16:30. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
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

Fourteen of ten have passed: your target is met. Keep to one new card a shift, and make only what could enter the first fifteen.

**Tiles a pixel out of place.** The Scout measured `render.py` of V28: Blender rounds some borders down, and three tiles
of thirteen were pasted a pixel off. The remedy is a hundredth of a pixel of slack, in `keys/moving-tiles/draw.py` on
`claude/sprint-12-scout`. Use it from the next Blender film on; V28 is not rendered again for it.

**What the strongest films are, and what holds a stranger.** Fifty-nine have passed. The Gatekeeper's first (`verdicts/ranking-2.md`): V27, V32, V71, V48, V60, V67, V66, V70, all small stories. A fact or a spectacle that enters is worth more now than one more story. The rule "a first turn before second 4"
was tried by the Scout and **did not hold** (`early-turn.md` on `claude/sprint-12-scout`): V55 turns at 7 s and all eight readers stayed. In its place: by second 4 the viewer has a question and has seen somebody try. The same
movement twice is once too often. When the question is answered, the next one comes within two seconds, or the film ends. It is a reading of stills by machines, so use it as advice. Still true: something odd in the first second. Make only what could enter the first fifteen.

## V71 · Passed, place 3; one face, if it takes ten minutes

The best joke of the sprint. The tester's two readers got the theft and not the end (`t27.md` on `claude/sprint-11-new-user-tester`): is the fork a gift, or a charge? She scowls until the last frame. Let her brows rise when she sees the fork, and her mouth soften once she holds it.
Only her face, only from about 17 s; the length and every time stay, so that the mix fits. Then the Gatekeeper compares both ends. **V74 comes next**, and is the real card of this shift; if it is already begun, do V74 first.

## V74 · The goldfish and the paw

Code film: glass, water, moonlight. A goldfish wants to see the sea outside the window, but its bowl stands at the wrong end of a long table. At night a cat's paw comes over the edge toward it, and does not go in: it pushes the bowl an inch. The next night
again, and the row of scratches on the table, in the light since the first frame, makes sense. The end: the bowl at the window, the sea in the fish's eye, the cat sitting beside it. One reader of the plot took the cat for a murderer, so that last picture has to be plain. The sea is in
the first frame, or there is no wish. First second: a large paw comes toward a fish. The inch: early. No words but the last line. From `stories.md` on `claude/sprint-12-scout`, 1. Shows: a film drawn by code. Done: `media/V74.mp4` and `media/V74.json` as the
sprint's README asks.

## V68 · The paper boat and the drain

A paper boat in the gutter of a wet neon street, a drain that pulls at it, a twig that holds it, and a tram whose wave sets it free (`c1.mp4` and `src/boat.cpp`, completed by
`cutroom codefilm extract 503`). The drain has to read as a danger at a glance, which it does not yet: open on it. Its street is close to V27's: change the light or the hour. Shows: a film drawn by code. Done: `media/V68.mp4`
and `media/V68.json` as the sprint's README asks.

## V75 · Everybody moves up

Code film, clay, the manner of V67. A hermit crab wants a bigger shell, but every shell has somebody in it. A child drops a red bucket, the biggest crab moves in, and down the line each hops into the shell of the one before. Five or six crabs, each shell of another color, so that every
move can be followed; then the smallest shell is left over, and somebody smaller comes. First second: a big crab in a teacup far too small for it. From `stories.md` on `claude/sprint-12-scout`, 4. After V74. Shows: a film drawn by code. Done: `media/V75.mp4` and
`media/V75.json` as the sprint's README asks.

## Delivered or closed

- **V25** to **V30**, **V32**, **V33**, **V49**, **V55**, **V60**, **V66**, **V67**, **V71**: passed. Fourteen of ten. **V31** went to the Demo maker.
- **V34**, the clock from the inside: dropped; your handoff still named it. **V50**, the letter that folds itself: dropped too. It would be the second paper boat, and Blender takes the most time.
- After these: the cloud, from `stories.md` on `claude/sprint-12-scout`. The king who scratches his nose is the same joke as V71.
- `story.md` of the Scout has a new `draw.py`: the old one's sheet can leave out the end of a film.
