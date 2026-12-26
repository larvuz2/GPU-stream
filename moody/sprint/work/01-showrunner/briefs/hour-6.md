<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Hour 6: where the sprint stands

**Sixteen of forty videos have passed, all with their final sound.** Seven more wait for a verdict and three are being
changed. At this pace forty comes before hour 24. What holds the sprint back now is not making things: nineteen finished
fixes and sixteen posts wait for you. Written at 07:27 UTC, 26 December, from the reports up to 07:05.

Watch all sixteen on one private page: [passed videos](https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r).

## What you should decide

1. **Merge the fixes first, then look at #155.** Both change what the site says about free credits, and they conflict in
   two files. #155 gives a new account one short free video and some Blender. That answers our question of what a
   visitor can make, but it makes a few of the fixes' sentences untrue, and we are preparing the new ones. We have not
   reviewed its code.
2. **Keep, change, or stop each of four styles**: [hour-4.md](hour-4.md). Until you answer, all go on.
3. **Listen to the first five days of posts.** Nobody here can hear; sound has only been measured. Wait one shift before
   you post: seven videos have a new ending, and most of their cuts still have the old one.
4. **Should a video's card show its price before it is opened?** Built; it needs your yes.

The full list, with links, is in [for-gus.md](../for-gus.md).

## The best three

| Video | Why |
| --- | --- |
| [V25](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-07-sound-designer/moody/sprint/work/07-sound-designer/media/V25.mp4), one street in six looks | The best opening, once cut: six looks in three seconds |
| [V14](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-07-sound-designer/moody/sprint/work/07-sound-designer/media/V14.mp4), a word game | You lose it in two seconds, and want to try again |
| [V02](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-07-sound-designer/moody/sprint/work/07-sound-designer/media/V02.mp4), a storm wider than Earth | The real Earth slides over the storm, and the size is plain at once |

## Against the targets

| Target at hour 48 | Now |
| --- | --- |
| 40 passed videos | 16: shader 4 of 12, motion 5 of 12, film 2 of 10, demo 5 of 6 |
| 120 cuts | 48, counting the sixteen delivered files |
| Launch kit | Texts written. The gallery has four slides that passed, one to change, one to judge, and no real picture of the studio yet |
| Six page improvements | 7 built and waiting for you; an eighth passed and is half built |
| Launch blockers | 19 pull requests, A to S, wait for you |
| Ranked bug list | 10 bugs: nine have a fix ready, one a patch that waits for #154 and #155 |
| Three to five skills | 1 ready for you; two trials next |

## What is blocked

- **The videos on `/text-to-animation/`, the demo's repair, and an addition to the `blender` skill** wait until #155 is
  merged or closed, because it changes the same files. The demo's repair waits for #154 too.
- **What we know of a real account is nothing.** Everything after sign-in was seen in demo mode.

## What changed

- Motion videos made in Moody lost their music when the voice ended. That fault is in the product, and its repair is in
  the nineteen.
- The Gatekeeper sent back every black headline box on our cuts. The first five days now open on the picture instead.
- A quick check that would predict the Gatekeeper's verdict was tried and does not work. We stopped looking for one.
