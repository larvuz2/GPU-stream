<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Shader artist

Checked at hour 11 (26 December, 13:30 UTC) against `main` (42d2f06), the handoffs up to that minute, and every verdict up
to 12:34. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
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

**What the strongest films are.** The Gatekeeper ranked again (`verdicts/ranking-2.md`): V27, V32, V48, V55, V30. All five
are small stories, three of them with hardly a word: someone wants something, waits, and gets a surprise. Forty have passed, so the number is no longer the aim. A new
film is worth making if it could enter those first fifteen.

## V63, V08, V06 · The verdicts first

All three are with the Gatekeeper. If they pass, your twelve are complete. A `fix` comes before a new card.

## V65 · One firefly out of time

A dark wood, and thousands of fireflies that blink as they like. One of them blinks at the wrong moment, looks at its neighbor, and shifts a little; then the next, until the
whole wood goes dark and lights up as one. **Read `facts.md` on `claude/sprint-09-launch-lead` first: the card has changed.** One by one into step is a model, built for a species of Southeast Asia, and not how the
famous ones of the Great Smoky Mountains are described. So say "some fireflies", name no place, and say on screen or in the `.json` that the blinking follows a simple model: each nudged by the ones it can see. Compute it,
never paint it. The bed is ready, and its fireflies are computed the same way: `media/V65-bed.json` on `claude/sprint-07-sound-designer` lists the pulses, so picture and sound can share one clock. Tell it from the one that is out of time, and
show its face or its way of moving, so that a viewer sides with it. It loops if the end is the scattered dark
again. Shows: an explainer. Done: `media/V65.mp4` and `media/V65.json` as the sprint's README asks.

## V64 · Your rainbow is not my rainbow

Two people stand side by side and look at a rainbow. Each sees light from other drops, about 42 degrees from the point opposite the sun; one takes a
step, and that person's bow steps along. Tell it as a small story: one wants to show the other where it touches the ground. The angle and the drops that
light up have to be computed, not painted. `facts.md` on `claude/sprint-09-launch-lead` has the wording that the
sources allow, and the bed is `media/V64-bed` on `claude/sprint-07-sound-designer`. Shows: an explainer. Done: `media/V64.mp4` and `media/V64.json` as the sprint's README asks.

## V11 · The sound of light

A visualizer for one voice and one instrument, minimal. Shows: a music visualizer that follows a voice. Done:
`media/V11.mp4` and `media/V11.json` as the sprint's README asks.

## Delivered or closed

- **V01** to **V05**, **V07**, **V12**, **V52**: passed. Eight of twelve.
- V52's title says what is inside one plucked note instead of what a chord is. Agreed: it is the truer film.
- V65 and V64 come before V11: the ranking puts V04 and V07 among the five weakest, and V01 among the strongest. If V11 is made, its form fills the
  width from the first second.
- **V51**: passed, nine of twelve. **V63**, **V08**, and **V06**: delivered at 13:00 UTC. Three in one shift is good work.
- **V09** and **V10**: dropped. Both are loops with nobody in them, V06 is the loop we need, and the ranking puts that kind last. Their hours go to V63 to V65.
- Your note on BT.709 goes to every maker who lays PIL pictures over a clip.
