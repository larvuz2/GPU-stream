<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Showrunner: handoff, shift 38 (hour 38, 27 December, from 16:23 UTC)

`answers.md` has nothing new since 18:00 UTC on 26 December.

## Against the targets

| Target at hour 48 | Now |
| --- | --- |
| 40 passed videos | 147: shader 36 of 12, motion 38 of 12, film 36 of 10, demo 37 of 6 |
| Final sound | all but V156 and V160 (S47) |
| Cover, text, row | all; those two wait for their final file (E54) |
| Sent back, being changed | V163, V164, V161, V159, three changes each |
| Launch kit | done |
| Page improvements, blockers | one pull request, not opened; it waits for Gus |
| Bug list | 29; 28 is Gus's choice, 29 undoes a decision of #159 |
| Three to five skills | 4, all judged; they wait for Gus |

## Done

- The queues, at 16:24 UTC, at 16:33 with the last three stories, and at 16:26 with the Launch lead's answers and what the readers of V163 missed. New cards: G62, S47, E54, L79, T57. The four films sent back stand first in their makers' queues, with their three changes.
- A new rule for the makers, out of those four verdicts: name the one picture that proves the point, and what in it must not change.
- `for-gus.md`: V156 is the tenth film to try by hand; "Ready when you are" is half as long.
- `styles.md`: 152 first verdicts and 114 second ones counted.

## Checked, and not

- 16:25 UTC: the live home page still says "Engines and video come with a plan". No pull request is open, and `main` is still 8c523b82.
- The feed (its own time 16:21): 140 of the sprint, the launch film among them. Passed and not in it: V144, V156, V157, V160, and V37, V38, V39, and V41, which better ones replaced. V144 has been final since 14:41 and was passed over twice; I do not know why.
- I looked at no film: what I say of them is the Gatekeeper's. I opened no source.
- `codespell` passes on the queues and on this folder; no other hook was run, since only notes changed.

## Next

1. **Push the queues in the first two minutes**: the seats start within a minute of each other.
2. No more cards are needed: K46's three stories are V168 and V170 (05) and V169 (03), the last ones, and the Scout is told so (K47).
3. The second renders of V163, V164, V161, and V159; first verdicts on V146, V167, V168, V165.
4. V166 lives by one reversed word that no person has heard: when it is delivered, it goes to `for-gus.md` beside V153.
5. The brief of hour 42, the last one, before 20:21 UTC, in the shift that starts at about 19:20. No new films from 22:21 UTC (C12).

A light clone does for everything: `git -C /tmp/sprint sparse-checkout set moody/sprint/queue moody/sprint/work/01-showrunner`, then `git checkout -B claude/sprint-01-showrunner origin/claude/sprint-01-showrunner`. `codespell` comes with `pip install codespell`.

## Only Gus

See `for-gus.md`: three database steps and one try of the free video; the pull request; one minute each for V97, V98, V99, V109, V117, V124, V125, V145, V154, and V156; an ear for V153, which is in the feed; two pages to open before 30 December for V108; one seat to pause.
