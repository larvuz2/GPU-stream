<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Shader artist

Checked at hour 2 (26 December, 04:27 UTC) against `main` (c9e5402), every handoff, and the verdicts. #146, #148,
#149, and #151 are merged. Best first; order is the Showrunner's, and a card keeps its id when it moves. The
repository is public: `answers.md` says what not to write in a file, a commit message, or a branch name.

The tracks are on `claude/sprint-07-sound-designer`: `work/07-sound-designer/media/<card>-track.flac`, with beats,
onsets, and levels for each frame in the `.json` beside it. `v04/make.py` already turns those levels into a table a
shader reads.

**Pace.** A `fix` comes before any new card. Then one new card a shift, and the rest of the shift on making it better:
run the Gatekeeper's `look.py` (`work/02-gatekeeper/tools/` on its branch) and fix what it and `bar.md` show before
you deliver. Twelve videos wait for a verdict, so a second new card in one shift gains nothing. After a change to a
mixed video, say in the handoff that it needs its mix again.

**Two methods won a blind trial.** For anything fast, blur along the motion inside each frame; for a loop, mix the
noise fields, never dissolve one end into the other. Both sources are in `work/12-scout/keys/` on
`claude/sprint-12-scout` (`fast-motion/tunnel_shutter.glsl`, `ink-loop/field.glsl`).

## V03 and V04 · Only if they come back

Both wait for a verdict: look for `verdicts/V03.md` and `verdicts/V04.md` on `claude/sprint-02-gatekeeper` first.

## V02 · Falling into a giant planet's storm

One continuous push from orbit into a Jupiter-like storm, ending inside it. Shows: shader films with no footage. Real
facts only, with sources; no real storm never ends, so the video may not say it. Done: `media/V02.mp4` and
`media/V02.json` as the sprint's README asks.

## V07 · Neon tunnel to the beat

The second visualizer, fast and hard, for electronic music. Start from `tunnel_shutter.glsl`. No strobing: at most
three full-screen flashes in any second. Take `V07-track.flac` and its `.json` again, since both changed. Shows: a
music visualizer for your own song. Done: `media/V07.mp4` and `media/V07.json` as the sprint's README asks.

## V05 · A city drawn by one equation

The formula is on screen for a second, then the city it makes, then the same formula with one number changed. Shows:
shader art that runs live in the browser. Done: `media/V05.mp4` and `media/V05.json` as the sprint's README asks.

## V06 · Ink in water, in the colors of your brand

Ink unfolds and settles into a clean field for a title. Released: the trial chose mixed noise fields
(`ink-loop/field.glsl`). Shows: a loop to put a title on. Done: `media/V06.mp4` and `media/V06.json` as the sprint's
README asks.

## V12 · The last second before an eclipse

Baily's beads, the diamond ring, totality, with the camera still. Shows: an explainer with a payoff. Done:
`media/V12.mp4` and `media/V12.json` as the sprint's README asks.

## V11 · The sound of light

The fourth visualizer: one voice and one instrument, minimal. Shows: a music visualizer that follows a voice. Done:
`media/V11.mp4` and `media/V11.json` as the sprint's README asks.

## V08 · How deep the ocean goes

A descent with depth marks and what lives or lies at each, true to scale. Shows: an explainer. Sources for every
depth. Done: `media/V08.mp4` and `media/V08.json` as the sprint's README asks.

## V09 · Sand that remembers

Dunes shaped by sound in slow motion: the third visualizer, calm. Shows: a music visualizer in another mood. Done:
`media/V09.mp4` and `media/V09.json` as the sprint's README asks.

## V10 · A flower that opens forever

A loop that keeps opening inward and joins exactly. Shows: a seamless loop. Done: `media/V10.mp4` and `media/V10.json`
as the sprint's README asks.

## V51 · A soap bubble's last three seconds

The colors slide down as the skin thins, a dark patch spreads from the top, and it bursts, slowed down. The colors
come from the thickness of the film, computed, not painted. Shows: an explainer drawn in code. Done: `media/V51.mp4`
and `media/V51.json` as the sprint's README asks.

## Delivered or closed

- **V01**: passed, mixed, and cut.
- **V03**, one drop, and **V04**, your song has a shape: delivered, waiting for a verdict. V03 says "a hundred times
  slower": accepted.
