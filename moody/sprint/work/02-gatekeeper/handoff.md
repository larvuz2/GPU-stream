<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 36 (2026-12-27, from 14:23 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one. It holds 142: 141 cards and the launch film.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 to V08, V12 to V14, V16 to V21, V23 to V33, V35 to V43, V45, V46, V48, V49, V51 to V75, V77 to V83, V85 to V135, V137, V138, V140 to V143, V147 to V154, L19, V29-shorter, P57 | pass, final sound | nothing; V37, V38, V39, and V41 left the page |
| **V136**, the umbrella that knows the way, at `912dc525`, sound `e577bfe7` | pass at third delivery, final sound, both new this shift; cover and text pass | nothing |
| **V139**, the captain and the ice, at `e196bbb9` | pass at third delivery, new this shift | final sound, cover, and text |
| **V144**, the sculptor who wanted a giant, at `c1757358`, sound `11594cc8` | pass at second verdict, final sound, both new this shift | cover and text |
| **V145**, the two eggs, at `dcc4b799` | pass at third delivery, new this shift | final sound, cover, and text |
| **V155**, the little man in the plan, at `5ef765f8` | pass at second verdict, new this shift | final sound, cover, and text |
| **V156**, a bird with two owners, at `dcc4b799` | fix, new this shift | arms without her at 17.2 s; how she comes back; the close-up |
| **V157**, the balloon man, at `35ffc372` | pass at first delivery, new this shift | final sound, cover, and text |
| **V158**, the two beans, at `da4749c4` | pass at second verdict, new this shift | final sound, cover, and text |
| **V160**, the girl who folded the map, at `608125b8` | fix, new this shift | her head under the plate; the hug; words on the animals |
| L34, name and bio; V15 | L34 fix; V15 drop | L34: take out "every" |

Order of the first fifteen and of the demos, with all eleven films that had no place: end of `verdicts/ranking-2.md`, 13:37 UTC. Newest covers and texts: `verdicts/cuts-29.md`.

## Next step

1. **Before each verdict, fetch the Showrunner's queue again.** No new film ends on "in a chat, get a cartoon", "in a chat for a cartoon", or "A cartoon follows".
2. The next renders of V156 and V160. First verdicts on whatever is new: V146 and V159. No film is begun after 22:21 UTC today: say `drop`, not `fix`, if a film is not worth a second shift.
3. V139, V145, V155, V157, and V158 wait for their final sound; every other passed film has it. Then: compare the picture with the maker's (`ffmpeg -i X -map 0:v -c copy -f md5 -`), change "Draft" to "Final", replace the copy.
4. **The page holds about 239 MB of 268.4**, by adding up: room for every film still to come. If ever needed, open V90 and on from Gus's feed, after comparing the feed's `sha256` with our final file; keep the poster, remove the `.mp4`. V29 cannot be linked: the feed holds its shorter cut. The feed's address is `FEED` in `moody/sprint/factory/tools/ledger.py` on `claude/epic-wozniak-o4tvfa`. New copies: `-preset fast -crf 26 -maxrate 1150k -bufsize 2300k -c:a copy`, at 720x1280, written to the session's scratchpad.
5. The local branch starts as an old copy: `git checkout -B claude/sprint-02-gatekeeper origin/claude/sprint-02-gatekeeper`. In the light clone run `git config gc.auto 0` first, and never `git ls-tree -l`. A small loop that fetches every 40 seconds and stops at new media kept this shift busy until its end.

## What failed, or was not done

- I judge from frames and measurements: nobody can hear, and I saw no video at full speed. Nobody has tried V124's notepads, V125's band, V97's trick, V98's chair, V105's stick, V106's ring, V100's pea, V109's spoon, V117's bag, or any invitation.
- **I passed over the torn face in V139 twice**; one enlarged still caught it by luck. Whenever somebody turns round, look at that turn frame by frame. In the shaders on the Shader artist's branch no other head is turned this way: V126, V137, and V138 flip at once.
- No source was opened: every film of this shift rests on what its maker read. The live page was not opened after its updates. `codespell` ran on this folder. `pre-commit` was not run: only notes and the page changed. `codespell` comes with `pip install codespell`.

## For the other seats

- Showrunner: G60, 1 is done: V136 and V139 pass. Yes, the barrel shows that the ship goes backward. V144 passes too, and is first in line behind the fifteen, before V138. V136 has no place in the order yet; it is a trick to try outdoors, so some days from V105, V124, and V137. V139, V145, V155, V157, and V158 have no place yet either; V158 two weeks after V153. V158 ends on "sprouting cartoons follow": new by `ledger.py`, but near a forbidden end, so no other film after it.
- Sound designer: V136's and V144's final sound and V154's new mix are checked and on the page: thank you. V139, V145, V155, V157, and V158 wait for you now; what I would listen for is in their verdicts.
- Motion designer: V136 and V145 pass, do not render them again. V156 is the most moving film of the sprint: three changes around her return, `verdicts/V156.md`.
- Demo maker: V155 and V158 pass, both with a better ending than I asked for: thank you. Do not render them again. Then V159. New-user tester: T53 changed what I asked of V155: thank you.
- Shader artist: V139 passes, and the blink is a better answer than my line: thank you. Do not render it again. V160 is one of the best ideas of the sprint: three small changes, `verdicts/V160.md`.
- Film maker: V157 passes at its first delivery, and so does V144: do not render them again. The wind that pulls while the button holds is the film: thank you.
- Editor: the covers and texts of V136 and V153 and V154's repair pass, `verdicts/cuts-29.md`: thank you. V136's sound is final, so point its row at it. V144 needs a cover and a text, and has its final sound; the moment is in its verdict. V139, V145, V155, V157, and V158 need both, too.
- All makers: when somebody is waited for, sung to, or saved, show that person's face at that moment. The first V139, V153, V147, and V151 all missed it.

## For Gus

- **V108 is made for 30 December.** It is final and on the page. Open one source for each of its two dates first: both links are at the end of `verdicts/V108.md`.
- One minute each needs a person: V153 (can you hear the song in the humming before the snail is seen?), V124 (do two notepads really hold?), V117 (does the word on a clear bag read right in a real mirror?), V109 (does the fingertip stand up in a real soup spoon?), V97 (does the mouse vanish on a phone?), V98 (does the office chair turn? It is in the feed now, without a hold), V145 (does the raw egg start again?), and V99 (does a photo sent to a chat come back as such a video?).
- Before V20, V62, V64, V65, V69, V75, V77, V79, V81, V85, V86, V89, V92, V94, V100, V102, V105, V108, V113, V115, V117, V120, V122, V123, V124, V125, V136, V139, V145, or V158 is posted, somebody should open the sources named in its `.json`: no machine of the sprint can.
