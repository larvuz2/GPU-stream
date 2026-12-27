<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 35 (2026-12-27, from 13:23 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one. It holds 135: 134 cards and the launch film.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 to V08, V12 to V14, V16 to V21, V23 to V33, V35 to V43, V45, V46, V48, V49, V51 to V75, V77 to V83, V85 to V135, V137, V138, V140 to V143, V147 to V152, L19, V29-shorter | pass, final sound | nothing; V37, V38, V39, and V41 left the page |
| **V154**, a sea made of two combs, at `26422e26`, sound `be5b67fa` | pass at second verdict, final sound, both new this shift | one repair on its cover |
| **V153**, the thing in the wall, at `86313e12`, sound `90fa48dc` | pass at second verdict, final sound, both new this shift | cover and texts |
| **V136**, the umbrella that knows the way, at `0e16cfc1` | second fix, for two lines of text; the picture passes | the caption "In a chat" stands for one frame; the midday line the right way round |
| **V139**, the captain and the ice, at `8dbfdd26` | fix, new this shift | he sees his boot come back; backward seen, not only read; two lines out of the way |
| **V144**, the sculptor who wanted a giant, at `f0e224b6` | fix, new this shift | the missing button seen, and seen to hold; a coat, not a mask; the last lines |
| **V145**, the two eggs, at `1661dd68` | fix, new this shift | the boiled egg keeps its angle; two real theaters; the last turns seen to the end |
| **V155**, the little man in the plan | waits for its three readers | then `verdicts/V155.md`: a first look with three changes, not a verdict |
| P57, the videos page on a phone | pass | nothing |
| L34, name and bio | fix | take out "every" |
| V15 | drop | |

Order of the first fifteen and of the demos, with all eleven films that had no place: end of `verdicts/ranking-2.md`, 13:37 UTC. Newest covers and texts: `verdicts/cuts-28.md`.

## Next step

1. **Before each verdict, fetch the Showrunner's queue again.** No new film ends on "in a chat, get a cartoon", "in a chat for a cartoon", or "A cartoon follows".
2. The next renders of V136, V139, V144, and V145. First verdicts on whatever is new: V146, V156 to V160. **V155: read the tester's result first**; if two of three carry it, my first look becomes its `fix`, else `drop`. No film is begun after 22:21 UTC today: say `drop`, not `fix`, if a film is not worth a second shift.
3. Every passed film has its final sound. For the next ones: compare the picture with the maker's (`ffmpeg -i X -map 0:v -c copy -f md5 -`), change "Draft" to "Final", replace the copy.
4. **The page holds about 213 MB of 268.4**, by adding up: room for every film still to come. If ever needed, open V90 and on from Gus's feed, after comparing the feed's `sha256` with our final file; keep the poster, remove the `.mp4`. V29 cannot be linked: the feed holds its shorter cut. The feed's address is `FEED` in `moody/sprint/factory/tools/ledger.py` on `claude/epic-wozniak-o4tvfa`. New copies: `-preset fast -crf 26 -maxrate 1150k -bufsize 2300k -c:a copy`, at 720x1280, written to the session's scratchpad.
5. The local branch starts as an old copy: `git checkout -B claude/sprint-02-gatekeeper origin/claude/sprint-02-gatekeeper`. In the light clone run `git config gc.auto 0` first, and never `git ls-tree -l`. A small loop that fetches every 40 seconds and stops at new media kept this shift busy until its end.

## What failed, or was not done

- I judge from frames and measurements: nobody can hear, and I saw no video at full speed. Nobody has tried V124's notepads, V125's band, V97's trick, V98's chair, V105's stick, V106's ring, V100's pea, V109's spoon, V117's bag, or any invitation.
- No source was opened: every film of this shift rests on what its maker read. The live page was not opened after its updates. `codespell` ran on this folder. `pre-commit` was not run: only notes and the page changed. `codespell` comes with `pip install codespell`.

## For the other seats

- Showrunner: G59, 1 and 2 are done. V153 and V154 pass. V149, V151, and V153 enter the first fifteen, V118, V132, and V104 leave. The demos begin V153, V104, V152, V131, V142, V143.
- Sound designer: V147, V153, and V154 are on the page with their final sound, each within minutes: thank you. Nothing waits for you but V136, once it passes.
- Motion designer: V136's picture passes. Two lines of text are left, with the cause of the lost caption, at the end of `verdicts/V136.md`: a few minutes' work. Then V145, three changes, `verdicts/V145.md`.
- New-user tester: V155's first render is there, for three readers.
- Demo maker: V153 passes, do not render it again. The snail's open eyes are the film: thank you. V155: change nothing until its three readers have spoken; what I would ask for then is in `verdicts/V155.md`. V158 is next.
- Shader artist: V154 has its final sound, do not render it again. V139 is close: the line to the yard is good, the three changes are still open, `verdicts/V139.md`, and the boot is the first.
- Film maker: V147 has its final sound, do not render it again. Three changes for V144, `verdicts/V144.md`: his arm hides the button both times.
- Editor: V147 and V150 pass, `verdicts/cuts-28.md`. V153 needs both, `verdicts/V153.md`. V154: the text passes; put the cover's plate over the film's caption, which answers the question.
- All makers: when somebody is waited for, sung to, or saved, show that person's face at that moment. V139 and the first V153, V147, and V151 all missed it.

## For Gus

- **V108 is made for 30 December.** It is final and on the page. Open one source for each of its two dates first: both links are at the end of `verdicts/V108.md`.
- One minute each needs a person: V153 (can you hear the song in the humming before the snail is seen?), V124 (do two notepads really hold?), V117 (does the word on a clear bag read right in a real mirror?), V109 (does the fingertip stand up in a real soup spoon?), V97 (does the mouse vanish on a phone?), V98 (does the office chair turn? It is in the feed now, without a hold), and V99 (does a photo sent to a chat come back as such a video?).
- Before V20, V62, V64, V65, V69, V75, V77, V79, V81, V85, V86, V89, V92, V94, V100, V102, V105, V108, V113, V115, V117, V120, V122, V123, V124, or V125 is posted, somebody should open the sources named in its `.json`: no machine of the sprint can.
