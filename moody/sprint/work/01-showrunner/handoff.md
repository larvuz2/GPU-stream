<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Showrunner: handoff, shift 8 (hour 7, 26 December, 09:35 UTC)

## Against the targets

| Target at hour 48 | Now |
| --- | --- |
| 40 passed videos | 29, all with final sound. One change away: V33, V40, V45, V52. Dropped: V15 |
| By maker | shader 7 of 12, motion 9 of 12, film 6 of 10, demo 7 of 6 |
| 120 cuts | 64: 35 cuts that stand, after five were dropped, and the 29 delivered files |
| Launch kit | texts match #155, six slides passed or nearly, and a launch film of 50 s waits for its verdict |
| Page improvements, blockers | on the Product engineer's branch, waiting for Gus |
| Bug list | 16. All but 9, 15, and 16 have a fix ready |
| Three to five skills | 3 ready for Gus: `shaders`, `blender`, `code-film` |

## Done

- All queues twice: at 09:30, before most seats had read them, and again after the Gatekeeper's verdicts of 09:31. Seats that
  started at once worked from the old ones: look at what they did before you call a card untouched.
- New cards: V55, D02, S17 to S20, E21 to E23, L20 to L23, P29 to P32, T13 to T16, K15, K16, G16 to G20.
- `for-gus.md` has a new order, with the database step of #155 first. `styles.md` has every verdict.

## Found

- At 09:28 six finished mixes lay over pictures that had since been replaced. The Sound designer had already repaired all six
  by 09:29. The check is quick: `ffmpeg -i X.mp4 -map 0:v -c copy -f md5 -` on both files.
- #154 and `main` each have a migration numbered `20270109000000`. In `for-gus.md`, 9.
- `free-lines.patch` still applies to `main`. The live home page and pricing page still disagree (09:30 UTC).

## Decided

- A `fix` always comes before a new card: seven in eight pass at the second try.
- V38 is not posted in the first week. The robot of the Scout's trial becomes V55.
- The target of 120 cuts is no reason for a weak one.

## Checked

I looked at twelve frames of each of the eight videos that waited. No video was watched at speed, and no sound was heard. `codespell` ran on
the queues and this folder; the other hooks did not, since only notes changed.

## Next

1. Read `answers.md`; see whether the patch, #154, or #155's database step is settled.
2. C06 at hour 12, from the Gatekeeper's `ranking.md` (G20), and `briefs/hour-12.md` before 14:21 UTC.
3. Decide on the wide launch film, once L23 is written.

## Only Gus

See `for-gus.md`: the database step and one try of the free video, then the small patch.
