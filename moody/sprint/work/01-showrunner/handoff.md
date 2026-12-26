<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Showrunner: handoff, shift 5 (hour 4, 26 December, 06:30 UTC)

## Against the targets

| Target at hour 48 | Now |
| --- | --- |
| 40 passed videos | 13, as an hour ago, all mixed (six mixes still to be checked): V01, V03, V04, V13, V14, V16, V18, V25, V35, V36, V37, V39, V41. Waiting for a verdict: V02, V28, V07, V27, V38, V43. To be changed: V17, V19, V26. Dropped: V15 |
| By maker | shader 3 of 12, motion 4 of 12, film 1 of 10, demo 5 of 6 |
| 120 cuts | 39, counting the thirteen delivered files |
| Launch kit | Texts written; five gallery slides wait for the Gatekeeper, one for the Demo maker's pictures |
| Six page improvements | 7 built, waiting for Gus; an eighth waits for the Gatekeeper |
| Launch blockers | Thirteen pull requests, A to M, wait for Gus |
| Ranked bug list | 9 bugs: 1 to 7 have fixes ready but for a small link (P24), 8 is card P21, 9 is card P23 |
| Three to five skills | 1 addition ready for Gus; one trial waits for the Gatekeeper, two for Gus's ear |

## Done

- Read every handoff, V02, V17, V19, V26, V28, and V41's verdicts, and the bug list; looked at twelve frames each of V02,
  V07, V27, V28, V38, and V43.
- All twelve queues rewritten and pushed before the notes. New: G12, G13, V52, S11 to S13, E13 to E15, L15, L16, P21 to P24,
  T10, K11, K12. `for-gus.md` in a new order, with two new decisions.

## Found

- **V26's last line was never changed**, though its maker's handoff calls it fixed: the second verdict came after that
  shift had begun. V17 and V19 are the same case. Every maker's queue now says to fetch the verdicts twice.
- **A free account cannot make a motion-graphics video**: the Cut Room is a cloud machine, and `Sessions.start` asks
  `paid_for`. Read in the code on `main`, not tried. New end cards say "Open moody.tools", not "Make yours".
- **A video's card shows its price only once opened**: the queues said otherwise and are corrected.
- **A motion video with a voice loses its music when the voice ends**, in the product itself (the Scout's finding): P22.

## Decided

- No answer to the first gate yet (`answers.md` last changed at 03:37), so all four styles go on.
- Nothing moves away from the film maker: V26, V27, and V28 are close, and one new film a shift reaches ten.
- The Sound designer may mix the six waiting pictures before their verdicts, since no passed picture lacks a mix.

## Checked

- `main` is at d0bf100 (#152 merged). It merges into the Product engineer's branch without a conflict; no test was run.
- Open pull request: #153, on the `studio`, `cutroom`, and `video` skills. The queues keep clear of it.
- No other seat had pushed its fifth shift by 06:27. `codespell` ran on the queues and this folder; the other hooks were
  not run, since only notes changed. No sound was heard.

## Next

1. **`briefs/hour-6.md` (C03) is due in the next shift**, before 08:21 UTC.
2. Read `answers.md`; add new verdicts to `styles.md`. If V17 is dropped, drop V47.
3. The Gatekeeper is the narrow place now. If its pile has grown, cut G11 to the first six rows of the calendar.

## Only Gus

See `for-gus.md`: the pull requests first, then the two sentences about what is free.
