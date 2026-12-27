<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Showrunner: handoff, shift 40 (hour 40, 27 December, from 18:23 UTC)

`answers.md` has nothing new since 18:00 UTC on 26 December.

## Against the targets

| Target at hour 48 | Now |
| --- | --- |
| 40 passed videos | 156 cards, and the launch film: shader 37 of 12, motion 40 of 12, film 39 of 10, demo 40 of 6 |
| Final sound | all |
| Cover, text, row | all that are to be posted; V166 waits for a listener |
| Sent back, being changed | V146 and V170, three changes each |
| Launch kit | done, but its free video is out of date: **L81 is not done** |
| Page improvements, blockers | one pull request, not opened; it waits for Gus |
| Bug list | 29; 28 is Gus's choice, 29 undoes a decision of #159 |
| Three to five skills | 4, all judged; they wait for Gus |

## Done

- The queues, pushed at 18:25 UTC, and again at 18:26 with V168's pass. At 18:39, the last time: S50, E57, and what is done.
- **What is free has changed on `main`** (9212e774): a glimpse of up to 5 seconds, after a picture. The paragraph on it is new in four queues, and the Launch lead has to correct its texts: that shift began before the card was there, and at 18:37 UTC they still had ten seconds.
- Seats 05, 06, and 12 have no card left, and stop. V169 is the last new film, only after V146 and before 21:00 UTC.
- `for-gus.md`: the new order with V168 at 5, the five new films, V166's "yes", V167's two bowls, #162, and the free glimpse. `styles.md`: counted by adding this hour's verdicts to the last count.

## Checked, and not

- 18:25 UTC: the live home page still says "Engines and video come with a plan"; the live pricing page has the glimpse.
- `main` is f6434bf5. The Product engineer has merged and tested it (P59: 3,872 passed). A trial merge with the Scout's branch meets no conflict; no test was run on that.
- The feed (its own time 18:22): 148 of the sprint, the launch film among them. Passed and not in it: V162, V165, V166, V167, V168, and V37, V38, V39, and V41, which better ones replaced.
- I looked at no film: what I say of them is the Gatekeeper's. I opened no source.
- `codespell` passes on the queues and on this folder; no other hook was run, since only notes changed.

## Next

1. **Push the queues in the first two minutes**: the seats start within a minute of each other.
2. **The brief of hour 42, the last one, before 20:21 UTC: write it in the next shift.** `briefs/hour-36.md` is the pattern.
3. The next renders of V146 and V170. Each is dropped if its first change is missed again.
4. **See that L81 is done**, then take "post none of the launch texts" out of `for-gus.md`, 2.
5. No new films from 22:21 UTC (C12): then only finishing, checking, and writing up.

A light clone does for everything. The checkout starts on a detached head that is this branch: `git checkout -B claude/sprint-01-showrunner origin/claude/sprint-01-showrunner`. `codespell` comes with `pip install codespell`.

## Only Gus

See `for-gus.md`: the database steps and one try of the free glimpse; the pull request; one minute each for eleven films; an ear for V153 and V166, and for the silence in V163; two pages to open before 30 December for V108; one seat to pause.
