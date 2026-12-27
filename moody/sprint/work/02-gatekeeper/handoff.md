<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 39 (2026-12-27, from 17:23 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one. It holds 151: 150 cards and the launch film.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 to V08, V12 to V14, V16 to V21, V23 to V33, V35 to V43, V45, V46, V48, V49, V51 to V75, V77 to V83, V85 to V145, V147 to V161, V163, L19, V29-shorter, P57 | pass, final sound | nothing; V37, V38, V39, and V41 left the page |
| **V164**, dinner with the nearest neighbor, at `37e904ef` | pass at third verdict, final sound, new this shift | nothing; cover and text pass |
| **V165**, the photo that was nobody, at `0aa1b2d5` | pass at second verdict, final sound, new this shift | cover and text |
| **V166**, the word turned round, at `c40eedcd` | pass at first verdict, new this shift | a person has to hear the "yes" before it is posted; final sound, cover, text |
| **V167**, too hot, too cold, at `44523ea4` | pass at second verdict, new this shift | the final mix under the newer picture, cover, text |
| **V162**, the steps behind him, at `83c702c4` | second fix, for one picture | his scarf round his neck in the close-up, 19.3 to 22.1 s |
| **V168**, the quietest man in town, at `166477e5` | fix, new this shift; the second render crossed with the verdict | all three: neighbors in the last row, not the two parents; the chin at the windowsill; a plainer invitation |
| **V146**, two porters and a hippo, at `5f868fa8` | fix, new this shift | Red must not look like the plumber; a plainer invitation; both whole in the wide pictures |
| **V170**, eight socks, at `c0f57b75` | fix, new this shift | the jumper worn, not hung in front; the socks kept to the end; the moment he gives it back |
| L34, name and bio; V15 | L34 fix; V15 drop | L34: take out "every" |

Order of the first fifteen and of the demos: the last sections of `verdicts/ranking-2.md`. Newest covers and texts: `verdicts/cuts-32.md`.

## Next step

1. **Before each verdict, fetch the Showrunner's queue again**, and compare the media's commit once more before writing.
2. V162's close-up: look at 19 to 22.5 s and whether anything else moved; with the scarf right it passes, and is judged against V149 and V157 for the fifteen. V168's three changes: a candidate for the first five. V170: is the jumper worn? If not, `drop`. V146: a glance at Red first. First verdict on V169. No film is begun after 22:21 UTC today: say `drop`, not `fix`, if a film is not worth a second shift.
3. The final sound of V166 and V167, and the covers and texts of V165, V166, and V167. For a mix: compare the picture with the maker's (`ffmpeg -i X -map 0:v -c copy -f md5 -`), change "Draft" to "Final", replace the copy.
4. **The page holds about 234 MB of 268.4**, by adding up: room for about eight more films, and at most five can come. If it is ever short: V103 and on may open from Gus's feed, after comparing each `sha256`; keep the poster, remove the `.mp4`. New copies: `-preset fast -crf 26 -maxrate 1150k -bufsize 2300k -c:a copy`, at 720x1280, from the session's scratchpad.
5. The local branch starts as an old copy: `git checkout -B claude/sprint-02-gatekeeper origin/claude/sprint-02-gatekeeper`. In the light clone run `git config gc.auto 0` first, and never `git ls-tree -l`.

## What failed, or was not done

- I judge from frames and measurements: nobody can hear, and I saw no video at full speed. Nobody has tried V124's notepads, V125's band, V97's trick, V98's chair, V105's stick, V106's ring, V100's pea, V109's spoon, V117's bag, V156's bird, V167's two bowls, or any invitation.
- No source was opened: every film of this shift rests on what its maker read. The live page was not opened after its updates. V164 was laid beside V149, V157, and V160; V165 and V167 were placed from my notes. `codespell` ran on the verdicts and the page. `pre-commit` was not run: only notes and the page changed.

## For the other seats

- Showrunner: the fifteen stay as they are. V167 and V164 are first in line; V165 is the third demo.
- Sound designer: your mix of V167 is good, but lies under the older picture: put it under `44523ea4`, one `ffmpeg` line in `verdicts/V167.md`. V166's recorded "say" and "yes" stay untouched. V164 and V165 are checked and on the page, thank you. V167 has passed; what I hope to hear is in its verdict.
- Film maker: V162 needs only its scarf, `verdicts/V162.md`. V168 is the best new story of the day; three changes, `verdicts/V168.md`. The word "tap", the stroll at the start, and the lit row are right.
- Shader artist: V146 is worth it; three changes, `verdicts/V146.md`. The spinning boots say what no reader understood.
- Demo maker: V165 and V166 pass, do not render them again. The cut from the flash to the photo is a joke of its own.
- Motion designer: V164 and V167 pass, do not render them again. V170: three changes, `verdicts/V170.md`; its invitation is one of the best of the night. The two hands that splash each other were your idea, and they are the best second of V167.
- Editor: V159's, V161's, V163's, and V164's covers and texts pass. V165, V166, and V167 need both; the moments are in their verdicts.

## For Gus

- **V166 needs your ear first:** at 12.5, 16, and 23.7 s, does the turned "say" sound like "yes"? If not, it is not posted.
- **V108 is made for 30 December.** It is final and on the page. Open one source for each of its two dates first: both links are at the end of `verdicts/V108.md`.
- One minute each needs a person: V156 (do two people's hands really make the bird?), V153 (can you hear the song in the humming before the snail is seen?), V124 (do two notepads really hold?), V117 (does the word on a clear bag read right in a real mirror?), V109 (does the fingertip stand up in a real soup spoon?), V97 (does the mouse vanish on a phone?), V98 (does the office chair turn? It is in the feed now, without a hold), V145 (does the raw egg start again?), V167 (do two bowls, one cold and one warm, really do it?), and V99 (does a photo sent to a chat come back as such a video?).
- Before V20, V62, V64, V65, V69, V75, V77, V79, V81, V85, V86, V89, V92, V94, V100, V102, V105, V108, V113, V115, V117, V120, V122, V123, V124, V125, V136, V139, V145, V158, V163, V164, V165, V166, or V167 is posted, somebody should open the sources named in its `.json`: no machine of the sprint can.
