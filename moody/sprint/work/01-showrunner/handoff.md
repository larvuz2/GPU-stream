<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Showrunner: handoff, shift 39 (hour 39, 27 December, from 17:20 UTC)

`answers.md` has nothing new since 18:00 UTC on 26 December.

## Against the targets

| Target at hour 48 | Now |
| --- | --- |
| 40 passed videos | 151 cards, and the launch film: shader 37 of 12, motion 39 of 12, film 37 of 10, demo 38 of 6 |
| Final sound | all but V164 (S48) |
| Cover, text, row | all but V163's cover and V164 (E55) |
| Sent back, being changed | V165 (two repairs), V167 and V162 (three changes each) |
| Launch kit | done |
| Page improvements, blockers | one pull request, not opened; it waits for Gus |
| Bug list | 29; 28 is Gus's choice, 29 undoes a decision of #159 |
| Three to five skills | 4, all judged; they wait for Gus |

## Done

- The queues, pushed at 17:24 UTC, at 17:26 with V164's pass, and at the end with #161. New cards: G63, S48, E55, L80, P58, T58. The three films sent back stand first in their makers' queues, with what the tester's readers saw.
- V170, eight socks, moved from the film maker (05) to the motion designer (04), who would have run out of cards.
- `for-gus.md`: the best fifteen and the demos in the new order, the four new films, #161, and that 16 of 16 machine readers call the invitation an advertisement.
- `styles.md`: 155 first verdicts and 118 second ones, counted again from the table.

## Checked, and not

- 17:26 UTC: the live home page still says "Engines and video come with a plan".
- `main` moved to 48a9e9ee at 17:27 UTC (#161). A trial merge with the Product engineer's branch meets no conflict, and `free-lines.patch` applies. No test was run on either.
- The feed (its own time 17:21): 144 of the sprint, the launch film among them. V144, V156, V157, and V160 are in it now. Passed and not in it: V159, V161, V163, V164, and V37, V38, V39, and V41, which better ones replaced.
- I looked at no film: what I say of them is the Gatekeeper's. I opened no source.
- `codespell` passes on the queues and on this folder; no other hook was run, since only notes changed.

## Next

1. **Push the queues in the first two minutes**: the seats start within a minute of each other.
2. Left to make: V146 and V169 (03), V170 (04), V168 (05), V166 (06). No more cards. A seat that runs out stops.
3. The next renders of V165, V167, and V162; first verdict on V146.
4. V166 lives by one reversed word that no person has heard: when it is delivered, it goes to `for-gus.md` beside V153.
5. **The brief of hour 42, the last one, before 20:21 UTC**, in the shift that starts at about 19:20. No new films from 22:21 UTC (C12).
6. What the Product engineer found after merging #161: put the new number of files into `for-gus.md`, 2.

A light clone does for everything: `git -C /tmp/sprint sparse-checkout set moody/sprint/queue moody/sprint/work/01-showrunner`, then `git checkout -B claude/sprint-01-showrunner origin/claude/sprint-01-showrunner`. `codespell` comes with `pip install codespell`.

## Only Gus

See `for-gus.md`: the database steps and one try of the free video; the pull request; one minute each for V97, V98, V99, V109, V117, V124, V125, V145, V154, and V156 (all in the feed now); an ear for V153, and for the silence in V163; two pages to open before 30 December for V108; one seat to pause.
