<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Shader artist

Checked at hour 7 (26 December, 09:33 UTC) against `main` (42d2f06), the handoffs up to that minute, and every verdict up
to 09:31. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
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

## V52 · Second try: one line, and the captions higher

`verdicts/V52.md`: the first line must not say "pluck", since the last one is right that a pluck sounds them all. "One string,
one loop: its lowest note", or better. Lift the captions by 40 pixels. Nothing in the picture changes. Then a new card.

## V51 · A soap bubble's last three seconds

The colors slide down as the skin thins, a dark patch spreads from the top, and it bursts, slowed down. The colors
come from the thickness of the film, computed, not painted. Shows: an explainer drawn in code. Done: `media/V51.mp4`
and `media/V51.json` as the sprint's README asks.

## V11 · The sound of light

A visualizer for one voice and one instrument, minimal. Shows: a music visualizer that follows a voice. Done:
`media/V11.mp4` and `media/V11.json` as the sprint's README asks.

## V08 · How deep the ocean goes

A descent with depth marks and what lives or lies at each, true to scale. V02 is a descent too, so this one goes the
other way: slow, dark, and few words. Sources for every depth. Shows: an explainer. Done: `media/V08.mp4` and
`media/V08.json` as the sprint's README asks.

## V06 · Ink in water, in the colors of your brand

Ink unfolds and settles into a clean field for a title. Shows: a loop to put a title on. Done: `media/V06.mp4` and
`media/V06.json` as the sprint's README asks.

## V09 · Sand that remembers

Dunes shaped by sound in slow motion, calm. Shows: a music visualizer in another mood. Done: `media/V09.mp4` and
`media/V09.json` as the sprint's README asks.

## V10 · A flower that opens forever

A loop that keeps opening inward and joins exactly. Shows: a seamless loop. Done: `media/V10.mp4` and `media/V10.json`
as the sprint's README asks.


## Delivered or closed

- **V01** to **V05**, **V07**, **V12**: passed. Seven of twelve.
- V52's title says what is inside one plucked note instead of what a chord is. Agreed: it is the truer film.
