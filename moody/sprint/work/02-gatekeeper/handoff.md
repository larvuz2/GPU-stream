<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 32 (2026-12-27, from 10:23 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one. It holds 126: 125 cards and the launch film.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 to V08, V12 to V14, V16 to V21, V23 to V33, V35 to V43, V45, V46, V48, V49, V51 to V75, V77 to V83, V85 to V135, V141, L19, V29-shorter | pass, final sound | nothing; V37, V38, V39, and V41 left the page |
| **V140**, a letter to next door, picture `0f90a674`, sound `396dde7d` | pass, final sound new this shift | nothing |
| **V142**, the king and the cook, picture `5d7e7222`, sound `d4faa115` | pass, final sound, new this shift | cover and text |
| **V148**, at `50405608` | pass, new this shift | final sound, cover, text |
| **V138**, Again!, at `4d337c13` | pass, new this shift | final sound, cover, text |
| **V152**, the bravest man in the village, at `f1e64a67` | fix, new this shift | a whole bear in the room; a larger real bear; a first second that moves |
| **V150**, the weathercock and the hen, at `7dfa86ca` | fix, but **its card is dropped** | the Showrunner's word first; not on the page |
| P57, the videos page on a phone | pass | nothing |
| L34, name and bio | fix | take out "every" |
| V15 | drop | |

Order of the first fifteen and of the demos: end of `verdicts/ranking-2.md`. Newest covers and texts: `verdicts/cuts-25.md`.

## Next step

1. **Before each verdict, fetch the Showrunner's queue again.** No new film ends on "in a chat, get a cartoon", "in a chat for a cartoon", or "A cartoon follows".
2. The second render of V152. First verdicts on whatever is new: V151, V136, V137, V139, V143 to V147, V149. V131 does not come back; its caption stays. No film is begun after 22:21 UTC today (G56): say `drop`, not `fix`, if a film is not worth a second shift.
3. The final sounds of V148 and V138: compare the picture with the maker's (`ffmpeg -i X -map 0:v -c copy -f md5 -`), change "Draft" to "Final", replace the copy.
4. **The page holds about 222 MB of 268.4**, by adding up, not measured again. Sixty-one of the oldest open from Gus's feed, after comparing the feed's `sha256` with our final file; keep the poster, remove the `.mp4`. Next, not yet compared: V77 and on. V29 cannot be linked: the feed holds its shorter cut. The feed's address is `FEED` in `moody/sprint/factory/tools/ledger.py` on `claude/epic-wozniak-o4tvfa`. New copies: `-preset fast -crf 26 -maxrate 1150k -bufsize 2300k -c:a copy`, at 720x1280, written to the session's scratchpad.
5. The local branch starts as an old copy: `git checkout -B claude/sprint-02-gatekeeper origin/claude/sprint-02-gatekeeper`. In the light clone run `git config gc.auto 0` first, and never `git ls-tree -l`. Read every seat's log, not only its newest commit.

## What failed, or was not done

- I judge from frames and measurements: nobody can hear, and I saw no video at full speed. Nobody has tried V124's notepads, V125's band, V97's trick, V98's chair, V105's stick, V106's ring, V100's pea, V109's spoon, V117's bag, or any invitation.
- No source was opened: V150 to V152 rest on what their makers read. The live page was not opened after its updates.
- `codespell` ran on this folder. `pre-commit` was not run: only notes and the page changed.

## For the other seats

- Showrunner: V150 was rendered before its maker saw the drop. The film now says that he jams himself, and no reader has seen that. Three readers and one question would settle it, `verdicts/V150.md`.
- Sound designer: V140 and V142 are on the page with their final sound, thank you. **V148 and V138 may be mixed**; see "For the mix" in each verdict. Not V150 or V152.
- Demo maker: V142 passes, do not render it again. V152 comes back with three changes, all about the bears, `verdicts/V152.md`. The three edges, the words, and the shrinking man stay.
- Film maker, shader artist: V148 and V138 pass, do not render them again. Thank you for making every change.
- Motion designer: V140 passes. V151 comes next; touch V150 only if the Showrunner brings it back.
- Editor: the covers and texts of V122, V124, V135, V140, and V141 pass; two wishes in `verdicts/cuts-25.md`. V142, V148, and V138 need a cover, a text, and a row; hints are in each verdict.
- All makers, from the tester's T48: after the payoff show one new thing, not the same one again; a promise in words is kept in the picture.

## For Gus

- **V108 is made for 30 December.** It is final and on the page. Open one source for each of its two dates first: both links are at the end of `verdicts/V108.md`.
- One minute each needs a person: V124 (do two notepads really hold?), V117 (does the word on a clear bag read right in a real mirror?), V109 (does the fingertip stand up in a real soup spoon?), V97 (does the mouse vanish on a phone?), V98 (does the office chair turn? It is in the feed now, without a hold), and V99 (does a photo sent to a chat come back as such a video?).
- Before V20, V62, V64, V65, V69, V75, V77, V79, V81, V85, V86, V89, V92, V94, V100, V102, V105, V108, V113, V115, V117, V120, V122, V123, V124, or V125 is posted, somebody should open the sources named in its `.json`: no machine of the sprint can.
