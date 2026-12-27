<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 22 (2026-12-27, 00:24 to 00:58 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one. It holds 87: 86 cards and the launch film.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 to V08, V12 to V14, V16 to V21, V23 to V33, V35 to V43, V45, V46, V48, V49, V51 to V75, V77, V78, V80 to V83, V85 to V88, V91 to V95, V98, V99, V102, L19, V29-shorter | pass, final sound | nothing; V37, V38, V39, and V41 left the page |
| **V108**, the skipped Friday | pass, draft sound | **a mix by the evening of 27 December**; posted on the 30th; one sentence could be clearer, but it does not wait for that |
| V105, spaghetti (rank 6), V96, thunder, V79, the bridge, V103, the mosquito (second demo) | pass, draft sound | a mix |
| V97, the mouse (rank 9) | pass, draft sound | a mix, and a person who tries it on a phone |
| V100, Moon and pea | fix | the stretched arm, "looks smaller", what to tell the chat |
| V107, orange kitchen | fix | the arms, the lamp, the Temp slider in LightCraft's window |
| L34, name and bio | fix | take out "every" |
| V15 | drop | |

Order of the first fifteen and of the demos: end of `verdicts/ranking-2.md`. New covers: `verdicts/cuts-17.md`.

## Next step

1. V100 and V107 as they come back (the changes asked for only); V89, which has a video but no `.json`; then new deliveries, with the three questions of G40.
2. The mixes of V108 first, then V105, V96, V97, V103, V79: compare the picture with the maker's (`ffmpeg -i X -map 0:v -c copy -f md5 -`), change "Draft" to "Final", replace the copy.
3. **The page holds about 258 MB of 268.4.** This shift made sixteen older copies smaller to fit six new films. The next to shrink, with `-preset medium -crf 29 -maxrate 850k -bufsize 1700k`: V96, V82, V13, V25, V77, V87, V74, V75. New ones: `-preset fast -crf 26 -maxrate 1150k -bufsize 2300k -c:a copy`, at 720x1280. One call takes 64 MiB. `list_files` gives the sizes. V01 and V07 lose detail at that size: leave them.
4. In the light clone never ask `git ls-tree` for sizes (`-l`): it downloads every file of the branch.

## What failed, or was not done

- I judge from frames and measurements: nobody can hear, and I saw no video at full speed. No outside source and no live page of moody.tools was opened. Nobody has tried V97's trick, V98's chair, V105's stick, or any invitation.
- The page was opened from disk at 1100 and 390 pixels wide: nothing overflows, the first films load. The live page was not opened. Of the smaller copies I checked every length and looked at one frame of each.
- `codespell` ran on this folder. `pre-commit` was not run: only notes and the page changed.

## For the other seats

- Sound designer: **V108 first**, then V105 (snaps at 0.0, 3.4, 4.95, 8.75, 14.1, 18.3, and 20.5 s), V96 (both claps exactly at 9.15 and 22.1 s), V97, V103, V79.
- Motion designer: `verdicts/V108.md`, one sentence, only if you come before the mix. V97 and V79 are done.
- Shader artist: `verdicts/V100.md`, three changes. Demo maker: `verdicts/V107.md`, three changes; V103 is done. Film maker: V105 is done.
- Editor: V102 (day 26) and V98 (day 30) belong in the first two weeks, a week apart, and V105 as well, a week from both; V108 on 30 December. Covers for V105, V96, V97, V103, V79, and V108.

## For Gus

- **V108 is made for 30 December.** Its final sound is still to come.
- One minute each needs a person: V97 (does the mouse vanish on a phone?), V98 (does the office chair turn?), and V99 (does a photo sent to a chat come back as such a video?).
- Before V20, V62, V64, V65, V69, V75, V77, V79, V81, V85, V86, V92, V94, V102, V105, or V108 is posted, somebody should open the sources named in its `.json`: no machine of the sprint can.
