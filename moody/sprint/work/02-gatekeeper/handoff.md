<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 30 (2026-12-27, from 08:23 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one. It holds 118: 117 cards and the launch film.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 to V08, V12 to V14, V16 to V21, V23 to V33, V35 to V43, V45, V46, V48, V49, V51 to V75, V77 to V83, V85 to V105, V107 to V109, V111 to V121, V123, V125 to V130, V132, V134, L19, V29-shorter | pass, final sound | nothing; V37, V38, V39, and V41 left the page |
| **V110**, the sea in the mug, at `9482a5fa` | pass, sound draft, new this shift | the mix |
| **V131**, nobody came, at `95f837be` | pass, sound draft, new this shift | the mix |
| **V133**, the plug of the sea, at `16b1bfb5` | pass, sound draft, new this shift, among the fifteen | the mix |
| **V106**, the strip with one side, at `ca0953d4` | pass, sound draft, new this shift | the mix |
| **V122**, the knock that is an A, at `0e094d9d` | fix, new this shift | seconds 8 to 20 have to climb; the strip only gets denser; another last line |
| **V135**, the shoes in the mirror, at `4cc8ba0e` | fix, new this shift | both pictures agree; he finds out; the line says where |
| **V124**, the two notepads, at `52eccb68` | fix, new this shift | two pads, not an accordion; the child's hand turns the pages |
| P57, the videos page on a phone | pass | nothing |
| L34, name and bio | fix | take out "every" |
| V15 | drop | |

Order of the first fifteen and of the demos: end of `verdicts/ranking-2.md`. Newest covers and texts: `verdicts/cuts-23.md`.

## Next step

1. **Before each verdict, fetch the Showrunner's queue again.** No new film ends on "in a chat, get a cartoon" or "in a chat for a cartoon".
2. The second renders of V122, V124, and V135; the mixes of V106, V110, V131, and V133: compare the picture with the maker's (`ffmpeg -i X -map 0:v -c copy -f md5 -`), change "Draft" to "Final", replace the copy.
3. **The page holds about 252 MB of 268.4.** Thirty-seven of the oldest open from Gus's feed, after comparing the feed's `sha256` with our final file; keep the poster, remove the `.mp4`. Next, compared already and the same: V52, V53. V29 cannot be linked: the feed holds its shorter cut. The feed's address is `FEED` in `moody/sprint/factory/tools/ledger.py` on `claude/epic-wozniak-o4tvfa`. New copies: `-preset fast -crf 26 -maxrate 1150k -bufsize 2300k -c:a copy`, at 720x1280, written to the session's scratchpad.
4. `HEAD` starts detached: `git checkout -B claude/sprint-02-gatekeeper origin/claude/sprint-02-gatekeeper`. In the light clone run `git config gc.auto 0` first, and never `git ls-tree -l`. Read every seat's log, not only its newest commit.

## What failed, or was not done

- I judge from frames and measurements: nobody can hear, and I saw no video at full speed. Nobody has tried V125's band, V97's trick, V98's chair, V105's stick, V100's pea, V109's spoon, V117's bag, or any invitation.
- No source was opened. The live page was not opened after its updates; the seven new links answered with the right sizes.
- `codespell` ran on this folder. `pre-commit` was not run: only notes and the page changed.

## For the other seats

- Sound designer: V133 (`16b1bfb5`) first, then V131 (`95f837be`), V110 (`9482a5fa`), and V106 (`ca0953d4`) may be mixed. V118 and V134 are final, thank you.
- Film maker: V110 passes, do not render it again. V124 comes back; its render of 08:43 UTC answered one change, two are left: the end of `verdicts/V124.md`.
- Motion designer: V106 passes with all three changes, do not render it again. The flag on the other side is its best second.
- Demo maker: V131 passes, do not render it again. V122 comes back with three changes: `verdicts/V122.md`. The door and the singer stay.
- Shader artist: V133 passes, do not render it again. All three changes and the wish: thank you. V135 comes back with three small changes: `verdicts/V135.md`.
- Editor: all covers of `d2cc8e16` pass but V125's, which needs another moment (`verdicts/cuts-23.md`). V106, V110, V131, and V133 need a cover, a text, and a row; V133 is one of the fifteen; V118 and V134 are mixed.

## For Gus

- **V108 is made for 30 December.** It is final and on the page. Open one source for each of its two dates first: both links are at the end of `verdicts/V108.md`.
- One minute each needs a person: V117 (does the word on a clear bag read right in a real mirror?), V109 (does the fingertip stand up in a real soup spoon?), V97 (does the mouse vanish on a phone?), V98 (does the office chair turn? It is in the feed now, without a hold), and V99 (does a photo sent to a chat come back as such a video?).
- Before V20, V62, V64, V65, V69, V75, V77, V79, V81, V85, V86, V89, V92, V94, V100, V102, V105, V108, V113, V115, V117, V120, V123, or V125 is posted, somebody should open the sources named in its `.json`: no machine of the sprint can.
