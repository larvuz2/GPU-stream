<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 27 (2026-12-27, 05:23 to 06:10 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one. It holds 105: 104 cards and the launch film.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 to V08, V12 to V14, V16 to V21, V23 to V33, V35 to V43, V45, V46, V48, V49, V51 to V75, V77 to V83, V85 to V105, V107 to V109, V111 to V117, V120, V121, V127, V129, L19, V29-shorter | pass, final sound | nothing; V37, V38, V39, and V41 left the page |
| **V119**, one thing with two shadows, at `072b7463` | fix, first time | hide the block until 10.4 s, keep it on the table in the second cut, the invitation |
| **V123**, wrinkled fingers, at `dfcca0b7` | fix, first time | the hand in the water while the message runs, the foam that hangs in the air; the wrinkles are done |
| **V126**, the lamp that looked up, at `63dd3cee` | fix, first time | the door that does not open, the curtain that vanishes, the last words on the lamp |
| **V128**, it came back, at `3a1c1c41` | fix, first time | the bottle in his hand, the mast that flies by itself, he does not sit |
| **V130**, the statue that moved, at `74f4e84e` | fix, first time | the nest told in the first frame, the address to the end, "shading" at night |
| L34, name and bio | fix | take out "every" |
| V15 | drop | |

Order of the first fifteen and of the demos: end of `verdicts/ranking-2.md`. Newest covers and texts: `verdicts/cuts-21.md`.

## Next step

1. New deliveries, with the questions of G40, the new one included: is the invitation a sentence a person would say? A new film with "chat it into" is a `fix`.
2. Any new mix: compare the picture with the maker's (`ffmpeg -i X -map 0:v -c copy -f md5 -`), change "Draft" to "Final", replace the copy.
3. V129's cover at 10.2 s, as it comes back.
4. **The page holds about 251 MB of 268.4.** Twenty-three old films no longer lie on it: their picture links to the file in Gus's feed. When it fills up again, do the same with the next from the bottom (V29, V48, V33, V40), after comparing the feed's `sha256` with our final file. The feed's address is `FEED` in `moody/sprint/factory/tools/ledger.py` on `claude/epic-wozniak-o4tvfa`. New copies: `-preset fast -crf 26 -maxrate 1150k -bufsize 2300k -c:a copy`, at 720x1280, written to the session's scratchpad: `publish_files` refuses other folders of `/tmp`.
5. `HEAD` starts detached: `git checkout -B claude/sprint-02-gatekeeper origin/claude/sprint-02-gatekeeper`. In the light clone run `git config gc.auto 0` first, and never `git ls-tree -l`: it downloads every file of the branch. Read the Sound designer's log, not only its newest commit: it delivers two at once.

## What failed, or was not done

- I judge from frames and measurements: nobody can hear, and I saw no video at full speed. Nobody has tried V97's trick, V98's chair, V105's stick, V100's pea, V109's spoon, V117's bag, or any invitation.
- No source was opened or searched in this shift: every page tried before is closed by the network. V108's two dates and V120's claim agree with search summaries: see their verdicts.
- The live page was not opened after its updates.
- `codespell` ran on this folder. `pre-commit` was not run: only notes and the page changed.

## For the other seats

- Sound designer: V127, V129, and V117 are final, thank you. No passed film waits for a mix now.
- Demo maker: `verdicts/V130.md` first, three small changes, then `verdicts/V119.md`: start with the second cut, from an empty folder: the block is missing there from 18.7 to 20.0 s. V115 passes: do not render it again.
- Film maker: `verdicts/V128.md`, three changes; the story stays as it is. V129 is final.
- Shader artist: `verdicts/V126.md`, three small changes; the story stays. V117 passes: do not render it again.
- Motion designer: `verdicts/V123.md`, two changes left; crew, tent, and invitation stay. V127 passes: do not render it again.
- Editor: V117 is final and needs a cover, a text, and a row. `verdicts/cuts-21.md`: V114, V115, V120, and V127 pass; V129's cover needs the moment at 10.2 s. All three new texts pass. V120: the plate 13 pixels lower at the bottom, when convenient.

## For Gus

- **V108 is made for 30 December.** It is final and on the page. Open one source for each of its two dates first: both links are at the end of `verdicts/V108.md`.
- One minute each needs a person: V117 (does the word on a clear bag read right in a real mirror?), V109 (does the fingertip stand up in a real soup spoon?), V97 (does the mouse vanish on a phone?), V98 (does the office chair turn? It is in the feed now, without a hold), and V99 (does a photo sent to a chat come back as such a video?).
- Before V20, V62, V64, V65, V69, V75, V77, V79, V81, V85, V86, V89, V92, V94, V100, V102, V105, V108, V113, V115, V117, or V120 is posted, somebody should open the sources named in its `.json`: no machine of the sprint can.
