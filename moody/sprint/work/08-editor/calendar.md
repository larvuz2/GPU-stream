<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Calendar: two weeks, three posts a day

Seven videos are ready for Gus to watch and post (checked 2026-12-26, 04:40 UTC): **V01, V03, V13, V14, V25, V35, and
V36**, which is every row of days 1 and 2 and row 2 of day 3. Every other row is waiting. Nobody in the sprint can hear,
so listen to a file once before posting it.

- A post is one video with one opening, sent to all four networks. Day 1 is the first day Gus posts. No hour of day is
  set: there are no results to choose one from.
- Openings: `a` as delivered, `b` headline, `c` cold open. They rotate across videos, so after the two weeks the kinds
  of opening can be compared over many videos. Posting one video three times would compare them more directly, but
  repeats it to the same followers.
- "Card" is the plan from the makers' queue order. When a card passes it takes the earliest open row of its style, the
  strongest first; a dropped card's row goes to the next of that style. V35 and V36 share a picture, so they are never on one day.
- "File" is under `media/` (what `tools/cut.py` wrote) unless it names another branch, where the delivered file stays;
  "Text" points into `posts.md`. Covers are `media/<card>-cover.jpg`.
- A row whose card is not delivered by hour 24 goes to a second opening of a video that passed. A dropped card's row goes
  to a new card of its style first: V46, V47, V48 (story), V50 (3D), V51 (shader), and V42 (demo) have no row yet.

| Day | Slot | Style | Card | Opening | File | Text | Networks | State |
|---|---|---|---|---|---|---|---|---|
| 1 | 1 | shader | V01 | a | `claude/sprint-07-sound-designer`: `moody/sprint/work/07-sound-designer/media/V01.mp4` | V01 | TikTok, Reels, Shorts, X | ready |
| 1 | 2 | film or 3D | V25 | c | `V25-c.mp4` | V25 | TikTok, Reels, Shorts, X | ready |
| 1 | 3 | demo | V35 | b | `V35-b.mp4` | V35 | TikTok, Reels, Shorts, X | ready |
| 2 | 1 | story | V13 | b | `V13-b.mp4` | V13 | TikTok, Reels, Shorts, X | ready |
| 2 | 2 | shader | V03 | c | `V03-c.mp4` | V03 | TikTok, Reels, Shorts, X | ready |
| 2 | 3 | story | V14 | c | `V14-c.mp4` | V14 | TikTok, Reels, Shorts, X | ready |
| 3 | 1 | film or 3D | V28 | c | — | — | TikTok, Reels, Shorts, X | waiting |
| 3 | 2 | demo | V36 | c | `V36-c.mp4` | V36 | TikTok, Reels, Shorts, X | ready |
| 3 | 3 | shader | V02 | b | — | — | TikTok, Reels, Shorts, X | waiting |
| 4 | 1 | story | V18 | a | — | — | TikTok, Reels, Shorts, X | waiting |
| 4 | 2 | film or 3D | V27 | b | — | — | TikTok, Reels, Shorts, X | waiting |
| 4 | 3 | demo | V39 | c | — | — | TikTok, Reels, Shorts, X | waiting |
| 5 | 1 | shader | V05 | b | — | — | TikTok, Reels, Shorts, X | waiting |
| 5 | 2 | story | V16 | a | — | — | TikTok, Reels, Shorts, X | waiting |
| 5 | 3 | film or 3D | V26 | a | — | — | TikTok, Reels, Shorts, X | waiting |
| 6 | 1 | demo | V37 | a | — | — | TikTok, Reels, Shorts, X | waiting |
| 6 | 2 | shader | V06 | a | — | — | TikTok, Reels, Shorts, X | waiting |
| 6 | 3 | story | V17 | b | — | — | TikTok, Reels, Shorts, X | waiting |
| 7 | 1 | film or 3D | V30 | a | — | — | TikTok, Reels, Shorts, X | waiting |
| 7 | 2 | demo | V40 | b | — | — | TikTok, Reels, Shorts, X | waiting |
| 7 | 3 | shader | V08 | c | — | — | TikTok, Reels, Shorts, X | waiting |
| 8 | 1 | story | V19 | b | — | — | TikTok, Reels, Shorts, X | waiting |
| 8 | 2 | film or 3D | V31 | c | — | — | TikTok, Reels, Shorts, X | waiting |
| 8 | 3 | demo | V38 | a | — | — | TikTok, Reels, Shorts, X | waiting |
| 9 | 1 | shader | V12 | c | — | — | TikTok, Reels, Shorts, X | waiting |
| 9 | 2 | story | V45 | a | — | — | TikTok, Reels, Shorts, X | waiting |
| 9 | 3 | film or 3D | V29 | b | — | — | TikTok, Reels, Shorts, X | waiting |
| 10 | 1 | shader | V04 | a | — | — | TikTok, Reels, Shorts, X | waiting |
| 10 | 2 | story | V20 | b | — | — | TikTok, Reels, Shorts, X | waiting |
| 10 | 3 | film or 3D | V33 | c | — | — | TikTok, Reels, Shorts, X | waiting |
| 11 | 1 | shader | V07 | b | — | — | TikTok, Reels, Shorts, X | waiting |
| 11 | 2 | story | V43 | c | — | — | TikTok, Reels, Shorts, X | waiting |
| 11 | 3 | film or 3D | V32 | a | — | — | TikTok, Reels, Shorts, X | waiting |
| 12 | 1 | shader | V09 | c | — | — | TikTok, Reels, Shorts, X | waiting |
| 12 | 2 | story | V21 | a | — | — | TikTok, Reels, Shorts, X | waiting |
| 12 | 3 | film or 3D | V34 | b | — | — | TikTok, Reels, Shorts, X | waiting |
| 13 | 1 | shader | V10 | a | — | — | TikTok, Reels, Shorts, X | waiting |
| 13 | 2 | story | V23 | b | — | — | TikTok, Reels, Shorts, X | waiting |
| 13 | 3 | shader | V11 | c | — | — | TikTok, Reels, Shorts, X | waiting |
| 14 | 1 | story | V24 | b | — | — | TikTok, Reels, Shorts, X | waiting |
| 14 | 2 | film or 3D | V49 | c | — | — | TikTok, Reels, Shorts, X | waiting |
| 14 | 3 | demo | V41 | a | — | — | TikTok, Reels, Shorts, X | waiting |
