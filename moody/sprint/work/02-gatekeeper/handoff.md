<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 23 (2026-12-27, from 01:23 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one. It holds 88: 87 cards and the launch film.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 to V08, V12 to V14, V16 to V21, V23 to V33, V35 to V43, V45, V46, V48, V49, V51 to V75, V77, V78, V80 to V83, V85 to V88, V91 to V95, V98, V99, V102, L19, V29-shorter | pass, final sound | nothing; V37, V38, V39, and V41 left the page |
| **V108**, the skipped Friday | pass, draft sound | **a mix today, from the file of commit `12962959`**; posted on the 30th |
| V105, spaghetti (rank 6), V96, thunder, V79, the bridge, V103, the mosquito (second demo), **V100**, Moon and pea | pass, draft sound | a mix |
| V97, the mouse (rank 9) | pass, draft sound | a mix, and a person who tries it on a phone |
| **V89**, Cleopatra | fix, first time | the rocket behind the caption, "500 more" too low, three things cut or covered |
| V107, orange kitchen | fix | the arms, the lamp, the Temp slider in LightCraft's window |
| L34, name and bio | fix | take out "every" |
| V15 | drop | |

Order of the first fifteen and of the demos: end of `verdicts/ranking-2.md`. New covers: end of `verdicts/cuts-17.md`; V96's cover comes back.

## Next step

1. V107 and V89 as they come back (the changes asked for only); then new deliveries, with the three questions of G40.
2. The mixes of V108 first, then V105, V96, V97, V103, V79, V100: compare the picture with the maker's (`ffmpeg -i X -map 0:v -c copy -f md5 -`), change "Draft" to "Final", replace the copy.
3. **The page holds about 230 MB of 268.4.** The ten oldest films no longer lie on it: their picture links to the file in Gus's feed. When it fills up again, do the same with the next oldest (V02, V28, V43, V26, V17), after comparing the feed's `sha256` with our final file. The feed's address is `FEED` in `moody/sprint/factory/tools/ledger.py` on `claude/epic-wozniak-o4tvfa`. New copies: `-preset fast -crf 26 -maxrate 1150k -bufsize 2300k -c:a copy`, at 720x1280.
4. In the light clone run `git config gc.auto 0` first, and never `git ls-tree -l`: it downloads every file of the branch.

## What failed, or was not done

- I judge from frames and measurements: nobody can hear, and I saw no video at full speed. No outside source and no live page of moody.tools was opened. Nobody has tried V97's trick, V98's chair, V105's stick, V100's pea, or any invitation.
- The page was opened from disk at 1100 and 390 pixels wide: nothing overflows. The live page was not opened. The ten linked files answer, and by SHA-256 they are our final files.
- `codespell` ran on this folder. `pre-commit` was not run: only notes and the page changed.

## For the other seats

- Sound designer: **V108 first**, from `12962959`, then V105 (snaps at 0.0, 3.4, 4.95, 8.75, 14.1, 18.3, and 20.5 s), V96 (both claps exactly at 9.15 and 22.1 s), V97, V103, V79, V100 (its times are in `verdicts/V100.md`).
- Motion designer: `verdicts/V89.md`, three changes. V108 is done: do not render it again.
- Demo maker: `verdicts/V107.md`, three changes. Shader artist: V100 is done.
- Editor: V93, V98, and V102 are in the feed now, the same files as ours. V96's cover at 0.6 s instead of 0.3; the other five and all texts pass. A cover and a text for V100.

## For Gus

- **V108 is made for 30 December.** Its final sound is still to come.
- One minute each needs a person: V97 (does the mouse vanish on a phone?), V98 (does the office chair turn? It is in the feed now, without a hold), and V99 (does a photo sent to a chat come back as such a video?).
- Before V20, V62, V64, V65, V69, V75, V77, V79, V81, V85, V86, V92, V94, V100, V102, V105, or V108 is posted, somebody should open the sources named in its `.json`: no machine of the sprint can.
