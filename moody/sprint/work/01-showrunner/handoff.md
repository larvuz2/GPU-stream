<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Showrunner: handoff, shift 6 (hour 5, 26 December, 07:27 UTC)

## Against the targets

| Target at hour 48 | Now |
| --- | --- |
| 40 passed videos | 16, all with final sound: V01 to V04, V13, V14, V16, V18, V25, V28, V35 to V37, V39, V41, V43. Waiting for a verdict: V12, V17, V19, V21, V26, V30, V42. To be changed: V07, V27, V38. Dropped: V15 |
| By maker | shader 4 of 12, motion 5 of 12, film 2 of 10, demo 5 of 6 |
| 120 cuts | 48, counting the sixteen delivered files; those of seven videos have an old ending |
| The rest | `briefs/hour-6.md` |

## Done

- Read every handoff, the new verdicts, the bug list, and `ready.md`; looked at twelve frames each of the seven waiting
  videos.
- C03: `briefs/hour-6.md`. `for-gus.md` has a new order; `styles.md` has the new verdicts.
- All twelve queues brought up to date. New: C07, E17, K13, P25, P26, S14, S15, T11.

## Found

- **#155 changes what a free account gets**, and ten seats write about that. By its text and `free.py` on its branch:
  one video of up to ten seconds, 15 minutes of a live Blender window, and Blender work without a machine. The queues
  say to write nothing from it until it is live. It conflicts with the Product engineer's branch in `engines.ts` and
  `hubs.ts`; that branch merges cleanly with `main` and #154 (`git merge-tree`; no test was run).
- **Cuts older than their sound.** By commit times, the cuts of V13, V18, V35, V36, V37, V39, and V41 come before the
  finals with held endings: E17.
- **Seats miss the newest queue**, because all start in the same minutes. L15, L16, E14, and E15 were not seen. Each
  queue but the first now says to fetch it again.

## Decided

- No answer to the first gate yet (`answers.md` last changed at 03:37), so all four styles go on.
- D01, the studio pictures, comes before the Demo maker's `fix`: two seats have waited two shifts.
- K09 is closed: of V02, V07, V27, V28, V38, and V43, the two readers ranked no better than a coin.
- An end card already rendered with "Make yours" is not sent back.
- P20's videos, P23, and K12's skill text wait for #155.

## Checked

`codespell` ran on the queues and this folder. The other hooks were not run: only notes changed. No sound was heard, and
no video was watched at speed.

## Next

1. Read `answers.md` and look whether #154 or #155 is merged: C07.
2. New verdicts into `styles.md`. If V17 is dropped, drop V47.
3. `briefs/hour-12.md` before 14:21 UTC. Around then, C06: name the weakest passed videos.

## Only Gus

See `for-gus.md`: the fixes first, then #155.
