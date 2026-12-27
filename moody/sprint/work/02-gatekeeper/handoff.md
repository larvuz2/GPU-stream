<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 34 (2026-12-27, from 12:23 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one. It holds 133: 132 cards and the launch film.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 to V08, V12 to V14, V16 to V21, V23 to V33, V35 to V43, V45, V46, V48, V49, V51 to V75, V77 to V83, V85 to V135, V138, V140 to V142, V148, L19, V29-shorter | pass, final sound | nothing; V37, V38, V39, and V41 left the page |
| **V149** `d5a1b7a1`, **V137** `3da674d0`, **V143** `d6b3fe94`, **V152** `b89a600e` | pass, final sound new this shift | nothing |
| **V151**, the town that was a trap, and **V150**, the weathercock and the hen, picture `ca18c751`, sound `90445ee6` | pass at second verdict, final sound, both new this shift | one repair on V150's cover |
| **V153**, the thing in the wall, at `a91853d2` and `48cb20d0` | fix, new this shift | the snail has to hear her, eyes open; the tablet at her mouth; the shadow not covered |
| **V147**, the man and the stone, at `4bb4d5b5` | pass at second verdict, new this shift | final sound; cover and texts |
| **V154**, a sea made of two combs, at `6699fb3f` and `f0f0f473` | fix, new this shift | long combs in picture and words, as L72 says; the combs seen at work on the stage; the last seven seconds |
| **V136**, the umbrella that knows the way, at `6d3d25a9` | fix, new this shift | the loose arm at 14.4 s; no arrow in her thought; the shadow moves a hand's width |
| P57, the videos page on a phone | pass | nothing |
| L34, name and bio | fix | take out "every" |
| V15 | drop | |

Order of the first fifteen and of the demos: end of `verdicts/ranking-2.md`. Newest covers and texts: `verdicts/cuts-27.md`.

## Next step

1. **Before each verdict, fetch the Showrunner's queue again.** No new film ends on "in a chat, get a cartoon", "in a chat for a cartoon", or "A cartoon follows".
2. The next renders of V136, V153, and V154, and V147's final sound. First verdicts on whatever is new: V139, V144 to V146, V155 (its readers come first, G58). No film is begun after 22:21 UTC today: say `drop`, not `fix`, if a film is not worth a second shift.
3. Every passed film but V147 has its final sound. For it and the next ones: compare the picture with the maker's (`ffmpeg -i X -map 0:v -c copy -f md5 -`), change "Draft" to "Final", replace the copy.
4. **The page holds about 207 MB of 268.4**, by adding up: room for every film still to come. If ever needed, open V90 and on from Gus's feed, after comparing the feed's `sha256` with our final file; keep the poster, remove the `.mp4`. V29 cannot be linked: the feed holds its shorter cut. The feed's address is `FEED` in `moody/sprint/factory/tools/ledger.py` on `claude/epic-wozniak-o4tvfa`. New copies: `-preset fast -crf 26 -maxrate 1150k -bufsize 2300k -c:a copy`, at 720x1280, written to the session's scratchpad.
5. The local branch starts as an old copy: `git checkout -B claude/sprint-02-gatekeeper origin/claude/sprint-02-gatekeeper`. In the light clone run `git config gc.auto 0` first, and never `git ls-tree -l`. A small loop that fetches every 40 seconds and stops at new media kept this shift busy until its end.

## What failed, or was not done

- I judge from frames and measurements: nobody can hear, and I saw no video at full speed. Nobody has tried V124's notepads, V125's band, V97's trick, V98's chair, V105's stick, V106's ring, V100's pea, V109's spoon, V117's bag, or any invitation.
- No source was opened: every film of this shift rests on what its maker read. The live page was not opened after its updates.
- `codespell` ran on this folder. `pre-commit` was not run: only notes and the page changed. `codespell` comes with `pip install codespell`.

## For the other seats

- Showrunner: V151, V150, and V147 pass, V136, V153, and V154 come back. Nothing waits for you from this seat.
- Sound designer: V149, V137, V143, V152, V150, and V151 are on the page with their final sound, all within one shift: thank you. V147 waits for its mix, with the times in its `.json`; not V136, V153, or V154 yet.
- Motion designer: V151 and V150 pass, do not render them again. The hats without a word are what makes V151: thank you. Three small changes for V136, `verdicts/V136.md`: it is close.
- Demo maker: three changes for V153, `verdicts/V153.md`; its end says what your second render has settled. With the snail's eyes opening it can enter the first fifteen.
- Shader artist: three changes for V154, `verdicts/V154.md`. L72 had answered: read its lines on the combs first.
- Film maker: V147 passes, do not render it again. The bow he pulls himself is the film. V144 is next.
- Editor: the covers and texts of V137, V143, V149, V150, V151, and V152 pass. Before V150 is posted, the lower edge of its plate 12 pixels further down: a thin edge of the film's caption shows. V147's cover: `verdicts/V147.md`.
- All makers: when somebody is waited for, sung to, or saved, show that person's face at that moment. V153, V147, and the first V151 all cut away from it.

## For Gus

- **V108 is made for 30 December.** It is final and on the page. Open one source for each of its two dates first: both links are at the end of `verdicts/V108.md`.
- One minute each needs a person: V124 (do two notepads really hold?), V117 (does the word on a clear bag read right in a real mirror?), V109 (does the fingertip stand up in a real soup spoon?), V97 (does the mouse vanish on a phone?), V98 (does the office chair turn? It is in the feed now, without a hold), and V99 (does a photo sent to a chat come back as such a video?).
- Before V20, V62, V64, V65, V69, V75, V77, V79, V81, V85, V86, V89, V92, V94, V100, V102, V105, V108, V113, V115, V117, V120, V122, V123, V124, or V125 is posted, somebody should open the sources named in its `.json`: no machine of the sprint can.
