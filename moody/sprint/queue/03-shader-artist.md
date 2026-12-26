<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Shader artist

Written in hour 15 (26 December, 17:35 UTC) against `main` (42d2f06), the handoffs up to 17:29, and every verdict up
to 17:30. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

The tracks are on `claude/sprint-07-sound-designer`: `work/07-sound-designer/media/<card>-track.flac`, with beats,
onsets, and levels for each frame in the `.json` beside it. `v04/make.py` turns those levels into a table a shader
reads.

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

**Voices.** Speak with the Scout's `read_aloud.py` in place of `say.py`: same arguments, true word times. It won its
blind trial by a lot. `git show origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py`

**Two methods won a blind trial** and are written up in `moody/skills/shaders/references/fast-motion-and-loops.md` on
`claude/sprint-12-scout`: blur along the motion inside each frame for anything fast, and mixed noise fields, never a
dissolve, for a loop.

**What the strongest films are, and what holds a stranger.** Sixty-four have passed. The Gatekeeper's first (`verdicts/ranking-2.md`): V27, V32, V71, V48, V60, V67, V66, V70, all small stories; V80, a spectacle, is new at 11. A fact or a spectacle that enters is worth more now than one more story. The rule "a first turn before second 4"
was tried by the Scout and **did not hold** (`early-turn.md` on `claude/sprint-12-scout`): V55 turns at 7 s and all eight readers stayed. In its place: by second 4 the viewer has a question and has seen somebody try. The same
movement twice is once too often. When the question is answered, the next one comes within two seconds, or the film ends. It is a reading of stills by machines, so use it as advice. Still true: something odd in the first second. Make only what could enter the first fifteen.

## V78 · Open on the race

It came back (`verdicts/V78.md`); with the first two changes it passes. **V69 passed, place 15**, and nothing more is needed there.

- First frame: the red door, the whole child, both drops at the top, side by side, on the dark window or the coat and never on an eye. Then the wet track no longer crosses the face, where it reads as a scar. Go close for the swallow, and come back.
- The hand comes in from the side, below the chin, with a sleeve, a thumb, and a darker edge. It never stands between the eyes: now it seems to be in the nose.
- A simpler child inside our drop: hair, face, coat, no black shapes.

## V81 · Why the sun goes red

After V69 and V78. The list is short of spectacles that are also true. Sunlight starts out with all its colors; the lower the sun, the more air it crosses, and the blue is scattered away first. Compute it: a sky with real scattering, the sun sinking through the film, and beside it the path through the air
growing longer, with the colors that fall out of it. First second: a huge sun already touching the sea. The question: where did the blue go? The turn: the same light, seen from above, is somebody else's blue sky. Wording and sources are in `facts.md` on `claude/sprint-09-launch-lead`, section L37: "**some of** the blue missing from your sunset is lighting somebody else's blue sky"; never "40 times more than at noon". Say no number that is not there. Keep it apart from V64,
which is about light too. Shows: an explainer drawn in code. Done: `media/V81.mp4` and `media/V81.json` as the sprint's README asks.

**It is also the fact of V16**, the whiteboard, which passed long ago. So do not explain it the same way: V16 draws arrows on a board, this one is the sunset itself, and the turn, somebody else's blue sky, is what V16 does not have. If the
turn does not work, drop the card and take V85.

## V85 · Seven neighbors

Shader film, after V81. A cloud of starlings at dusk, thousands of birds, computed. The question: who leads? Nobody does. The camera goes in to one bird with an eye, and thin lines show the few it watches, about seven; it turns because they turn. Then a falcon comes, and the turn runs through
the whole cloud from bird to bird. First second: the cloud folds over itself and fills the picture. Do not say that they are commanded, or that it is solved why they do it. Wording and sources: L38, `facts.md` on `claude/sprint-09-launch-lead`; say no number that is not there. It is the neighbor of V65, the fireflies: keep it in daylight colors, and end it another way.
Shows: an explainer drawn in code. Done: `media/V85.mp4` and `media/V85.json` as the sprint's README asks.

## V86 · How long is this coast?

Shader film, after V85. An elephant, a child, and an ant walk once around the same small island, each with steps of its own size, and each comes home with another number: the smaller the step, the longer the coast. One long zoom from the elephant's step to the ant's, into a coast that never gets smooth. First second: an elephant
walks around an island hardly larger than itself. The numbers are computed on this invented island, and the picture says so. Last: which of them is right? Wording and sources: L39. Shows: an explainer drawn in code. Done: `media/V86.mp4` and `media/V86.json` as the sprint's README asks.

## Delivered or closed

- **V01** to **V08**, **V12**, **V51**, **V52**: passed. With **V63**, **V64**, **V65**, and **V69** fifteen of twelve: your target is met. V69 is among the first fifteen, V65 is next in line.
- **V09** and **V10**: dropped. Loops with nobody in them. **V11**, the sound of light: dropped now too. Two visualizers are among the five weakest films that passed.
- Your note on BT.709 goes to every maker who lays PIL pictures over a clip.
