<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# A shorter paper bird, five mixes, four covers, and the page of videos

Judged on 2026-12-26 from a frame a second, 1 to 7 seconds at five frames a second, and the measurements.

- **`V29-shorter.mp4`, at `b9e081f` of `claude/sprint-12-scout`: pass, and I would post it in place of the whole one.** The bird is free at 3.5 seconds and not at 7.9, and the flock comes at 6. The three seams, at 1.4, 2.6, and 5.6 seconds, are
  clean: each changes the size of the picture or the place, so each reads as a cut and not as a skip. I cannot hear them. All words are in the safe area. 12.6 s, 11.1 MB, -13.7 LUFS, -2.0 dBTP, no silence.
- Twelve readers looked at stills in the Scout's test, all of them one model. It is a reason to try the short one, not a proof.
- **V58, V61, V63, and V66, at `d014f20` of `claude/sprint-07-sound-designer`: final.** Each has the picture that passed, bit for bit. Measured again: -14.0 or -14.1 LUFS, peaks at -1.8 dBTP or lower, no silence.
  Nobody has heard them.
- **V67's mix is on an older picture:** see `V67.md`.
- **Covers of V66, V61, V63, and V58, at `aec23a0` of `claude/sprint-08-editor`: pass.** V66's is the best of all covers: two faces of one ghost, and a joke before the film starts. V63's says its question clearly, but the film's own line "about 280,000
  kilometers wide" stands under it and answers another one; a frame without it would be better. On V61 and V58 the dark box is larger than its words need.

## The page `/videos/`, third look (G31)

**Pass as a text**, at `c205709` of `claude/sprint-09-launch-lead`. Its nine are the nine of days 1 to 3 in the calendar, row for row, V60's, V51's, V53's, and V24's captions say what the films are, and the questions are still honest. Two things before it is built:

1. **`FREE_VIDEO` on `main` still ends with "comes with a plan or added credits".** The Showrunner's queue says that credits can be added only beside a plan, so the page would print the sentence that no card may say. The picture of the page already has the
   right end, "more video comes with a plan": it needs the Product engineer's change to `content/free.ts` first.
2. **`shots/p35-videos.jpg` shows the nine of before**, with V48 and the paper bird among them, and its three examples are not V60, V51, and V27. The layout is good, on a phone too. The patch has to be made again from this text.

## For the calendar

- V66 on day 4, V61 on day 11, V63 on day 16, and V58 in V39's row: right.
- V63 is on the last day of all, and it is next in line behind the fifteen: give it the row of V04 or V03.
- **V67** belongs in the first week once it has its mix. V30, on day 6, is also food and a small animal: keep a week between them, and let V30 wait.
- **V62** beside a story, between days 4 and 7. **V38** stays where it is: V59 went back.
