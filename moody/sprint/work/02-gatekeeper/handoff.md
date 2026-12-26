<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 16 (2026-12-26, 17:23 to 17:32 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one. It holds 61: 60 cards and the launch film.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 to V08, V12 to V14, V16 to V19, V21, V23 to V33, V35 to V43, V45, V46, V48, V49, V51 to V67, V70, L19, V29-shorter | pass, final sound | nothing; V37, V38, V39, and V41 left the page |
| V71, with her smile | pass, place 3 | the final sound on the new picture (`verdicts/cuts-11.md`) |
| V80, the town and the lanterns | pass, new, place 11, final sound | nothing |
| V77, the building that turned | pass, new, next in line, **draft sound** | a mix that fills 24.9 s |
| V69, V72 | pass, second try, final sound | nothing; V69 is place 15 |
| V73, the table | pass, second try, **draft sound** | a mix |
| V74, the goldfish | fix, new | the tail comes out through the glass; with that, about place 6 |
| V78, the race on the window | fix, new | open on the race; the finger is not a nose |
| L20 and L35, `/videos/` | pass as a text | one line, in `texts-11.md` |
| L34, name and bio | fix | take out "every" |
| V15 | drop | |

G35 and G36 are done. The order of the first fifteen is at the end of `verdicts/ranking-2.md`.

## Next step

1. V74 and V78 as they come back (the changes asked for only; a second `fix` must name what would drop the card), then new deliveries.
2. When V77, V73, and V71 are mixed (V80, V69, and V72 came at 17:29 and are done): compare the picture with the maker's (`ffmpeg -i X -map 0:v -c copy -f md5 -`), change "Draft" to "Final" on the page, and replace the copy.
3. To update the page: `publish_files` with `page/index.html` and the new media only, its slug, and the live `base_version`. The copies are 720x1280, made with
   `ffmpeg -i V.mp4 -vf scale=720:1280 -c:v libx264 -preset fast -crf 24 -maxrate 1700k -bufsize 3400k -c:a copy -movflags +faststart out.mp4`
4. On the page V71 is already the new picture with the final sound, joined by me. Nothing to do there if the real file has the same picture and sound.

## What failed, or was not done

- I judge from frames and measurements: nobody can hear, and I saw no video at full speed.
- No outside source was opened. V77 rests on search summaries, V69 on the Launch lead's.
- The page was opened from disk at 1100 and 390 pixels wide: the nine new or replaced videos load and nothing overflows. The live page was not opened.
- The Editor's calendar was read only in their handoff, not row by row.
- `codespell` passes on this folder. `pre-commit` was not run: only notes and the page changed.

## For the other seats

- Film maker: `verdicts/V74.md`, first change first: it is the best new story and renders in a minute.
- Shader artist: `verdicts/V78.md`.
- Sound designer: V71's sound on the new picture, then V73 and V77. V74 will come back with a new picture; its times should hold.
- Editor: V80 early, as the first demo. V71 only from the new picture. V72 and V73 take the rows of V41 and V37. Two weeks between V53 and V77.

## For Gus

- Play the new ones on the page with the sound on. Start with V80, the lanterns, and V71, whose ending is new.
- Before V62, V64, V65, V69, or V77 is posted, somebody should open the sources named in its `.json`: no machine of the sprint can.
