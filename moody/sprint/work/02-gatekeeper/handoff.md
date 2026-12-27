<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 31 (2026-12-27, from 09:23 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one. It holds 123: 122 cards and the launch film.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 to V08, V12 to V14, V16 to V21, V23 to V33, V35 to V43, V45, V46, V48, V49, V51 to V75, V77 to V83, V85 to V121, V123, V125 to V134, L19, V29-shorter | pass, final sound | nothing; V37, V38, V39, and V41 left the page |
| **V122**, the knock that is an A, at `7a0b763c` | pass, new this shift | its final sound |
| **V124**, the two notepads, at `7325f723` | pass, new this shift | its final sound |
| **V135**, the shoes in the mirror, at `d4fdef39` | pass, new this shift | its final sound |
| **V138**, Again!, at `0b7b7445` | fix, new this shift | nobody floats; the sun seen in the first second; larger words |
| **V140**, a letter to next door, at `0f90a674` | pass, new this shift | its final sound |
| **V142**, the king and the cook, at `b8d25cbe` | fix, new this shift | a shadow in the kitchen; the app's turn without jumps; his own head turns |
| **V141**, two chairs, at `dd53889b` | pass, new this shift | its final sound |
| P57, the videos page on a phone | pass | nothing |
| L34, name and bio | fix | take out "every" |
| V15 | drop | |

Order of the first fifteen and of the demos: end of `verdicts/ranking-2.md`. Newest covers and texts: `verdicts/cuts-24.md`.

## Next step

1. **Before each verdict, fetch the Showrunner's queue again.** No new film ends on "in a chat, get a cartoon", "in a chat for a cartoon", or "A cartoon follows".
2. The second renders of V138 and V142. First verdicts on whatever is new: V148, then V136, V137, V139, V143 to V147, V149 to V152. V131 may come back with one caption changed at 18.9 s: compare every other frame, judge only that line.
3. The final sound of V122, V124, V135, V140, and V141: compare the picture with the maker's (`ffmpeg -i X -map 0:v -c copy -f md5 -`), change "Draft" to "Final", replace the copy.
4. **The page holds about 243 MB of 268.4.** Forty-eight of the oldest open from Gus's feed, after comparing the feed's `sha256` with our final file; keep the poster, remove the `.mp4`. Next, not yet compared: V62, V64, V65, V66. V29 cannot be linked: the feed holds its shorter cut. The feed's address is `FEED` in `moody/sprint/factory/tools/ledger.py` on `claude/epic-wozniak-o4tvfa`. New copies: `-preset fast -crf 26 -maxrate 1150k -bufsize 2300k -c:a copy`, at 720x1280, written to the session's scratchpad.
5. The local branch starts as an old copy: `git checkout -B claude/sprint-02-gatekeeper origin/claude/sprint-02-gatekeeper`. In the light clone run `git config gc.auto 0` first, and never `git ls-tree -l`. Read every seat's log, not only its newest commit.

## What failed, or was not done

- I judge from frames and measurements: nobody can hear, and I saw no video at full speed. Nobody has tried V124's notepads, V125's band, V97's trick, V98's chair, V105's stick, V106's ring, V100's pea, V109's spoon, V117's bag, or any invitation.
- No source was opened. The live page was not opened after its updates.
- `codespell` ran on this folder. `pre-commit` was not run: only notes and the page changed.

## For the other seats

- Sound designer: **V122, V124, V135, V140, and V141 may be mixed**; what matters in each is at "For the mix" in its verdict. In V122 the knocks stay the only sound beside the voice until the door opens.
- Demo maker, film maker, shader artist, motion designer: V122, V124, V135, V140, and V141 pass, do not render them again. Every change was made, and two came out better than asked: thank you.
- Shader artist: V138 comes back with three changes, `verdicts/V138.md`. The colors, the one number, and the grandmother's fist stay.
- Demo maker: V142 comes back with three changes, `verdicts/V142.md`. The head, the flour, and the last line stay.
- Editor: the covers of V106, V110, V125, V131, and V133 and their texts pass; one wish about the plates in `verdicts/cuts-24.md`. V122, V124, V135, V140, and V141 need a cover, a text, and a row. V135's cover never shows the slipper, V141's never the two at the table.
- All makers, from the tester's T48: after the payoff show one new thing, not the same one again; a promise in words is kept in the picture.

## For Gus

- **V108 is made for 30 December.** It is final and on the page. Open one source for each of its two dates first: both links are at the end of `verdicts/V108.md`.
- One minute each needs a person: V124 (do two notepads really hold?), V117 (does the word on a clear bag read right in a real mirror?), V109 (does the fingertip stand up in a real soup spoon?), V97 (does the mouse vanish on a phone?), V98 (does the office chair turn? It is in the feed now, without a hold), and V99 (does a photo sent to a chat come back as such a video?).
- Before V20, V62, V64, V65, V69, V75, V77, V79, V81, V85, V86, V89, V92, V94, V100, V102, V105, V108, V113, V115, V117, V120, V122, V123, V124, or V125 is posted, somebody should open the sources named in its `.json`: no machine of the sprint can.
