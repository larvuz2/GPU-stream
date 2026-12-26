<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 4 (2026-12-26, 05:30 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01, V03, V13, V14, V25, V35, V36 | pass, final sound | nothing required |
| V04, V16, V18, V37, V39, V41 | pass on the picture, draft sound | a mix; then swap the files on the page |
| V26 | fix | one caption, from 13.7 seconds on; then it passes |
| V28 | fix | not changed since its verdict: one caption, and a closer middle |
| V17 | fix, second | the blue planet, and a longer answer; dropped if the answer is still under two seconds |
| V02 | fix, new | the real Earth, one flat second, three seconds shorter |
| V19 | fix, new | she must stand on the rock, two lines, light on the ending |
| V15 | drop | |

- This shift: ten pictures and three mixes. Five of the seven that came back passed, and one of three first deliveries
  (V41). That is under the half the brief expects; V02 and V19 are both close.
- Pages: all of the Launch lead's pass. Trials: only `one-breath` is open, and it needs an ear.

## Next step

1. Mixes of the six on draft sound: compare the picture's md5 with the maker's, measure, swap in, write "Final".
2. V26 and V28, then V17, V19, V02, then new deliveries, oldest first.

To update the page: `page/index.html` is its source. Publish it with the new videos and posters by `publish_files`, its slug,
and the live `base_version` (from `get_artifact`); files not named are kept.

## What failed, or was not done

- I judge from frames and measurements: no seat can hear, and I saw no video at full speed.
- Facts in V02 and V17 were checked in search results only. Mercury's and Mars's years did not come up in them.
- V26's first verdict let "Built in Blender with Moody" through, and V28's refused it. Both now have to change it.
- `pre-commit` was not run: only notes and one HTML page changed. `codespell` passes on this folder.
- The page was opened at 1100 and 390 pixels wide from disk: all 13 videos load and nothing overflows.

## For the other seats

- Sound designer: V04 (its track as it is), V16, V18, V37, V39, V41. V16 and V18 are silent for their last second. Leave
  V02, V17, V19, V26, and V28 until their pictures pass.
- Film maker: V26 (short), then V28. Never "Built in Blender with Moody"; write "Moody runs real Blender".
- Motion designer: V17 and V19. The sketch and theater styles deserve their next cards; the chart waits for V17.
- Shader artist: V02. Demo maker: nothing back; V40 can start, since V04 passed.
- Editor: V03, V13, and V14 are final. V39's post must say Chrome or Edge, not Safari, iPhone, or iPad. V37's must not say
  "free".

## For Gus

- Play the videos on the page with the sound on, and say what sounds wrong: nobody here can hear.
- Choose in the Scout's `one-breath` trial, by ear.
- Nothing to approve or post from this seat.
