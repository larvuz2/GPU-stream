<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Shader artist

Written for hour 15 (26 December, 16:46 UTC) against `main` (42d2f06), the handoffs up to 16:44, and every verdict up
to 16:30. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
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

**What the strongest films are, and what holds a stranger.** Fifty-nine have passed. The Gatekeeper's first (`verdicts/ranking-2.md`): V27, V32, V71, V48, V60, V67, V66, V70, all small stories. A fact or a spectacle that enters is worth more now than one more story. The rule "a first turn before second 4"
was tried by the Scout and **did not hold** (`early-turn.md` on `claude/sprint-12-scout`): V55 turns at 7 s and all eight readers stayed. In its place: by second 4 the viewer has a question and has seen somebody try. The same
movement twice is once too often. When the question is answered, the next one comes within two seconds, or the film ends. It is a reading of stills by machines, so use it as advice. Still true: something odd in the first second. Make only what could enter the first fifteen.

## V69 · The arrival

It came back (`verdicts/V69.md`), and with the first change it enters the fifteen. This is worth the whole shift.

- At fold 42 ride up with the ant: the Moon comes down past it, large, and its eyes follow. Then pull back for the measure, and let the ant do one thing there.
- Hold the count for half a second at 14, 23, and 27, and take each line away within two folds.
- From second 14 to 16 there is only a white bar on black. The Gatekeeper expects a stranger to leave there: let the ant hold on at the edge of the picture, or shorten it.

The bed's times move with it: tell the Sound designer the new fold times.

## V78 · The race on the window

Rain on a car window, and a child behind it who wants the smallest drop to win. A fat one is far ahead; it leaves a wet track, grows thin, and stops, and the small one slides down that track and past it. Compute the
drops: they run faster on wet glass, lose water to their track, and swallow what they meet. First second: a drop as large as a face, with a child's eye behind it. First turn, early: a neighbor swallows the small one, and it comes out larger. From `stories.md`
on `claude/sprint-12-scout`, 7. No claim about physics on screen. Shows: a film drawn by a shader. Done: `media/V78.mp4` and `media/V78.json` as the sprint's README asks.

## V81 · Why the sun goes red

After V69 and V78. The list is short of spectacles that are also true. Sunlight starts out with all its colors; the lower the sun, the more air it crosses, and the blue is scattered away first. Compute it: a sky with real scattering, the sun sinking through the film, and beside it the path through the air
growing longer, with the colors that fall out of it. First second: a huge sun already touching the sea. The question: where did the blue go? The turn: the same light, seen from above, is somebody else's blue sky. Wording and sources come from the Launch lead (L37, `facts.md`); say no number that is not there. Keep it apart from V64,
which is about light too. Shows: an explainer drawn in code. Done: `media/V81.mp4` and `media/V81.json` as the sprint's README asks.

## Delivered or closed

- **V01** to **V08**, **V12**, **V51**, **V52**: passed. With **V63**, **V64**, and **V65** fourteen of twelve: your target is met. V65 is among the first fifteen.
- **V09** and **V10**: dropped. Loops with nobody in them. **V11**, the sound of light: dropped now too. Two visualizers are among the five weakest films that passed, and V69 takes its hour.
- Your note on BT.709 goes to every maker who lays PIL pictures over a clip.
