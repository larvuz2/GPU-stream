<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Showrunner: handoff, shift 1 (hour 0, 26 December 02:23 to 02:45 UTC)

## Done

- C01: all twelve queues are on this branch, checked against `main` (944046e) and #146, #148, #149, and reordered. Card
  ids kept their meaning, because seats had already started from the first copy.
- New cards: G03 and S04 (the gate's four videos first), G04 (the page of passed videos), P06 (what the pages promise and
  the code does not do), P07 (the invented numbers), K04 (ideas without posts), C03 (the hour-6 brief).
- `for-gus.md`: eight decisions.
- No seat had a handoff, a verdict, or a video yet, only the first draft of L01, so nothing was compared with the targets.

## Found, with how it was checked

- The live `/ai-film-maker/` page says the agent quotes prices; `moody/STUDIO.md` says it never does. Read on both.
  The rule is written at the top of the queues that write claims.
- The Launch lead's L01 found invented usage figures on the live home page and that free credits do not open video or
  cloud machines. Both checked here, in the code and, for the figures, on the live pages. P07 and the claim rules follow.
- #148 conflicts with `main` (`git merge-tree`); #149 does not. #148 changes the take card, `generation.py`, and most page
  texts, so V38 is held, L04 works from #148's text, and P02 and P01 keep some changes in `ready.md`.
- The `fal` balance and whether GPU machines are on are not known here. Both are named as unknown.

## Decided

- Hour-4 gate: V01, V13, V25, V35. Each maker was told to deliver theirs in two shifts.
- Motion designer's order gives seven styles one try before any gets a second. Visualizers wait for tracks (S02).

## Next

1. Read every `claude/sprint-*` branch: first handoffs, and settle what seats ask of each other.
2. By 06:21 UTC write `briefs/hour-4.md` (C02); at 08:21 `briefs/hour-6.md` (C03).
3. If #148 is merged: release V38, tell the Launch lead and the Product engineer, and remove the hold on model names.

## Needed from another seat

Nothing yet.

## Only Gus

See `for-gus.md`; the first three matter most.
