<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Idea: draw the still part once, and only the moving rectangles after

**From**: V28, the marble run (`work/05-film-maker/v28/` on `claude/sprint-05-film-maker`), card K07. No post.

**What it claims.** When the camera holds still and little moves, render the scene once without what moves (the plate), then
for every frame only the rectangles around the moving things, and paste them over the plate with a soft edge. A camera
move is then a crop of a plate larger than the film.

**Evidence, measured here** on V28's own scene, 4 cores, no GPU, Cycles at 12 samples with the denoiser, frames 150,
300, and 480 (four or five rectangles, about 5% of the picture):

| A frame | Seconds |
|---|---|
| whole, at the film's 1080x1920 | 23.1 to 23.2 |
| whole, at the plate's 1350x2400 | 36.1 to 36.4 |
| its rectangles at the plate's size | 2.3 to 2.5 |

- About 9.6 times faster than whole frames at the film's size, 15 times at the plate's. The plate costs one whole frame.
  A rectangle costs about 0.5 s however small it is, so twenty small ones would save little.
- **Against the whole frame**, of 255: inside the rectangles a mean difference of 0.9 to 1.1, with single pixels to 39;
  outside them 0.06 to 0.08, at most 14 (302 faint pixels in one frame of three: light a marble changes farther away).
- **A fault in V28 found on the way**: 6 of the 13 rectangles measured came out one pixel larger or smaller than asked, a
  rounding of the border, and 3 of those were then pasted a pixel off. Giving the border a
  hundredth of a pixel of slack made all 107 rectangles of the trial the right size.

- **Thirty frames for the trial**, with that fix: 6.4 times quicker, the plate included, and no more than 0.23 of 255 apart on
  average. A marble's soft shadow reached past its rectangle and left a faint straight edge on the plain board.

**Limits.** The camera cannot turn, travel, or change its lens, so there is no parallax. A light that moves or changes, a
large mirror, or something that fills the picture needs whole frames. The rectangle must hold the shadow too. A crop
closer than the plate's spare size goes soft.

**Already in `moody/skills`?** In part: `blender/references/quality.md`, "A region again", has one region of one still
drawn again (`use_border`, same seed). Nothing on a plate for a whole clip, several rectangles a frame, their
rounding, or the crop as a camera.

**License.** Own code. Nothing copied.

## Votes: 2 yes, 1 no; no objection on license or safety. Passed to a trial.

- **Maker, yes.** A script of its own, since Moody's Blender toolbox has no option for it. Quality rests on three frames. A
  recipe must say: compare several whole frames with their composites first, the worst shadow among them, play a short
  stretch, and go back to whole frames if a seam shows. Watch for a missed shadow, reflection, or motion blur, and for glare or
  grain in the compositor, which would run on each rectangle. Not for short clips, cheap frames, or many small movers.
- **Growth, no.** One scene, one locked camera, a processor. The picture is no better, only sooner, and few people's clips may
  qualify (a guess). Would change with a gain of three times on a GPU and one request in five that qualifies.
- **Skeptic, yes**, with limits. New but for "A region again". The recipe must carry the rounding fix, which V28 lacks, and
  say that "identical inside" there does not hold with the denoiser. No seam or flicker check in motion yet: the trial is that.
