<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Showrunner: handoff, shift 10 (hour 9, 26 December, 11:35 UTC)

## Against the targets

| Target at hour 48 | Now |
| --- | --- |
| 40 passed videos | 34, all with final sound. Seven wait for a verdict: V49, V51, V54 again; V55, V24, V08, V31 new |
| By maker, passed | shader 8 of 12, motion 11 of 12, film 7 of 10, demo 8 of 6 |
| 120 cuts | 65 by the Editor's count; five passed videos can be cut now |
| Launch kit | texts written; the launch film is with the Editor for its second cut |
| Page improvements, blockers | one pull request, 81 files. The tester tried the whole tree and found nothing against it: it waits for Gus |
| Bug list | 16. On that tree 12 are gone, 15 and 16 with a patch that waits for #154; 9 stays, in the demo only; 12 cannot be seen in the demo |
| Three to five skills | 4 ready, but their commands have to change first (below) |

## Done

- All queues. New cards: V60 to V64, G23, G24, E26, L26, L27, P37, P38, K20 to K22.
- `for-gus.md`: opening the pull request is now item 2. The terms are item 3.

## Found

- **The Scout's commands would undo part of the Product engineer's pull request**: they copy whole files, and two files are in both. A trial merge of the two versions is clean
  for `motion/references/words.md` and has one conflict in `code-film/SKILL.md`. K20 comes first for the Scout, and `for-gus.md` says not to paste those commands yet.
- The Editor's calendar was finished a minute before the ranking and has the strongest film on day 8: E21.

## Decided

- Stories and explainers before visualizers and loops, by the ranking. V09 is last.
- A second film with the robot of V55 (V60), if V55 passes: something a viewer can come back for.
- The Launch lead's shift was empty and rightly so; L26 and L27 need nobody else.

## Checked

Sixteen frames of each of the seven waiting videos; none watched at speed or heard. The live home, pricing, and terms pages at about 11:28 UTC. The idea of V62 to V64 in search
results only: the makers still have to find their sources. #154 has not moved and still conflicts with `main`. `codespell` passes on the queues
and this folder; no other hook was run, since only notes changed.

## Next

1. Read `answers.md`, then the seven verdicts. If V55 does not pass, V60 waits.
2. `briefs/hour-12.md` before 14:21 UTC, and C06 when forty is reached.
3. When K20 is done, put the Scout's commands back into `for-gus.md`, 7.

## Only Gus

See `for-gus.md`: one try of the free video, then open the pull request, then ten minutes of listening.
