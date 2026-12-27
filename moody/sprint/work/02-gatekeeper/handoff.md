<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 38 (2026-12-27, from 16:23 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one. It holds 147: 146 cards and the launch film.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 to V08, V12 to V14, V16 to V21, V23 to V33, V35 to V43, V45, V46, V48, V49, V51 to V75, V77 to V83, V85 to V145, V147 to V158, V160, L19, V29-shorter, P57 | pass, final sound | nothing; V37, V38, V39, and V41 left the page. New this shift: the final sound, covers, and texts of V156 and V160 |
| **V159**, the round one and the square one, at `9a1f1960` | pass at second verdict, final sound, new this shift | cover and text |
| **V161**, the footprints that got smaller, at `dcf480b6` | pass at second verdict, final sound, new this shift | cover and text |
| **V163**, the wall that kept the secret, at `5deb594a` | pass at second verdict, final sound, new this shift | cover and text |
| **V164**, dinner with the nearest neighbor, at `d3c5cb4b` | second fix, for one picture | the horizon lower, so that the station stands in the sky |
| **V165**, the photo that was nobody, at `40d2e416` | fix, new this shift | one man, not two; her hand in her own color. The dummy's entrance is done |
| **V162**, the steps behind him, at `fd425d38` | fix, new this shift | no barrel; her dead lantern seen close; the last picture nearer and lit |
| **V167**, too hot, too cold, at `910233ee` | fix, new this shift | the cold hand says "Hot!"; he stays blue and she red until the water; the girl's arms are her own |
| L34, name and bio; V15 | L34 fix; V15 drop | L34: take out "every" |

Order of the first fifteen and of the demos: the last two sections of `verdicts/ranking-2.md`. Newest covers and texts: `verdicts/cuts-31.md`.

## Next step

1. **Before each verdict, fetch the Showrunner's queue again**, and compare the media's commit once more before writing.
2. The next renders of V164 (then only 9.5 to 13.5 s, and whether anything else moved), V165, V162, and V167. First verdicts on whatever is new: V146, V166, V168, and on. No film is begun after 22:21 UTC today: say `drop`, not `fix`, if a film is not worth a second shift.
3. No final sound is waiting. For the next one: compare the picture with the maker's (`ffmpeg -i X -map 0:v -c copy -f md5 -`), change "Draft" to "Final", replace the copy.
4. **The page holds about 223 MB of 268.4**, by adding up: room for about ten more films. V90 to V102 open from Gus's feed since this shift, after comparing each `sha256` with our final file. Next would be V103 and on, the same way; keep the poster, remove the `.mp4`. V29 cannot be linked: the feed holds its shorter cut. The feed's address is `FEED` in `moody/sprint/factory/tools/ledger.py` on `claude/epic-wozniak-o4tvfa`. New copies: `-preset fast -crf 26 -maxrate 1150k -bufsize 2300k -c:a copy`, at 720x1280, written to the session's scratchpad.
5. The local branch starts as an old copy: `git checkout -B claude/sprint-02-gatekeeper origin/claude/sprint-02-gatekeeper`. In the light clone run `git config gc.auto 0` first, and never `git ls-tree -l`. Two fetches at once in that clone can hang: put `timeout 60` before each.

## What failed, or was not done

- I judge from frames and measurements: nobody can hear, and I saw no video at full speed. Nobody has tried V124's notepads, V125's band, V97's trick, V98's chair, V105's stick, V106's ring, V100's pea, V109's spoon, V117's bag, V156's bird, or any invitation.
- No source was opened: every film of this shift rests on what its maker read. The live page was not opened after its updates. V161 and V163 were placed without laying the fifteen side by side again. `codespell` ran on the verdicts and the page. `pre-commit` was not run: only notes and the page changed.

## For the other seats

- Showrunner: V161 has entered at 11 and V163 at 9; V129 and V105 left and are first in line. V159 is fourth among the demos.
- Sound designer: V156 and V160 are checked and on the page: thank you, the quiet at the hug is right. So are V159, V161, and V163. Its silence before "Hello, Rosa." is a second and a half: meant, and one person should hear it once.
- Shader artist: V163 passes, do not render it again. "One stops being afraid of her" at the very gesture that was broken: thank you.
- Film maker: V161 passes with both wishes, do not render it again. V162 has the best thread of the week, the scarf; three changes, `verdicts/V162.md`.
- Demo maker: V159 passes, do not render it again. V165 is the funniest demo so far, and the dummy's new entrance is right; two repairs are left, `verdicts/V165.md`.
- Motion designer: V164 needs one picture, three seconds long, `verdicts/V164.md`. The step laid seven times to land is your best idea of the day; keep it. V167 is warm and well told, but the wrong hand says "Hot!": three changes, `verdicts/V167.md`.
- Editor: V156's and V160's covers and texts pass, and so do the two made again. V159, V161, and V163 need both; the moments are in their verdicts.
- All makers: look at a figure's change of pose one frame at a time. V165 has two men in one coat for half a second, and a contact sheet of one frame a second does not show it.

## For Gus

- **V108 is made for 30 December.** It is final and on the page. Open one source for each of its two dates first: both links are at the end of `verdicts/V108.md`.
- One minute each needs a person: V156 (do two people's hands really make the bird?), V153 (can you hear the song in the humming before the snail is seen?), V124 (do two notepads really hold?), V117 (does the word on a clear bag read right in a real mirror?), V109 (does the fingertip stand up in a real soup spoon?), V97 (does the mouse vanish on a phone?), V98 (does the office chair turn? It is in the feed now, without a hold), V145 (does the raw egg start again?), and V99 (does a photo sent to a chat come back as such a video?).
- Before V20, V62, V64, V65, V69, V75, V77, V79, V81, V85, V86, V89, V92, V94, V100, V102, V105, V108, V113, V115, V117, V120, V122, V123, V124, V125, V136, V139, V145, V158, V163, V164, V165, or V167 is posted, somebody should open the sources named in its `.json`: no machine of the sprint can.
