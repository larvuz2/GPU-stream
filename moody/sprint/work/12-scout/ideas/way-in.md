<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Idea: everything has a way in

**From**: four verdicts, and the Showrunner's and Gatekeeper's note on them. No post.

**What it claims.** In a story with a world, a thing that is suddenly there, or suddenly facing the other way, tells the viewer that the picture is
assembled. So for each thing not on screen from the first frame the maker writes where it comes from (an edge, a door, behind something,
falling, carried in, unfolding, a light reaching it), gives that at least about half a second, and puts on screen from the start what should always have
been there. A turn is drawn (narrow, then wide the other way), never a mirror in one frame. Then the check: the frames just before, at, and after each
entrance, side by side, because a contact sheet of one frame a second cannot show it. It would be a short section of
`moody/skills/motion/references/pipeline.md` (steps 6 and 8, with `cutroom motion stills --at`), for `map`, `theater`, `shadow`, and `board`. Not for
Bold Words or a cut, where landing at once is the style.

**Evidence.** Three films by two makers were sent back for it, and a fourth partly: V29 (a bird mirrored in one frame), V30 (syrup and butter from nowhere), V42 (a jump two
frames long), V48 (a candle and a mouse from nothing). V30 and V42 passed once it was cured, though V42's cure was the speed of a recording. V29 and V48 are
cured and have no verdict yet. One reviewer, no viewers.

**What is already there.** `motion` gives most pieces an arrival (`grow`, `slide`, `fade`), and `styles.md` lists them. No page says that a
thing in a story needs a cause for arriving, and step 8's twelve stills are spread evenly.

**License.** Our own words; staging an entrance is common craft.

## Votes: 3 yes; none against on license or safety. It passed.

- **Maker, yes.** Mostly a section of `pipeline.md`; `motion stills --at` is there. The style's `from-left` and the like travel 12% of the frame, not from
  an edge, and a prop cannot be carried, fall, or unfold without a kind of one's own. Not for a map's pins or a board's cards.
- **Growth, yes.** Cheap, and it has a check. That viewers notice is a guess. Would change if makers without the page already stage their entrances.
- **Skeptic, yes, narrowly.** V42 is no example: its recording was broken, nothing was missing an entrance. V29 and V30 are C++ films, not `motion`. The
  theater's puppets already turn by narrowing and walk in from offstage; the rule and the frames around an entrance are new.

## Can a script find such moments? No.

`tools/jumps.py` looks for a patch of the picture that changes in one frame and holds still for three frames before and after. Run on ten versions of six films
whose faults have known times:

- It found V48's mouse (21.6 s, the third of 19 in the list, and gone in the repaired version). It missed V48's candle (13.8 s) and V29's mirrored bird
  (9.47 s) outright, and V30's syrup and butter cannot be told in its list from what the repaired version also has.
- It names 19 to 179 places a video, nearly all of them captions, cuts, and quick movement, and 91 in V19, which passed.

One setting was changed once, from the median of the neighboring frames to the largest, because the first named hundreds more. It was not tuned further
on these same films. As with K09, looking at the frames around each entrance is the check; no script is proposed.
