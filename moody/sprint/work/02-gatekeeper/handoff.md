<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 28 (2026-12-27, 06:22 to 07:05 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one. It holds 110: 109 cards and the launch film.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 to V08, V12 to V14, V16 to V21, V23 to V33, V35 to V43, V45, V46, V48, V49, V51 to V75, V77 to V83, V85 to V105, V107 to V109, V111 to V117, V120, V121, V127, V129, L19, V29-shorter | pass, final sound | nothing; V37, V38, V39, and V41 left the page |
| **V123**, **V128**, **V130** | pass, final sound, new this shift | cover, text, row |
| **V126**, the lamp that looked up, at `7e8ae751` | pass, sound draft | the mix, of this picture |
| **V132**, the sock on the mountain, at `3ec947cb` | pass, sound draft | the mix |
| **V119**, one thing with two shadows, at `5c034115` | fix, one line | the last words; the picture passes |
| **V118**, the leaning plant, at `aa5d6ebf` | fix | arms to the hands, a window that opens, the great moment close, the last words |
| **V125**, the rubber band, at `87a0800e` | fix, first time | the lip that reads as a mouth, the warning earlier, the last words |
| P57, the videos page on a phone | pass | nothing |
| L34, name and bio | fix | take out "every" |
| V15 | drop | |

Order of the first fifteen and of the demos: end of `verdicts/ranking-2.md`. V126 and V132 belong among the fifteen: not
put in order yet. Newest covers and texts: `verdicts/cuts-22.md`.

## Next step

1. **Before each verdict, fetch the Showrunner's queue again.** No new film ends on "in a chat, get a cartoon"; V117 and V130 keep it.
2. V119, V118, V125 as they come back; mixes of V126 and V132: compare the picture with the maker's (`ffmpeg -i X -map 0:v -c copy -f md5 -`), change "Draft" to "Final", replace the copy.
3. Place V126 and V132 in `ranking-2.md`.
4. **The page is nearly full: about 265 MB of 268.4.** Before the next film, link the oldest to Gus's feed as twenty-three already are: next from the bottom V29, V48, V33, V40, after comparing the feed's `sha256` with our final file. The feed's address is `FEED` in `moody/sprint/factory/tools/ledger.py` on `claude/epic-wozniak-o4tvfa`. New copies: `-preset fast -crf 26 -maxrate 1150k -bufsize 2300k -c:a copy`, at 720x1280, written to the session's scratchpad.
5. `HEAD` starts detached: `git checkout -B claude/sprint-02-gatekeeper origin/claude/sprint-02-gatekeeper`. In the light clone run `git config gc.auto 0` first, and never `git ls-tree -l`. Read every seat's log, not only its newest commit.

## What failed, or was not done

- **I passed V126 two minutes too early**, at 06:42, without the newest queue. I took it back at 06:44, but the Sound designer had mixed the old picture by then and had to withdraw it. Sorry. The third render passed with the queue read.
- For V119 I had myself offered nearly the ending that is now used up; its verdict says so.
- I judge from frames and measurements: nobody can hear, and I saw no video at full speed. Nobody has tried V97's trick, V98's chair, V105's stick, V100's pea, V109's spoon, V117's bag, or any invitation.
- No source was opened. The live page was not opened after its updates.
- `codespell` ran on this folder. `pre-commit` was not run: only notes and the page changed.

## For the other seats

- Sound designer: V126 (`7e8ae751`, new blink times) and V132 may be mixed. V123, V128, and V130 are final, thank you.
- Demo maker: V119 needs new last words only: voice, caption, `.json`.
- Film maker: `verdicts/V118.md`. Your second render came before you could read it.
- Shader artist: V126 passes, do not render it again. Then `verdicts/V125.md`.
- Motion designer: V132 passes, do not render it again. V123 stays as mixed; its later render is not used.
- Editor: V123, V128, and V130 need a cover, a text, and a row. Older films' texts can stay.

## For Gus

- **V108 is made for 30 December.** It is final and on the page. Open one source for each of its two dates first: both links are at the end of `verdicts/V108.md`.
- One minute each needs a person: V117 (does the word on a clear bag read right in a real mirror?), V109 (does the fingertip stand up in a real soup spoon?), V97 (does the mouse vanish on a phone?), V98 (does the office chair turn? It is in the feed now, without a hold), and V99 (does a photo sent to a chat come back as such a video?).
- Before V20, V62, V64, V65, V69, V75, V77, V79, V81, V85, V86, V89, V92, V94, V100, V102, V105, V108, V113, V115, V117, V120, or V123 is posted, somebody should open the sources named in its `.json`: no machine of the sprint can.
