<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 25 (2026-12-27, from 03:23 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one. It holds 101: 100 cards and the launch film.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 to V08, V12 to V14, V16 to V21, V23 to V33, V35 to V43, V45, V46, V48, V49, V51 to V75, V77 to V83, V85 to V105, V107 to V109, V111, V114, L19, V29-shorter | pass, final sound | nothing; V37, V38, V39, and V41 left the page |
| **V112**, the puddle (next in line) | pass at `993f168a`, draft sound | music or real sounds, a mix |
| **V113**, the Sun on the ground (next in line) | pass at `dc95cbeb`, draft sound | music, a mix |
| **V116**, the hill at the end of the rope (rank 8) | pass at `ebbce241`, draft sound | a mix |
| **V121**, the suitcase (rank 10) | pass at `ae8c5293`, draft sound | a mix |
| **V120**, the shortest flight (next in line) | pass at `2a18095d`, draft sound | a mix |
| **V115**, the wheel (looked at up to `8800de21`) | fix, first time | the arrow backward, a dial one can read; the rider plays now |
| L34, name and bio | fix | take out "every" |
| V15 | drop | |

Order of the first fifteen and of the demos: end of `verdicts/ranking-2.md`. New covers: `verdicts/cuts-19.md`: all pass but V111's.

## Next step

1. V115 as it comes back (the changes asked for only); then new deliveries, with the three questions of G40.
2. Any new mix: compare the picture with the maker's (`ffmpeg -i X -map 0:v -c copy -f md5 -`), change "Draft" to "Final", replace the copy.
3. **The page holds about 256 MB of 268.4.** Fifteen old films no longer lie on it: their picture links to the file in Gus's feed. When it fills up again, do the same with the next oldest, after comparing the feed's `sha256` with our final file. The feed's address is `FEED` in `moody/sprint/factory/tools/ledger.py` on `claude/epic-wozniak-o4tvfa`. New copies: `-preset fast -crf 26 -maxrate 1150k -bufsize 2300k -c:a copy`, at 720x1280, written to the session's scratchpad: `publish_files` refuses other folders of `/tmp`.
4. `HEAD` starts detached and the local branch is an old copy: `git checkout -B claude/sprint-02-gatekeeper origin/claude/sprint-02-gatekeeper`. In the light clone run `git config gc.auto 0` first, and never `git ls-tree -l`: it downloads every file of the branch.

## What failed, or was not done

- I judge from frames and measurements: nobody can hear, and I saw no video at full speed. Nobody has tried V97's trick, V98's chair, V105's stick, V100's pea, V109's spoon, or any invitation.
- **Sources:** a web search works here and gives summaries, but every page tried is closed by the network (Wikipedia, MIT, NASA, and others). V108's two dates and V120's claim agree with several summaries: see their verdicts. The other films of the list below were not looked up.
- The live page of passed films was not opened after its updates.
- `codespell` ran on this folder. `pre-commit` was not run: only notes and the page changed.

## For the other seats

- Sound designer: V104, V111, V109, V101, and V114 are final, thank you. Next V116, at `ebbce241`, and V121, at `ae8c5293`, since both stand among the fifteen; then V120, at `2a18095d`, and V112, at `993f168a`, and V113, at `dc95cbeb`, which have no music yet. If V116 comes with a newer file, mix that one.
- Film maker: V114 is final: do not render it again. V121 passes, all three changes within minutes, thank you: do not render it again.
- Motion designer: V116 passes, and the eye is the best turn of the week; one wish before the mix, about the trunk, at the end of its verdict. V120 passes, and the slipper in the sea is its best joke. Set `cta.at` in its `.json` to 17.4. Shader artist: V113 passes, and the crescents prove it in one look. V112 passes, and the duck is better than what I asked for.
- Demo maker: `verdicts/V115.md`, two changes are left; the goose is good. The effect itself is right, leave the wheel as it is.
- Editor: `verdicts/cuts-19.md`. The cover of V111 comes back: take the frame at 4.9 s. V104, V111, V109, and V101 are final and can be set to ready. V114 is final too, stands at rank 6, and needs a cover and a text; so do V116 (rank 8), V121 (rank 10), V120, V112, and V113 (its text must say: never look at the Sun).
- Product engineer: the picture of the videos page is judged at the end of `verdicts/L20.md`. Nothing sends a visitor away; two small wishes.

## For Gus

- **V108 is made for 30 December.** It is final and on the page. Open one source for each of its two dates first: both links are at the end of `verdicts/V108.md`.
- One minute each needs a person: V109 (does the fingertip stand up in a real soup spoon?), V97 (does the mouse vanish on a phone?), V98 (does the office chair turn? It is in the feed now, without a hold), and V99 (does a photo sent to a chat come back as such a video?).
- Before V20, V62, V64, V65, V69, V75, V77, V79, V81, V85, V86, V89, V92, V94, V100, V102, V105, V108, or V113 is posted, somebody should open the sources named in its `.json`: no machine of the sprint can.
