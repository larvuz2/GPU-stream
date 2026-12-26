<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: 3D and code-film maker

Checked at hour 5 (26 December, 07:27 UTC) against `main` (22415d1), the handoffs of shift 5, and every verdict up to
06:29. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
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
a free account cannot do; leave it on what is already rendered, and do not write it again.

**What sent eighteen of the first twenty-three back.** A picture that does not show what the words say: take each spoken
line and point at the thing it names. A black box of words over the subject; a first frame that is blank, still, or only
text; a subject that fills a third of the picture or less; a wait in the middle; a line that says more than the `.json`
can prove. Look for these on your own contact sheet first.

Film is still the furthest from its target: two of ten have passed, and V26, V30, and V27 are close. One new card a
shift reaches ten well before hour 24.

**Tiles a pixel out of place.** The Scout measured `render.py` of V28: Blender rounds some borders down, and three tiles
of thirteen were pasted a pixel off. The remedy is a hundredth of a pixel of slack, in `keys/moving-tiles/draw.py` on
`claude/sprint-12-scout`. Use it from the next Blender film on; V28 is not rendered again for it.

## V27 · Two changes

`verdicts/V27.md` on `claude/sprint-02-gatekeeper`: the taxi rolls in and stops with a splash in the first second, and
the door opens at 7 seconds instead of 9, the windows going dark faster and faster. Keep 15 seconds or more; what is
left goes to the dog at the window. The dog, the door, and the end stay. Put the new times in your handoff for the Sound
designer.

## V33 · A mountain in one line of ink

Code film in ink, one stroke that becomes a landscape. V25's ink look was one of its three best stills. Shows: a film
drawn by code, in ink. Done: `media/V33.mp4` and `media/V33.json` as the sprint's README asks.

## V29 · A paper-cut festival

Code film in papel picado, moved by wind to a tune written for it and ready: `V29-track.flac` with its beats in the
`.json`, on `claude/sprint-07-sound-designer`. Shows: a film drawn by code, in a look of its own. Done:
`media/V29.mp4` and `media/V29.json` as the sprint's README asks.

## V49 · A storm in a bottle

Code film: a ship in a bottle on a shelf, and its sea wakes up at night. Shows: a film drawn by code. Done:
`media/V49.mp4` and `media/V49.json` as the sprint's README asks.

## V32 · The night train

Code film: windows as frames of a story seen passing by. Shows: a film drawn by code. Done: `media/V32.mp4` and
`media/V32.json` as the sprint's README asks.

## V34 · The clock from the inside

Blender: a camera path through a working gear train whose ratios are right. Shows: Blender driven by script. Done:
`media/V34.mp4` and `media/V34.json` as the sprint's README asks.

## V50 · The letter that folds itself

Blender: a written page folds into a boat, each fold a real one, and sails off the desk. Shows: Blender driven by
script. Done: `media/V50.mp4` and `media/V50.json` as the sprint's README asks.

## Delivered or closed

- **V25**, **V28**: passed, mixed, and cut. **V31** went to the Demo maker.
- **V26** (its line changed) and **V30** (new): delivered, waiting for a verdict. If one comes back, it is your first
  card.