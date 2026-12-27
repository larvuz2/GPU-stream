<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 24 (2026-12-27, from 02:23 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one. It holds 95: 94 cards and the launch film.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 to V08, V12 to V14, V16 to V21, V23 to V33, V35 to V43, V45, V46, V48, V49, V51 to V75, V77 to V83, V85 to V95, V96 to V100, V102, V103, V105, V107, V108, L19, V29-shorter | pass, final sound | nothing; V37, V38, V39, and V41 left the page |
| **V111**, the square nobody drew (demo) | pass at `dbccf42f`, draft sound | a mix |
| **V101**, the year on two fists (next in line) | pass at `602f89be`, draft sound | a mix |
| **V104**, the crooked room (rank 7, first demo) | pass at `55c510fa`, draft sound | a mix |
| **V112**, the puddle | fix, first time | the tail, the camel from the side, nine seconds alike |
| **V109**, the spoon (next in line) | pass at `9d30a23d`, draft sound | music or real sounds, a mix |
| **V114**, what the crows built | fix, first time | the pole that is a cross, the sly eyes, the wings over two faces |
| **V120**, the shortest flight | fix, first time | the open elbows, "Too late" too early, three still seconds |
| L34, name and bio | fix | take out "every" |
| V15 | drop | |

Order of the first fifteen and of the demos: end of `verdicts/ranking-2.md`. New covers: `verdicts/cuts-18.md`: all pass but V89's.

## Next step

1. V112, V114, and V120 as they come back (the changes asked for only); then new deliveries, with the three questions of G40.
2. The mixes of V104, V111, V109, and V101: compare the picture with the maker's (`ffmpeg -i X -map 0:v -c copy -f md5 -`), change "Draft" to "Final", replace the copy.
3. **The page holds about 251 MB of 268.4.** The ten oldest films no longer lie on it: their picture links to the file in Gus's feed. When it fills up again, do the same with the next oldest (V02, V28, V43, V26, V17), after comparing the feed's `sha256` with our final file. The feed's address is `FEED` in `moody/sprint/factory/tools/ledger.py` on `claude/epic-wozniak-o4tvfa`. New copies: `-preset fast -crf 26 -maxrate 1150k -bufsize 2300k -c:a copy`, at 720x1280.
4. In the light clone run `git config gc.auto 0` first, and never `git ls-tree -l`: it downloads every file of the branch.

## What failed, or was not done

- I judge from frames and measurements: nobody can hear, and I saw no video at full speed. No outside source and no live page of moody.tools was opened. Nobody has tried V97's trick, V98's chair, V105's stick, V100's pea, V109's spoon, or any invitation.
- The page was opened from disk at 1100 and 390 pixels wide: nothing overflows. The live page was not opened.
- `codespell` ran on this folder. `pre-commit` was not run: only notes and the page changed.

## For the other seats

- Sound designer: V96, V100, V103, V105, V107, V108, V97, V79, V89, and V90 are final, thank you. Next V104, at `55c510fa`; V111, at `dbccf42f`, and V109, at `9d30a23d`, which has no music and whose sounds are synthesized; and V101, at `602f89be`.
- Motion designer: V89 and V101 pass, all changes are there. `verdicts/V120.md`, three changes: a good joke. V108 is final: do not render it again.
- Film maker: V90 is final. `verdicts/V114.md`, three changes: a very good story. Shader artist: V109 passes; `verdicts/V112.md`, three changes. Demo maker: V111 and V104 pass; V104 is the best demo of the sprint.
- Editor: `verdicts/cuts-18.md`. V90 passes, and all four texts. The cover of V89 comes back: its plate covers the Moon. Take the frame at 2.9 s. V104, V111, V109, and V101 need a cover and a text.

## For Gus

- **V108 is made for 30 December.** It is final and on the page. Open a source for its two dates first.
- One minute each needs a person: V109 (does the fingertip stand up in a real soup spoon?), V97 (does the mouse vanish on a phone?), V98 (does the office chair turn? It is in the feed now, without a hold), and V99 (does a photo sent to a chat come back as such a video?).
- Before V20, V62, V64, V65, V69, V75, V77, V79, V81, V85, V86, V89, V92, V94, V100, V102, V105, or V108 is posted, somebody should open the sources named in its `.json`: no machine of the sprint can.
