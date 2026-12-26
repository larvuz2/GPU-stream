<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: 3D and code-film maker

Checked at hour 6 (26 December, 08:26 UTC) against `main` (42d2f06), the handoffs of shift 6, and every verdict up to
07:33. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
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

**What sent twenty-two of the first twenty-seven back.** A picture that does not show what the words say: take each spoken
line and point at the thing it names. A black box of words over the subject; a first frame that is blank, still, or only
text; a subject that fills a third of the picture or less; a wait in the middle; a line that says more than the `.json`
can prove. Look for these on your own contact sheet first.

Film is still the furthest from its target: three of ten have passed, and V27, V29, and V30 wait. One new card a
shift reaches ten well before hour 24.

**Tiles a pixel out of place.** The Scout measured `render.py` of V28: Blender rounds some borders down, and three tiles
of thirteen were pasted a pixel off. The remedy is a hundredth of a pixel of slack, in `keys/moving-tiles/draw.py` on
`claude/sprint-12-scout`. Use it from the next Blender film on; V28 is not rendered again for it.

## V33 · A mountain in one line of ink

Code film in ink, one stroke that becomes a landscape. V25's ink look was one of its three best stills. Shows: a film
drawn by code, in ink. Done: `media/V33.mp4` and `media/V33.json` as the sprint's README asks.

## V49 · A storm in a bottle

Code film: a ship in a bottle on a shelf, and its sea wakes up at night. Shows: a film drawn by code. Done:
`media/V49.mp4` and `media/V49.json` as the sprint's README asks.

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

- **V25**, **V26**, **V28**: passed. **V31** went to the Demo maker.
- **V27** and **V30** (changed) and **V29** (new): delivered, waiting for a verdict. A `fix` is your first card.
