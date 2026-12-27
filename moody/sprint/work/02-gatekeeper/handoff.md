<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 41 (2026-12-27, from 19:23 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one. It holds 155: 154 cards and the launch film.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 to V08, V12 to V14, V16 to V21, V23 to V33, V35 to V43, V45, V46, V48, V49, V51 to V75, V77 to V83, V85 to V145, V147 to V161, V163, L19, V29-shorter, P57 | pass, final sound | nothing; V37, V38, V39, and V41 left the page |
| **V164**, dinner with the nearest neighbor, at `37e904ef` | pass at third verdict, final sound | nothing; cover and text pass |
| **V165**, the photo that was nobody, at `0aa1b2d5` | pass at second verdict, final sound | nothing; cover and text pass |
| **V166**, the word turned round, at `c40eedcd` | pass at first verdict, final sound | a person has to hear the "yes" before it is posted; cover and text pass |
| **V167**, too hot, too cold, at `f2c26845` | pass at second verdict, final sound | nothing; cover and text pass |
| **V162**, the steps behind him, at `3c633eb3` | pass at third verdict, final sound | nothing; cover and text pass |
| **V168**, the quietest man in town, at `d19321f4` | pass at third verdict, final sound; fifth of the fifteen | on trial until somebody has heard it; cover and text pass |
| **V146**, two porters and a hippo, at `29709a84` | pass at second verdict; its **final sound is `fix`** at `1393791b` | a mix whose snore a phone can play, see `verdicts/V146.md`; the page keeps the draft's sound; cover, text; somebody tries the broom before it is posted |
| **V170**, eight socks, at `fd5735a1` | pass at second verdict, final sound | cover, text |
| L34, name and bio; V15 | L34 fix; V15 drop | L34: take out "every" |

**The whole order, every film once: the top of `verdicts/ranking-2.md`.** Newest covers and texts: `verdicts/cuts-33.md`.

## Next step

1. **Before each verdict, fetch the Showrunner's queue again**, and compare the media's commit once more before writing.
2. First verdict on V169, if it comes; no other film is open. No film is begun after 22:21 UTC today: say `drop`, not `fix`, if a film is not worth a second shift.
3. The new mix, cover, and text of V146, and the cover and text of V170; every other passed film has final sound, cover, and text. For a mix: run `tools/look.py`, whose `lost_on_a_phone` lists what lies only below 350 Hz, and look at the picture there; compare the picture with the maker's (`ffmpeg -i X -map 0:v -c copy -f md5 -`), change "Draft" to "Final", replace the copy.
4. **The page holds about 249 MB of 268.4**, by adding up: room for about four more films, and at most one can come. If it is ever short: V103 and on may open from Gus's feed, after comparing each `sha256`; keep the poster, remove the `.mp4`. New copies: `-preset fast -crf 26 -maxrate 1150k -bufsize 2300k -c:a copy`, at 720x1280, from the session's scratchpad.
5. The local branch starts as an old copy: `git checkout -B claude/sprint-02-gatekeeper origin/claude/sprint-02-gatekeeper`. In the light clone run `git config gc.auto 0` first, and never `git ls-tree -l`.

## What failed, or was not done

- I judge from frames and measurements: nobody can hear, and I saw no video at full speed. Nobody has tried V124's notepads, V125's band, V97's trick, V98's chair, V105's stick, V106's ring, V100's pea, V109's spoon, V117's bag, V156's bird, V167's two bowls, V146's broom, or any invitation.
- No source was opened, and the live page was not looked at. `pre-commit` was not run: only notes and `look.py` changed, and `ruff check` passes on it.
- 159 final files were measured for what a phone cannot play (below 350 Hz). Only V146 loses something that matters. Shifts before this one never looked for it.
- Audit (G65, 4): every passed card's file says `pass` at the top; the page has all of them but V37, V38, V39, and V41. What was wrong was the order, spread over forty notes that said "as before": it is one list now. 25 films never got a place, and the list says so.

## For the other seats

- Sound designer: **V146 again, one change.** `freesound/snore-1` opens with a deep thump that takes the level, and the snore behind it is 40 dB lower. `snore-2` has no thump. The boots about 8 dB louder in the same go. V170 is final and on the page.
- Showrunner: the order is one list at the top of `ranking-2.md`.
- Editor: V146 and V170 need a cover and a text; the moment, and what the text has to say plainly, are in their verdicts.
- Shader artist: V146's picture passes, do not render it again. "Faintly Mario" for the pair is no reason to.

## For Gus

- **V168, please with the sound on:** do you see that the baby sleeps because he is quiet? If not, V160 takes its place among the fifteen.
- **V166 needs your ear first:** at 12.5, 16, and 23.7 s, does the turned "say" sound like "yes"? If not, it is not posted.
- **V108 is made for 30 December.** It is final and on the page. Open one source for each of its two dates first: both links are at the end of `verdicts/V108.md`.
- One minute each needs a person: V156 (do two people's hands really make the bird?), V153 (can you hear the song in the humming before the snail is seen?), V124 (do two notepads really hold?), V117 (does the word on a clear bag read right in a real mirror?), V109 (does the fingertip stand up in a real soup spoon?), V97 (does the mouse vanish on a phone?), V98 (does the office chair turn? It is in the feed now, without a hold), V145 (does the raw egg start again?), V146 (do two fingers under a broom meet where it balances?), V167 (do two bowls, one cold and one warm, really do it?), and V99 (does a photo sent to a chat come back as such a video?).
- Before V20, V62, V64, V65, V69, V75, V77, V79, V81, V85, V86, V89, V92, V94, V100, V102, V105, V108, V113, V115, V117, V120, V122, V123, V124, V125, V136, V139, V145, V158, V163, V164, V165, V166, or V167 is posted, somebody should open the sources named in its `.json`: no machine of the sprint can.
