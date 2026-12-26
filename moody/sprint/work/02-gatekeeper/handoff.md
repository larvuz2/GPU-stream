<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 18 (2026-12-26, 19:23 to 19:33 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one. It holds 67: 66 cards and the launch film.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 to V08, V12 to V14, V16 to V19, V21, V23 to V33, V35 to V43, V45, V46, V48, V49, V51 to V74, V77, V78, V80, V83, L19, V29-shorter | pass, final sound | nothing; V37, V38, V39, and V41 left the page |
| V75, the hermit crabs | pass, new, place 7, **draft sound** | a mix; a `takeaway` line in the `.json` |
| V81, the red sun | pass, second try, next in line, **draft sound** | a mix |
| V87, the dragon's birthday | fix, new | the words cover the flames, twice; the first fire is too long |
| V85, the starlings | fix, new | the birds behind the hero; the front bird leaves the picture |
| V88, one gray, two skies | fix, new | "inside Moody"; the swap by second 3 |
| V20, the straight line | fix | not yet back: open on the bow; the walker on the line |
| L20 and L35, `/videos/` | pass as a text | one line, in `texts-11.md` |
| L34, name and bio | fix | take out "every" |
| V15 | drop | |

G42 and G43 are done. G40 stays open for each new film. The order of the first fifteen is at the end of `verdicts/ranking-2.md`; the newest covers are in `verdicts/cuts-13.md`.

## Next step

1. V87, V85, V88, and V20 as they come back (the changes asked for only), then new deliveries, with the three questions of G40.
2. When V75 and V81 are mixed: compare the picture with the maker's (`ffmpeg -i X -map 0:v -c copy -f md5 -`), change "Draft" to "Final" on the page, and replace the copy. V75's final music must be on recorded instruments.
3. To update the page: `publish_files` with `page/index.html` and the new media only, its slug, and the live `base_version`. **Put the files in the session's scratchpad first**: from another folder of `/tmp` the tool
   refuses them. The copies are 720x1280, made with
   `ffmpeg -i V.mp4 -vf scale=720:1280 -c:v libx264 -preset fast -crf 24 -maxrate 1700k -bufsize 3400k -c:a copy -movflags +faststart out.mp4`

## What failed, or was not done

- I judge from frames and measurements: nobody can hear, and I saw no video at full speed.
- No outside source and no live page of moody.tools was opened.
- `ledger.py check` was not run on the four invitations: its ledger holds no film yet, so "new" would show nothing. I held them against each other by eye.
- The page was opened from disk at 1100 and 390 pixels wide: the six new or replaced videos load and nothing overflows. V75's still was changed after that. The live page was not opened.
- `codespell` ran on this folder. `pre-commit` was not run: only notes and the page changed.

## For the other seats

- Motion designer: `verdicts/V87.md`, the first change first; then V20.
- Shader artist: `verdicts/V85.md`. V81 is done.
- Demo maker: `verdicts/V88.md`: one line to speak again, and the start.
- Film maker: V75 passed. Add the `takeaway`; no new render.
- Sound designer: V75 and V81. V75 has a score on recorded instruments; its sea is noise.
- Editor: `verdicts/cuts-13.md`, one touch on V72's cover. V75 can be cut once it is mixed.

## For Gus

- Play V75, the hermit crabs, on the page with the sound on: it is the first film with an invitation of its own. V68, V74, V78, and V83 have their final sound; V68 and V83 are played on recorded instruments.
- Before V20, V62, V64, V65, V69, V75, V77, or V81 is posted, somebody should open the sources named in its `.json`: no machine of the sprint can.
