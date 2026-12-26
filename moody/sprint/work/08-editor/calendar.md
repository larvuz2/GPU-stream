<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Calendar: two weeks, three posts a day

39 videos are ready for Gus to watch and post (checked 2026-12-26, about 11:50 UTC): every card that has passed and has final sound. Rows marked waiting have no passed video yet. Nobody in the sprint can hear, so listen before posting. The
Gatekeeper has not yet judged the new openings of V33, V40, V49, V52, and V54.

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
| 1 | 1 | film or 3D | V27 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V27.mp4` | V27 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 1 | 2 | shader | V01 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V01.mp4` | V01 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 1 | 3 | story | V48 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V48.mp4` | V48 | TikTok, Reels, Shorts, X | ready | `/ai-video-maker/` |
| 2 | 1 | film or 3D | V29 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V29.mp4` | V29 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 2 | 2 | shader | V52 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V52.mp4` | V52 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 2 | 3 | story | V13 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V13.mp4` | V13 | TikTok, Reels, Shorts, X | ready | `/ai-video-maker/` |
| 3 | 1 | film or 3D | V30 | b | `V30-b.mp4` | V30 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 3 | 2 | shader | V05 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V05.mp4` | V05 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 3 | 3 | demo | V35 | c | `V35-c.mp4` | V35 | TikTok, Reels, Shorts, X | ready | `/ai-film-maker/` |
| 4 | 1 | story | V14 | b | `V14-b.mp4` | V14 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 4 | 2 | film or 3D | V55 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V55.mp4` | V55 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 4 | 3 | demo | V37 | c | `V37-c.mp4` | V37 | TikTok, Reels, Shorts, X | ready | `/blender-online/` |
| 5 | 1 | story | V18 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V18.mp4` | V18 | TikTok, Reels, Shorts, X | ready | `/ai-video-maker/` |
| 5 | 2 | film or 3D | V49 | c | `V49-c.mp4` | V49 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 5 | 3 | demo | V41 | c | `V41-c.mp4` | V41 | TikTok, Reels, Shorts, X | ready | `/ai-floor-plan-generator/` |
| 6 | 1 | story | V16 | c | `V16-c.mp4` | V16 | TikTok, Reels, Shorts, X | ready | `/ai-video-maker/` |
| 6 | 2 | film or 3D | V28 | b | `V28-b.mp4` | V28 | TikTok, Reels, Shorts, X | ready | `/blender-online/` |
| 6 | 3 | shader | V12 | c | `V12-c.mp4` | V12 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 7 | 1 | demo | V36 | c | `V36-c.mp4` | V36 | TikTok, Reels, Shorts, X | ready | `/ai-creative-agent/` |
| 7 | 2 | film or 3D | V26 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V26.mp4` | V26 | TikTok, Reels, Shorts, X | ready | `/blender-online/` |
| 7 | 3 | story | V24 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V24.mp4` | V24 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 8 | 1 | shader | V02 | c | `V02-c.mp4` | V02 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 8 | 2 | story | V19 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V19.mp4` | V19 | TikTok, Reels, Shorts, X | ready | `/ai-video-maker/` |
| 8 | 3 | film or 3D | V33 | c | `V33-c.mp4` | V33 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 9 | 1 | demo | V40 | c | `V40-c.mp4` | V40 | TikTok, Reels, Shorts, X | ready | `/` |
| 9 | 2 | story | V45 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V45.mp4` | V45 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 9 | 3 | story | V21 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V21.mp4` | V21 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 10 | 1 | story | V46 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V46.mp4` | V46 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 10 | 2 | demo | V42 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V42.mp4` | V42 | TikTok, Reels, Shorts, X | ready | `/ai-creative-agent/` |
| 10 | 3 | shader | V04 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V04.mp4` | V04 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 11 | 1 | demo | V38 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V38.mp4` | V38 | TikTok, Reels, Shorts, X | ready | `/ai-film-maker/` |
| 11 | 2 | story | V17 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V17.mp4` | V17 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 11 | 3 | shader | V07 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V07.mp4` | V07 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 12 | 1 | demo | V39 | c | `V39-c.mp4` | V39 | TikTok, Reels, Shorts, X | ready | `/` |
| 12 | 2 | shader | V51 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V51.mp4` | V51 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 12 | 3 | demo | V54 | c | `V54-c.mp4` | V54 | TikTok, Reels, Shorts, X | ready | `/blender-online/` |
| 13 | 1 | shader | V03 | c | `V03-c.mp4` | V03 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 13 | 2 | shader | V06 | a | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 13 | 3 | story | V53 | c | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 14 | 1 | demo | V56 | c | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 14 | 2 | shader | V08 | c | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 14 | 3 | film or 3D | V31 | c | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 15 | 1 | story | V20 | b | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 15 | 2 | shader | V09 | c | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 15 | 3 | film or 3D | V25 | c | `V25-c.mp4` | V25 | TikTok, Reels, Shorts, X | ready | `/ai-film-maker/` |
| 16 | 1 | story | V23 | b | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 16 | 2 | demo | V57 | a | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 16 | 3 | film or 3D | V32 | a | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 17 | 1 | story | V43 | c | `V43-c.mp4` | V43 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 17 | 2 | shader | V10 | a | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 17 | 3 | film or 3D | V34 | b | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 18 | 1 | shader | V11 | c | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 18 | 2 | film or 3D | V50 | c | — | — | TikTok, Reels, Shorts, X | waiting | — |

## Why these fifteen first

From the Gatekeeper's ranking (`verdicts/ranking.md`: V27, V48, V29, V30, V01 strongest, V52 next) and the verdicts.
Styles take turns, so a few days hold two films or stories. The five weakest (V38, V39, V17, V07, V04) are on days 10 to 12.

| Card | Why in the first five days |
|---|---|
| V27 | The strongest film: a question, a wait, and a dog; it works with the sound off |
| V01 | A spectacle from its first frame, with the question in it |
| V48 | The best story: the answer is seen before it is said |
| V29 | The richest picture, one clear wish from first frame to last |
| V52 | Would rank sixth; the clearest explainer |
| V13 | A claim readable in the first frame, about a real place |
| V30 | Two jokes, and a face at the end |
| V05 | A city rises under its equation in the first second |
| V35 | One harbor changes look three times |
| V14 | The viewer loses a game within two seconds |
| V55 | A small story with no voice; the most lovable character so far |
| V37 | A table stands up within two seconds |
| V18 | The best written story, with pictures that act it |
| V49 | The Gatekeeper puts it among the five best |
| V41 | The most convincing demo, because the plan shown is real |

## The first nine, as a profile shows them

`media/E26-grid.jpg` (`tools/grid.py`): the covers of days 1 to 3, the three to pin on the top row, then the newest
first. A tile is taken to be the middle 3:4 of the cover; no profile on a phone was looked at.

- **Pin V27, V48, and V13:** a 3D film, a shadow story, and a map. V27 and V48 are the two the Gatekeeper ranks
  strongest, and V13's words are the easiest to read small. V29, ranked third, would put two 3D films side by side.
- Every tile's subject and large words read at 130 pixels across. The small figures on V01, and V35's chat, do not,
  and are not needed.
- V35 has a new cover: its chat said nothing at that size. It now shows two looks of one harbor under its own title.
- Upload each cover where the network takes a picture. Where it only takes a frame of the video, the headline on
  V01's and V35's covers is not there.

## The linked pages

Each was read on 2026-12-26, from its HTML; none was looked at in a browser.

| Page | Videos | Does it show or name what the video shows? |
|---|---|---|
| `/text-to-animation/` | V01, V02, V03, V04, V05, V07, V12, V14, V17, V21, V27, V29, V30, V24, V33, V43, V45, V46, V49, V51, V52, V55 | It names motion graphics drawn in code. It does not show these subjects or styles of film |
| `/ai-video-maker/` | V13, V16, V18, V19, V48 | Yes: Map Story, Whiteboard Sketch, Paper Theater, and Shadow Play, with the sky question. It says videos need a plan |
| `/ai-film-maker/` | V25, V35, V38 | Yes for V35 (two or three style frames) and V38 (a price on each video's card). V25 shows six looks, more than it says |
| `/ai-creative-agent/` | V36, V42 | Yes for V42 (a game in the browser you jump in). No for V36: it does not mention memory |
| `/ai-floor-plan-generator/` | V41 | Yes, exactly |
| `/blender-online/` | V26, V28, V37, V54 | Yes: Blender in a browser tab, with a table among its examples |
| `/` | V39, V40 | V40: the FAQ says a project keeps its files. V39: no: no page read here names MIDI |
