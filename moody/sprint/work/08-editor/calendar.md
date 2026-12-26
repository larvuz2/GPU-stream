<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Calendar: two weeks, three posts a day

29 videos are ready for Gus to watch and post (checked 2026-12-26, about 10:40 UTC): **V01, V02, V03, V04, V05, V07, V12, V13, V14, V16, V17, V18, V19, V21, V25, V26, V27, V28, V29, V30, V35, V36, V37, V38, V39, V41, V42, V43, and
V48**. Rows marked waiting have no passed video yet. Nobody in the sprint can hear, so listen before posting. The
Gatekeeper has not yet judged V05-c or the new V02-b and V13-b.

- A post is one video with one opening, sent to all four networks. Day 1 is the first day Gus posts. No hour of day is
  set: there are no results to choose one from.
- Openings: `a` as delivered, `b` and `c` a headline or a cold open (the card's `specs/` file says which). They rotate
  across videos, so the kinds can be compared over many videos. V21, V27, V29, V38, V42, and V48 have one good opening
  each: a cold open would show the answer before the question.
- "Card" is the plan from the makers' queue order. When a card passes it takes the earliest open row of its style, the
  strongest first; a dropped card's row goes to the next of that style. V35 and V36 share a picture, so they are never on one day.
- "File" is under `media/` (what `tools/cut.py` wrote) unless it names another branch, where the delivered file stays;
  "Text" points into `posts.md`. Covers are `media/<card>-cover.jpg`.
- A row whose card is not delivered by hour 24 goes to a second opening of a video that passed. A dropped card's row
  goes to a new card of its style first. The rows after day 14 hold what was added after the two weeks were planned.
- "Leads to" is the page of moody.tools to link where a post can carry a link (X, the Shorts description): put it in the
  text in place of `moody.tools`. TikTok and Reels allow one link in the profile, which stays the home page. All the
  pages answered on 2026-12-26.

| Day | Slot | Style | Card | Opening | File | Text | Networks | State | Leads to |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | story | V48 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V48.mp4` | V48 | TikTok, Reels, Shorts, X | ready | `/ai-video-maker/` |
| 1 | 2 | shader | V05 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V05.mp4` | V05 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 1 | 3 | film or 3D | V29 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V29.mp4` | V29 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 2 | 1 | story | V13 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V13.mp4` | V13 | TikTok, Reels, Shorts, X | ready | `/ai-video-maker/` |
| 2 | 2 | shader | V01 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V01.mp4` | V01 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 2 | 3 | demo | V35 | c | `V35-c.mp4` | V35 | TikTok, Reels, Shorts, X | ready | `/ai-film-maker/` |
| 3 | 1 | film or 3D | V25 | c | `V25-c.mp4` | V25 | TikTok, Reels, Shorts, X | ready | `/ai-film-maker/` |
| 3 | 2 | shader | V03 | c | `V03-c.mp4` | V03 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 3 | 3 | story | V14 | b | `V14-b.mp4` | V14 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 4 | 1 | story | V18 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V18.mp4` | V18 | TikTok, Reels, Shorts, X | ready | `/ai-video-maker/` |
| 4 | 2 | shader | V12 | c | `V12-c.mp4` | V12 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 4 | 3 | demo | V37 | c | `V37-c.mp4` | V37 | TikTok, Reels, Shorts, X | ready | `/blender-online/` |
| 5 | 1 | story | V16 | c | `V16-c.mp4` | V16 | TikTok, Reels, Shorts, X | ready | `/ai-video-maker/` |
| 5 | 2 | film or 3D | V28 | b | `V28-b.mp4` | V28 | TikTok, Reels, Shorts, X | ready | `/blender-online/` |
| 5 | 3 | demo | V41 | c | `V41-c.mp4` | V41 | TikTok, Reels, Shorts, X | ready | `/ai-floor-plan-generator/` |
| 6 | 1 | demo | V39 | c | `V39-c.mp4` | V39 | TikTok, Reels, Shorts, X | ready | `/` |
| 6 | 2 | film or 3D | V30 | b | `V30-b.mp4` | V30 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 6 | 3 | shader | V02 | c | `V02-c.mp4` | V02 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 7 | 1 | demo | V36 | c | `V36-c.mp4` | V36 | TikTok, Reels, Shorts, X | ready | `/ai-creative-agent/` |
| 7 | 2 | film or 3D | V26 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V26.mp4` | V26 | TikTok, Reels, Shorts, X | ready | `/blender-online/` |
| 7 | 3 | story | V43 | c | `V43-c.mp4` | V43 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 8 | 1 | shader | V04 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V04.mp4` | V04 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 8 | 2 | story | V19 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V19.mp4` | V19 | TikTok, Reels, Shorts, X | ready | `/ai-video-maker/` |
| 8 | 3 | film or 3D | V27 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V27.mp4` | V27 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 9 | 1 | shader | V07 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V07.mp4` | V07 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 9 | 2 | story | V17 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V17.mp4` | V17 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 9 | 3 | demo | V42 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V42.mp4` | V42 | TikTok, Reels, Shorts, X | ready | `/ai-creative-agent/` |
| 10 | 1 | story | V21 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V21.mp4` | V21 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 10 | 2 | demo | V38 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V38.mp4` | V38 | TikTok, Reels, Shorts, X | ready | `/ai-film-maker/` |
| 10 | 3 | shader | V52 | a | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 11 | 1 | demo | V40 | b | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 11 | 2 | film or 3D | V33 | c | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 11 | 3 | story | V45 | a | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 12 | 1 | demo | V54 | b | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 12 | 2 | shader | V51 | b | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 12 | 3 | story | V46 | a | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 13 | 1 | film or 3D | V49 | c | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 13 | 2 | shader | V06 | a | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 13 | 3 | story | V53 | c | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 14 | 1 | demo | V56 | c | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 14 | 2 | shader | V08 | c | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 14 | 3 | film or 3D | V31 | c | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 15 | 1 | story | V20 | b | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 15 | 2 | shader | V09 | c | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 15 | 3 | film or 3D | V55 | a | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 16 | 1 | story | V23 | b | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 16 | 2 | demo | V57 | a | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 16 | 3 | film or 3D | V32 | a | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 17 | 1 | story | V24 | b | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 17 | 2 | shader | V10 | a | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 17 | 3 | film or 3D | V34 | b | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 18 | 1 | shader | V11 | c | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 18 | 2 | film or 3D | V50 | c | — | — | TikTok, Reels, Shorts, X | waiting | — |

## Why these fifteen first

The reasons come from the Gatekeeper's verdicts. Four styles take turns, and all fifteen are passed.

| Card | Why in the first five days |
|---|---|
| V48 | The best story in the sprint: the answer is seen before it is said |
| V05 | A city rises under its equation in the first second, and the film then explains it |
| V29 | The richest picture in the sprint |
| V13 | A claim readable in the first frame, about a real place |
| V01 | Beautiful, and the question is in the first frame |
| V35 | One harbor changes look three times within 1.5 seconds |
| V25 | Three of its looks would each make a film |
| V03 | The glass crown is the best single still of the sprint |
| V14 | The best hook of the sprint: the viewer loses a game within two seconds |
| V18 | The best written story, with pictures that act it |
| V12 | Opens on the diamond ring, and the Gatekeeper said to post this cut |
| V37 | A table stands up within two seconds |
| V16 | A question everyone has, answered by one eraser stroke |
| V28 | Marbles over a slope: a stranger knows what comes next and waits for it |
| V41 | The most convincing demo, because the plan shown is real |

## The linked pages

Each was read on 2026-12-26, from its HTML; none was looked at in a browser.

| Page | Videos | Does it show or name what the video shows? |
|---|---|---|
| `/text-to-animation/` | V01, V02, V03, V04, V05, V07, V12, V14, V17, V21, V27, V29, V30, V43 | It names motion graphics drawn in code. It does not show these subjects or styles of film |
| `/ai-video-maker/` | V13, V16, V18, V19, V48 | Yes: Map Story, Whiteboard Sketch, Paper Theater, and Shadow Play, with the sky question. It says videos need a plan |
| `/ai-film-maker/` | V25, V35, V38 | Yes for V35 (two or three style frames) and V38 (a price on each video's card). V25 shows six looks, more than it says |
| `/ai-creative-agent/` | V36, V42 | Yes for V42 (a game in the browser you jump in). No for V36: it does not mention memory |
| `/ai-floor-plan-generator/` | V41 | Yes, exactly |
| `/blender-online/` | V26, V28, V37 | Yes: Blender in a browser tab, with a table among its examples |
| `/` | V39 | No: no page read here names MIDI |
