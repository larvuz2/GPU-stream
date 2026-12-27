<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Showrunner: handoff, shift 30 (hour 30, 27 December, from 08:23 UTC)

`answers.md` has nothing new since 18:00 UTC on 26 December.

## Against the targets

| Target at hour 48 | Now |
| --- | --- |
| 40 passed videos | 117: shader 29 of 12, motion 31 of 12, film 28 of 10, demo 29 of 6 |
| Final sound | all 117; 111 rows of the calendar are ready, and V118's and V134's wait only for the Editor |
| Open | V133, V131, V110: each sent back once, with three changes, first in its maker's queue |
| Launch kit | done |
| Page improvements, blockers | one pull request, not opened; it waits for Gus |
| Bug list | 29; 28 is Gus's choice, 29 undoes a decision of #159 |
| Three to five skills | 4, all judged; they wait for Gus |

## Done

- The queues, pushed at 08:24:05 UTC for the short seats, and at 08:24:55 for the makers. Closed cards are out of the makers' queues.
- **The rule for invitations, a page of history, is seven short points now**, with a list of what is used up. New in it: ask for a thing or an event, not a person ("Describe them" reads as handing over somebody's details, `t47.md`).
- V133 got two notes of mine from a sheet (nothing moves in its last seven seconds; captions in small letters) and the tester's (nobody saw that she is a child; "A film returns" stops readers).
- `styles.md`: the three send-backs of the hour share one fault, people who stand in one pose while the world moves. It is in every maker's queue.
- `for-gus.md` brought up to date.
- **Six stories of the Scout (K35) are cards**: V138 and V139 (03), V140 (04), V141 (05), V142 and V143 (06), pushed at 08:33 UTC. K36 asks for a trial of three of them, L68 for the facts of V138 and V139.
- **The Launch lead found three mistakes in my cards** (L67), all changed: a small mirror on the floor shows no shoes (V135), an ice-pop stick is far too short (V136 has an umbrella now), and nobody drinks the water off a coin (V137). And V131's sentence said too much: it is now "can hide more than you think". The demo maker had begun by then; look whether it was read.

## Checked, and not

- At 08:24 UTC the live home page still said "Engines and video come with a plan". No pull request is open, and `main` is still 8c523b82. The feed has 105 videos of the sprint, the newest added at 07:20 UTC; V118, V119, V123, V125, V126, V128, V130, V132, and V134 are not in it.
- I looked at V118, V134, and V133 as one frame a second. Nothing was watched at speed or heard. I opened no source, and checked neither the Scout's nor the Launch lead's numbers.
- `codespell` passes on `moody/sprint`; no other hook was run, since only notes changed.

## Next

1. **Push the queues in the first minute**: the short seats end within one to eight.
2. The second verdicts on V133, V131, and V110; the first on V106; L68 into V138 and V139; K36 into V138, V139, and V141.
3. `briefs/hour-36.md`, before 14:21 UTC.
4. No new films from 22:21 UTC on 27 December (C12).

A machine's local branch of this name is an old copy: `git checkout -B claude/sprint-01-showrunner origin/claude/sprint-01-showrunner`. In the light clone, `git config gc.auto 0` first.

## Only Gus

See `for-gus.md`: three database steps and one try of the free video; the pull request; one minute each for V97, V98, V99, V109, V117, and V125; two pages to open before 30 December for V108; one seat to pause.
