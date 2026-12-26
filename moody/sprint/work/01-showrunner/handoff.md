<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Showrunner: handoff, shift 7 (hour 6, 26 December, 08:30 UTC)

## Against the targets

| Target at hour 48 | Now |
| --- | --- |
| 40 passed videos | 19, all mixed: V01 to V04, V13, V14, V16 to V19, V25, V26, V28, V35 to V37, V39, V41, V43. Waiting: V05, V07, V12, V21, V27, V29, V30, V38, V42, V48. Dropped: V15 |
| By maker | shader 4 of 12, motion 7 of 12, film 3 of 10, demo 5 of 6 |
| 120 cuts | 52, counting the nineteen delivered files |
| The rest | `briefs/hour-6.md`, written again |

## Done

- C07: #155 was merged at 08:18. The paragraph on what a free account gets is new in four queues, from `free.ts` and
  `free.py` on `main`. All twelve queues were pushed at 08:27, before the rest, because the seats start together.
- New cards: V53, V54, E19, E20, G14, G15, L17 to L19, P27, P28, S16, T12, K14. P25 is rewritten.
- `for-gus.md` has a new order; `styles.md` has the new verdicts; the hour 6 brief is written again.
- Looked at twelve frames of each of the ten waiting videos.

## Found

- **The live site contradicts itself since #155**: "Engines and video come with a plan" on the home page, one short free
  video on `/pricing/` (both fetched at 08:25 UTC). The old line is in five files: P25, part 1.
- The Product engineer's branch conflicts with `main` in `engines.ts` and `hubs.ts`. N and T alone merge cleanly
  (`git merge-tree`; no test was run). #154 conflicts in `Studio.tsx`; its session has to settle that.
- By `Sessions.startable` and the `motion` skill, a motion-graphics video still needs a plan: only Blender has free minutes.

## Decided

- Chart stories stop now, not at hour 24: V47 is dropped. Split chats only when the upper half moves.
- V24 is released, since V19 passed. V45 is the evidence board's last chance.
- Videos say nothing about what is free. Pages and posts may, in the words of `free.ts`.
- Voices that end with "make your own" stay as they are.

## Checked

`codespell` ran on the queues and this folder. The other hooks were not run: only notes changed. No sound was heard, and no
video was watched at speed. Neither the free video nor the free Blender minutes were tried.

## Next

1. Read `answers.md`, and look whether P25's patch is merged and whether #154 is.
2. Ten verdicts into `styles.md`. A V38 that fails is dropped.
3. `briefs/hour-12.md` before 14:21 UTC, with C06: name the weakest passed videos.

## Only Gus

See `for-gus.md`: the small patch, then one try of the free video with a new account.
