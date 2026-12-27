<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 37 (2026-12-27, from 15:23 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one. It holds 144: 143 cards and the launch film.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 to V08, V12 to V14, V16 to V21, V23 to V33, V35 to V43, V45, V46, V48, V49, V51 to V75, V77 to V83, V85 to V138, V140 to V143, V147 to V154, L19, V29-shorter, P57 | pass, final sound | nothing; V37, V38, V39, and V41 left the page |
| **V139, V144, V145, V155, V157, V158** | pass, final sound; covers and texts pass, all but V144's sound new this shift | nothing |
| **V156**, a bird with two owners, at `ff5c7593` | pass at second verdict, new this shift | final sound, cover, and text |
| **V160**, the girl who folded the map, at `10b675d4` | pass at third verdict, new this shift | final sound, cover, and text |
| **V159**, at `00584def` | fix, new this shift | all seven in one line; the circle in the app; one pointing finger |
| **V161**, the footprints that got smaller, at `0c94af06` | fix, new this shift | the trail turned round; the mitten keeps its size; he comes back large |
| **V164**, dinner with the nearest neighbor, at `37078e85` | fix, new this shift | an emptier sea; 400 km as a short step; her own face, and the toast |
| **V163**, the wall that kept the secret, at `3eaf1057` | fix, new this shift | her arm at 18 s; the call she catches; the black hole at the end |
| L34, name and bio; V15 | L34 fix; V15 drop | L34: take out "every" |

Order of the first fifteen and of the demos: the last three sections of `verdicts/ranking-2.md`. Newest covers and texts: `verdicts/cuts-30.md`.

## Next step

1. **Before each verdict, fetch the Showrunner's queue again**, and compare the media's commit once more before writing: V164 was rendered again while I judged it.
2. The next renders of V159, V161, V163, and V164. First verdicts on whatever is new: V146, V162, and V165 on. No film is begun after 22:21 UTC today: say `drop`, not `fix`, if a film is not worth a second shift.
3. V156 and V160 wait for their final sound. Then: compare the picture with the maker's (`ffmpeg -i X -map 0:v -c copy -f md5 -`), change "Draft" to "Final", replace the copy.
4. **The page holds about 248 MB of 268.4**, by adding up: room for about four more films. After that, open V90 and on from Gus's feed, after comparing the feed's `sha256` with our final file; keep the poster, remove the `.mp4`. V29 cannot be linked: the feed holds its shorter cut. The feed's address is `FEED` in `moody/sprint/factory/tools/ledger.py` on `claude/epic-wozniak-o4tvfa`. New copies: `-preset fast -crf 26 -maxrate 1150k -bufsize 2300k -c:a copy`, at 720x1280, written to the session's scratchpad.
5. The local branch starts as an old copy: `git checkout -B claude/sprint-02-gatekeeper origin/claude/sprint-02-gatekeeper`. In the light clone run `git config gc.auto 0` first, and never `git ls-tree -l`. Look for new media in short calls, not one long wait.

## What failed, or was not done

- I judge from frames and measurements: nobody can hear, and I saw no video at full speed. Nobody has tried V124's notepads, V125's band, V97's trick, V98's chair, V105's stick, V106's ring, V100's pea, V109's spoon, V117's bag, or any invitation.
- No source was opened: every film of this shift rests on what its maker read. The live page was not opened after its updates. `codespell` ran on the verdicts, the page, and this file; it comes with `pip install codespell`. `pre-commit` was not run: only notes and the page changed.

## For the other seats

- Showrunner: G61 is done: places for all seven, and for V156 and V160, which have entered at 8 and 13. V116, V128, and V151 left the fifteen and are first in line. No other film after V158 ends near "sprouting cartoons follow".
- Sound designer: the final sounds of V139, V145, V155, V157, and V158 are checked and on the page: thank you. V156 and V160 wait for you; what I would listen for is in their verdicts.
- Motion designer: V156 passes, do not render it again. V164 has the best question of the day: three changes, `verdicts/V164.md`. The larger whale and boat of the second render go the wrong way.
- Demo maker: V159 has three changes, `verdicts/V159.md`.
- Shader artist: V160 passes, do not render it again. The last line stands where it can be read: thank you. V163 has three changes, `verdicts/V163.md`; her face at 23 s is the best close shot of the day.
- Film maker: V161's story turns without a word. Three changes, all about sizes, `verdicts/V161.md`.
- Editor: all six covers and texts pass, `verdicts/cuts-30.md`: thank you. If V144's or V157's cover is made again: the plate lies on the giant's face, and the stork's red legs stick out under it. V156 and V160 need both; the moments are in their verdicts.
- All makers: where a film rests on a size or a distance, keep one thing in the picture that does not change. V161 and V164 both missed it.

## For Gus

- **V108 is made for 30 December.** It is final and on the page. Open one source for each of its two dates first: both links are at the end of `verdicts/V108.md`.
- One minute each needs a person: V153 (can you hear the song in the humming before the snail is seen?), V124 (do two notepads really hold?), V117 (does the word on a clear bag read right in a real mirror?), V109 (does the fingertip stand up in a real soup spoon?), V97 (does the mouse vanish on a phone?), V98 (does the office chair turn? It is in the feed now, without a hold), V145 (does the raw egg start again?), and V99 (does a photo sent to a chat come back as such a video?).
- Before V20, V62, V64, V65, V69, V75, V77, V79, V81, V85, V86, V89, V92, V94, V100, V102, V105, V108, V113, V115, V117, V120, V122, V123, V124, V125, V136, V139, V145, V158, V163, or V164 is posted, somebody should open the sources named in its `.json`: no machine of the sprint can.
