<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Calendar: two weeks, three posts a day

Twenty-five videos are ready for Gus to watch and post (checked 2026-12-26, about 09:00 UTC): **V01, V02, V03, V04,
V07, V12, V13, V14, V16, V17, V18, V19, V21, V25, V26, V27, V28, V30, V35, V36, V37, V39, V41, V42, and V43**. Rows
marked waiting have no passed video yet. The newest mixes of V07, V12, V21, V27, V30, and V42, and the repaired voices
of the older ones, are not judged by ear or otherwise: nobody in the sprint can hear, so listen before posting.

- A post is one video with one opening, sent to all four networks. Day 1 is the first day Gus posts. No hour of day is
  set: there are no results to choose one from.
- Openings: `a` as delivered, `b` headline, `c` cold open (for V02, V12 to V16, V21, V27, V30, V35, V37, V42,
  and V43 both `b` and `c`, where there are two, are cold opens, since a headline would cover what is on screen). They rotate across videos, so after the two weeks the kinds
  of opening can be compared over many videos. Posting one video three times would compare them more directly, but
  repeats it to the same followers.
- "Card" is the plan from the makers' queue order. When a card passes it takes the earliest open row of its style, the
  strongest first; a dropped card's row goes to the next of that style. V35 and V36 share a picture, so they are never on one day.
- "File" is under `media/` (what `tools/cut.py` wrote) unless it names another branch, where the delivered file stays;
  "Text" points into `posts.md`. Covers are `media/<card>-cover.jpg`.
- A row whose card is not delivered by hour 24 goes to a second opening of a video that passed. A dropped card's row
  goes to a new card of its style first. Days 15 and 16 hold the cards added after the two weeks were planned.
- "Leads to" is the page of moody.tools to link where a post can carry a link (X, the Shorts description): put it in the
  text in place of `moody.tools`. TikTok and Reels allow one link in the profile, which stays the home page. All the
  pages answered on 2026-12-26.

| Day | Slot | Style | Card | Opening | File | Text | Networks | State | Leads to |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | shader | V01 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V01.mp4` | V01 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 1 | 2 | film or 3D | V25 | c | `V25-c.mp4` | V25 | TikTok, Reels, Shorts, X | ready | `/ai-film-maker/` |
| 1 | 3 | demo | V35 | c | `V35-c.mp4` | V35 | TikTok, Reels, Shorts, X | ready | `/ai-film-maker/` |
| 2 | 1 | story | V13 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V13.mp4` | V13 | TikTok, Reels, Shorts, X | ready | `/ai-video-maker/` |
| 2 | 2 | shader | V03 | c | `V03-c.mp4` | V03 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 2 | 3 | story | V14 | b | `V14-b.mp4` | V14 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 3 | 1 | story | V18 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V18.mp4` | V18 | TikTok, Reels, Shorts, X | ready | `/ai-video-maker/` |
| 3 | 2 | demo | V36 | c | `V36-c.mp4` | V36 | TikTok, Reels, Shorts, X | ready | `/ai-creative-agent/` |
| 3 | 3 | shader | V04 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V04.mp4` | V04 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 4 | 1 | story | V16 | c | `V16-c.mp4` | V16 | TikTok, Reels, Shorts, X | ready | `/ai-video-maker/` |
| 4 | 2 | demo | V39 | c | `V39-c.mp4` | V39 | TikTok, Reels, Shorts, X | ready | `/` |
| 4 | 3 | demo | V41 | c | `V41-c.mp4` | V41 | TikTok, Reels, Shorts, X | ready | `/ai-floor-plan-generator/` |
| 5 | 1 | demo | V37 | c | `V37-c.mp4` | V37 | TikTok, Reels, Shorts, X | ready | `/blender-online/` |
| 5 | 2 | film or 3D | V28 | b | `V28-b.mp4` | V28 | TikTok, Reels, Shorts, X | ready | `/blender-online/` |
| 5 | 3 | shader | V02 | c | `V02-c.mp4` | V02 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 6 | 1 | story | V43 | c | `V43-c.mp4` | V43 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 6 | 2 | shader | V05 | b | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 6 | 3 | film or 3D | V26 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V26.mp4` | V26 | TikTok, Reels, Shorts, X | ready | `/blender-online/` |
| 7 | 1 | shader | V06 | a | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 7 | 2 | story | V19 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V19.mp4` | V19 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 7 | 3 | film or 3D | V30 | c | `V30-c.mp4` | V30 | TikTok, Reels, Shorts, X | ready | `/ai-film-maker/` |
| 8 | 1 | demo | V40 | b | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 8 | 2 | shader | V08 | c | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 8 | 3 | story | V17 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V17.mp4` | V17 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 9 | 1 | film or 3D | V31 | c | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 9 | 2 | demo | V38 | a | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 9 | 3 | shader | V12 | c | `V12-c.mp4` | V12 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 10 | 1 | story | V45 | a | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 10 | 2 | film or 3D | V29 | b | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 10 | 3 | story | V20 | b | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 11 | 1 | film or 3D | V33 | c | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 11 | 2 | shader | V07 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V07.mp4` | V07 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 11 | 3 | film or 3D | V27 | c | `V27-c.mp4` | V27 | TikTok, Reels, Shorts, X | ready | `/ai-film-maker/` |
| 12 | 1 | film or 3D | V32 | a | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 12 | 2 | shader | V09 | c | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 12 | 3 | story | V21 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V21.mp4` | V21 | TikTok, Reels, Shorts, X | ready | `/text-to-animation/` |
| 13 | 1 | film or 3D | V34 | b | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 13 | 2 | shader | V10 | a | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 13 | 3 | story | V23 | b | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 14 | 1 | shader | V11 | c | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 14 | 2 | story | V24 | b | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 14 | 3 | film or 3D | V49 | c | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 15 | 1 | story | V46 | a | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 15 | 2 | story | V47 | b | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 15 | 3 | film or 3D | V50 | c | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 16 | 1 | story | V48 | a | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 16 | 2 | shader | V51 | b | — | — | TikTok, Reels, Shorts, X | waiting | — |
| 16 | 3 | demo | V42 | c | `V42-c.mp4` | V42 | TikTok, Reels, Shorts, X | ready | `/` |

## Why each page

| Page | Videos | Reason |
|---|---|---|
| `/text-to-animation/` | V01, V02, V03, V04, V14, V17, V19, V43, V12, V07, V21 | It describes motion graphics drawn in code, which is what each of these is |
| `/ai-video-maker/` | V13, V16, V18 | It names Map Story, Whiteboard Sketch, and Paper Theater, and shows the sky question |
| `/ai-film-maker/` | V25, V35, V30, V27 | It says a look is chosen from two or three style frames |
| `/ai-creative-agent/` | V36 | It says what the agent is; it does not mention memory, which only `/privacy/` does |
| `/ai-floor-plan-generator/` | V41 | The page for exactly what the video shows |
| `/blender-online/` | V26, V28, V37 | The page for exactly what the video shows |
| `/` | V39, V42 | No page names MIDI, and the music page is about something else |
