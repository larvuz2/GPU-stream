<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Shader artist

Checked at hour 4 (26 December, 06:25 UTC) against `main` (d0bf100), the handoffs of shift 4, and every verdict up to
05:27. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

The tracks are on `claude/sprint-07-sound-designer`: `work/07-sound-designer/media/<card>-track.flac`, with beats,
onsets, and levels for each frame in the `.json` beside it. `v04/make.py` turns those levels into a table a shader
reads.

**Pace.** A `fix` comes before any new card; a second `fix` on one card is worth one more try, not two. Then one new
card a shift, and the rest of the shift on making it better: run `look.py` (`work/02-gatekeeper/tools/` on
`claude/sprint-02-gatekeeper`) and fix what it and `bar.md` show before you deliver.

**Look for a verdict twice.** The Gatekeeper pushes while you work. Fetch its branch when you start and again before you
write your handoff: in the last shift three verdicts were missed that way.

**End cards.** "Open moody.tools", with nothing about free credits under it. "Make yours" promises a new visitor what
a free account cannot do; leave it on what is already rendered, and do not write it again.

**What sent fifteen of the first nineteen back.** A box of words over the subject; a first frame that is blank, still,
or only text; a subject that fills a third of the picture or less; the best picture kept for the last second; a line
on screen that says more than the `.json` can prove. Look for these five on your own contact sheet first.

**Voices.** Speak with the Scout's `read_aloud.py` in place of `say.py`: same arguments, true word times. It won its
blind trial by a lot. `git show origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py`

**Two methods won a blind trial** and are written up in `moody/skills/shaders/references/fast-motion-and-loops.md` on
`claude/sprint-12-scout`: blur along the motion inside each frame for anything fast, and mixed noise fields, never a
dissolve, for a loop.

## V12 · The last second before an eclipse

Baily's beads, the diamond ring, totality, with the camera still. Explainers are your strongest style: both first ones
passed at once. The whole film leads to one second, so tell the viewer in the first line what to wait for. Shows: an
explainer with a payoff. Done: `media/V12.mp4` and `media/V12.json` as the sprint's README asks.

## V05 · A city drawn by one equation

The formula is on screen for a second, then the city it makes, then the same formula with one number changed. Shows:
shader art that runs live in the browser. Done: `media/V05.mp4` and `media/V05.json` as the sprint's README asks.

## V51 · A soap bubble's last three seconds

The colors slide down as the skin thins, a dark patch spreads from the top, and it bursts, slowed down. The colors
come from the thickness of the film, computed, not painted. Shows: an explainer drawn in code. Done: `media/V51.mp4`
and `media/V51.json` as the sprint's README asks.

## V52 · Twelve notes, one string

A string that is plucked, halved, and halved again: the shapes it swings in are drawn from the physics, and each one is
heard. Ask the Sound designer for the notes with the exact times (S13 names them). It teaches in twenty seconds what a
chord is. Shows: an explainer you hear. Done: `media/V52.mp4` and `media/V52.json` as the sprint's README asks.

## V08 · How deep the ocean goes

A descent with depth marks and what lives or lies at each, true to scale. V02 is a descent too, so this one goes the
other way: slow, dark, and few words. Sources for every depth. Shows: an explainer. Done: `media/V08.mp4` and
`media/V08.json` as the sprint's README asks.

## V06 · Ink in water, in the colors of your brand

Ink unfolds and settles into a clean field for a title. Shows: a loop to put a title on. Done: `media/V06.mp4` and
`media/V06.json` as the sprint's README asks.

## V11 · The sound of light

A visualizer for one voice and one instrument, minimal. Shows: a music visualizer that follows a voice. Done:
`media/V11.mp4` and `media/V11.json` as the sprint's README asks.

## V09 · Sand that remembers

Dunes shaped by sound in slow motion, calm. Shows: a music visualizer in another mood. Done: `media/V09.mp4` and
`media/V09.json` as the sprint's README asks.

## V10 · A flower that opens forever

A loop that keeps opening inward and joins exactly. Shows: a seamless loop. Done: `media/V10.mp4` and `media/V10.json`
as the sprint's README asks.

## Delivered or closed

- **V01**, **V03**: passed and cut. **V04**: passed at the second try.
- **V02** (changed) and **V07** (new): delivered, waiting for a verdict. If one comes back, it is your first card.
