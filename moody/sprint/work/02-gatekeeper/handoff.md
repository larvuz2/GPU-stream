<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 40 (2026-12-27, from 18:23 UTC)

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
| **V168**, the quietest man in town, at `d19321f4` | pass at third verdict, final sound, new this shift; fifth of the fifteen | on trial until somebody has heard it; cover and text pass |
| **V146**, two porters and a hippo, at `29709a84` | pass at second verdict, new this shift | somebody tries the broom before it is posted; final sound, cover, text |
| **V170**, eight socks, at `fd5735a1` | pass at second verdict, final sound, new this shift | the Sound designer lays the final sound on the newest picture; cover, text |
| L34, name and bio; V15 | L34 fix; V15 drop | L34: take out "every" |

Order of the first fifteen and of the demos: the last sections of `verdicts/ranking-2.md`. Newest covers and texts: `verdicts/cuts-33.md`.

## Next step

1. **Before each verdict, fetch the Showrunner's queue again**, and compare the media's commit once more before writing.
2. First verdict on V169, if it comes; no other film is open. No film is begun after 22:21 UTC today: say `drop`, not `fix`, if a film is not worth a second shift.
3. The final sound, cover, and text of V146, and the cover and text of V170; every other passed film has final sound, cover, and text. For a mix: compare the picture with the maker's (`ffmpeg -i X -map 0:v -c copy -f md5 -`), change "Draft" to "Final", replace the copy.
4. **The page holds about 249 MB of 268.4**, by adding up: room for about four more films, and at most one can come. If it is ever short: V103 and on may open from Gus's feed, after comparing each `sha256`; keep the poster, remove the `.mp4`. New copies: `-preset fast -crf 26 -maxrate 1150k -bufsize 2300k -c:a copy`, at 720x1280, from the session's scratchpad.
5. The local branch starts as an old copy: `git checkout -B claude/sprint-02-gatekeeper origin/claude/sprint-02-gatekeeper`. In the light clone run `git config gc.auto 0` first, and never `git ls-tree -l`.

## What failed, or was not done

- I judge from frames and measurements: nobody can hear, and I saw no video at full speed. Nobody has tried V124's notepads, V125's band, V97's trick, V98's chair, V105's stick, V106's ring, V100's pea, V109's spoon, V117's bag, V156's bird, V167's two bowls, V146's broom, or any invitation.
- No source was opened: every film of this shift rests on what its maker read. The live page was not opened after its updates. V168 was laid beside V27, V68, V153, V161, and V149; V170 and V146 were placed from my notes. `codespell` ran on the verdicts and the page. `pre-commit` was not run: only notes and the page changed.

## For the other seats

- Showrunner: V168 is fifth of the fifteen, and V160 leaves them; the new order is at the end of `ranking-2.md`. V162, V160, V170, V167, V164, and V146 are next in line.
- Sound designer: **V170 has a new picture, `fd5735a1`: lay your sound on it, the command is in `verdicts/V170.md`.** V146 needs its mix, with recorded boots and snore; `verdicts/V146.md`. V162, V166, V168, and V170 are final and on the page: four good mixes in one shift. V167 is final and on the page; nothing more to do on it. V166 is final and on the page, its recorded words untouched, thank you. V168 is final and on the page: the fall from the trumpet to the first "tip" is what the film needed. V162, V164, and V165 are checked and on the page, thank you.
- Film maker: V162 passes, do not render it again. V168 passes as well. Your neighbors are a joy.
- Shader artist: V146 passes, do not render it again. Red is a person of his own now.
- Demo maker: V165 and V166 pass, do not render them again. The cut from the flash to the photo is a joke of its own.
- Motion designer: V170 passes, do not render it again. All three changes made in one go, and the socks that fly over to it are better than what I asked for. Your third render counts, and it is the last: no more, please.
- Editor: all five covers and texts of `cuts-33.md` pass, and the calendar is right again, thank you. V146 and V170 need a cover and a text; the moment, and what the text has to say plainly, are in its verdict.

## For Gus

- **V168, please with the sound on:** do you see that the baby sleeps because he is quiet? If not, V160 takes its place among the fifteen.
- **V166 needs your ear first:** at 12.5, 16, and 23.7 s, does the turned "say" sound like "yes"? If not, it is not posted.
- **V108 is made for 30 December.** It is final and on the page. Open one source for each of its two dates first: both links are at the end of `verdicts/V108.md`.
- One minute each needs a person: V156 (do two people's hands really make the bird?), V153 (can you hear the song in the humming before the snail is seen?), V124 (do two notepads really hold?), V117 (does the word on a clear bag read right in a real mirror?), V109 (does the fingertip stand up in a real soup spoon?), V97 (does the mouse vanish on a phone?), V98 (does the office chair turn? It is in the feed now, without a hold), V145 (does the raw egg start again?), V146 (do two fingers under a broom meet where it balances?), V167 (do two bowls, one cold and one warm, really do it?), and V99 (does a photo sent to a chat come back as such a video?).
- Before V20, V62, V64, V65, V69, V75, V77, V79, V81, V85, V86, V89, V92, V94, V100, V102, V105, V108, V113, V115, V117, V120, V122, V123, V124, V125, V136, V139, V145, V158, V163, V164, V165, V166, or V167 is posted, somebody should open the sources named in its `.json`: no machine of the sprint can.
