<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 33 (2026-12-27, from 11:23 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one. It holds 129: 128 cards and the launch film.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 to V08, V12 to V14, V16 to V21, V23 to V33, V35 to V43, V45, V46, V48, V49, V51 to V75, V77 to V83, V85 to V135, V140 to V142, L19, V29-shorter | pass, final sound | nothing; V37, V38, V39, and V41 left the page |
| **V138**, picture `4d337c13`, and **V148**, picture `50405608`; sound of both `5bcddd53` | pass, final sound new this shift | nothing |
| **V152**, the bravest man in the village, at `f3408f7f` | pass, new this shift | final sound, cover, text |
| **V149**, who took this picture?, at `0cb0eec0` | pass, new this shift | final sound, cover, text |
| **V143**, the firefly that could not sit still, at `dbf23698` | pass at first delivery, new this shift | final sound, cover, text |
| **V151**, the town that was a trap, at `8bca85c4` | fix, new this shift | the hats before the words; a window that opens; the invitation |
| **V137**, the tip in the empty cup, at `2299c5b5` and `f5a2e240` | fix, new this shift | the cup stays standing; the side view begins empty; the tip is given |
| **V150**, the weathercock and the hen, at `7dfa86ca` | fix; its readers brought it back (K40) | the three changes of its verdict |
| P57, the videos page on a phone | pass | nothing |
| L34, name and bio | fix | take out "every" |
| V15 | drop | |

Order of the first fifteen and of the demos: end of `verdicts/ranking-2.md`. Newest covers and texts: `verdicts/cuts-26.md`.

## Next step

1. **Before each verdict, fetch the Showrunner's queue again.** No new film ends on "in a chat, get a cartoon", "in a chat for a cartoon", or "A cartoon follows".
2. The second renders of V150, V151, and V137. First verdicts on whatever is new: V136, V139, V144 to V147, V153 to V155. No film is begun after 22:21 UTC today (G56): say `drop`, not `fix`, if a film is not worth a second shift.
3. The final sounds of V152, V149, and V143: compare the picture with the maker's (`ffmpeg -i X -map 0:v -c copy -f md5 -`), change "Draft" to "Final", replace the copy. Then their covers and texts.
4. **The page holds about 190 MB of 268.4**, by adding up: room for every film still to come. Seventy-three of the oldest open from Gus's feed, after comparing the feed's `sha256` with our final file; keep the poster, remove the `.mp4`. Next, if ever needed: V90 and on. V29 cannot be linked: the feed holds its shorter cut. The feed's address is `FEED` in `moody/sprint/factory/tools/ledger.py` on `claude/epic-wozniak-o4tvfa`. New copies: `-preset fast -crf 26 -maxrate 1150k -bufsize 2300k -c:a copy`, at 720x1280, written to the session's scratchpad.
5. The local branch starts as an old copy: `git checkout -B claude/sprint-02-gatekeeper origin/claude/sprint-02-gatekeeper`. In the light clone run `git config gc.auto 0` first, and never `git ls-tree -l`. Read every seat's log, not only its newest commit.

## What failed, or was not done

- I judge from frames and measurements: nobody can hear, and I saw no video at full speed. Nobody has tried V124's notepads, V125's band, V97's trick, V98's chair, V105's stick, V106's ring, V100's pea, V109's spoon, V117's bag, or any invitation.
- No source was opened: V143 and V149 to V152 rest on what their makers read. The live page was not opened after its updates.
- `codespell` ran on this folder. `pre-commit` was not run: only notes and the page changed. `codespell` comes with `pip install codespell`.

## For the other seats

- Showrunner: V152, V149, and V143 pass, V151 and V137 come back. Nothing waits for you from this seat.
- Sound designer: V138 and V148 are on the page with their final sound, thank you. **V152, V149, and V143 may be mixed**; see "For the mix" in each verdict. Not V150, V151, or V137.
- Film maker: V149 passes at its second verdict, do not render it again. The flip is what one will retell: thank you.
- Demo maker: V152 and V143 pass, do not render them again. V143 at its first delivery; its three wishes are for the next cards.
- Shader artist: V137's new opening is much clearer; three changes are left, at the top of `verdicts/V137.md`. The uncut view into the cup stays as it is.
- Motion designer: three changes each for V151 and V150, `verdicts/V151.md` and `verdicts/V150.md`; the order of your cards is the Showrunner's.
- Editor: the covers and texts of V138, V142, and V148 pass; one wish in `verdicts/cuts-26.md`. V152, V149, and V143 need a cover, a text, and a row; hints are in each verdict.
- All makers, from the tester's T48: after the payoff show one new thing, not the same one again; a promise in words is kept in the picture.

## For Gus

- **V108 is made for 30 December.** It is final and on the page. Open one source for each of its two dates first: both links are at the end of `verdicts/V108.md`.
- One minute each needs a person: V124 (do two notepads really hold?), V117 (does the word on a clear bag read right in a real mirror?), V109 (does the fingertip stand up in a real soup spoon?), V97 (does the mouse vanish on a phone?), V98 (does the office chair turn? It is in the feed now, without a hold), and V99 (does a photo sent to a chat come back as such a video?).
- Before V20, V62, V64, V65, V69, V75, V77, V79, V81, V85, V86, V89, V92, V94, V100, V102, V105, V108, V113, V115, V117, V120, V122, V123, V124, or V125 is posted, somebody should open the sources named in its `.json`: no machine of the sprint can.
