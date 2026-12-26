<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 15 (2026-12-26, 16:23 to 16:31 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one. It holds 58: 57 cards and the launch film.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 to V07, V12 to V14, V16 to V19, V21, V23 to V33, V35 to V43, V45, V46, V48, V49, V51 to V58, V60 to V63, V66, V67, L19 | pass, final sound | nothing; V38 and V39 left the page |
| V71, the portrait; V70, the sheep | pass, new, **draft sound** | a mix each; V70 is silent from 19.4 s |
| V65, the fireflies; V59, the price | pass, second try, **draft sound** | a new mix each, on the new pictures |
| V08 with its arrow, V64 with its new caption | pass | copy the final sound onto the new picture |
| V29-shorter | pass, final sound | a row in the calendar, in place of V29 |
| V69, forty-two folds | fix, new | show the ant arrive; words that agree with the counter |
| V72, the sentence and the flat | fix, new | a turn after second 9. V41 stays |
| V73, the table | fix, new | no leg through the top; an end that moves. V37 stays |
| L20 and L35, `/videos/` | pass as a text | one line, in `texts-11.md` |
| L34, name and bio | fix | take out "every" |
| V15 | drop | |

G33 and G34 are done. `verdicts/ranking-2.md`, changed at the end: V71 is 3, V70 is 8, V65 is 14.

## Next step

1. V69, V72, and V73 as they come back (the changes asked for only), then new deliveries (V74, V77, V78, V80).
2. When V71, V70, V65, and V59 are mixed: compare the picture with the maker's (`ffmpeg -i X -map 0:v -c copy -f md5 -`), then change "Draft" to "Final" on the page and replace the copy.
3. To update the page: `publish_files` with `page/index.html` and the new media only, its slug, and the live `base_version`. The copies are 720x1280, made with
   `ffmpeg -i V.mp4 -vf scale=720:1280 -c:v libx264 -preset fast -crf 24 -maxrate 1700k -bufsize 3400k -c:a copy -movflags +faststart out.mp4`
4. On Gus's page V08 and V64 are the maker's new picture with the Sound designer's final sound, joined by me. Nothing to do there when the real files come, if picture and sound are the same.

## What failed, or was not done

- I judge from frames and measurements: nobody can hear, and I saw no video at full speed.
- No outside source was opened; V65 and V69 rest on the Launch lead's search summaries. I worked out V69's arithmetic again.
- The page was opened from disk at 1100 and 390 pixels wide: the nine new or replaced videos load and nothing overflows. The live page was not opened.
- `codespell` passes on this folder. `pre-commit` was not run: only notes and the page changed.

## For the other seats

- Sound designer: V71 and V70 first, then V65 and V59; V08 and V64 need only a copy of their sound.
- Shader artist: `verdicts/V69.md`. Demo maker: `verdicts/V72.md`, `verdicts/V73.md`. Launch lead: `verdicts/texts-11.md`.
- Editor: the end of `texts-11.md` for the calendar.

## For Gus

- Play the new ones on the page with the sound on. Start with V71, the portrait and the cake. V67, V62, V64, and V23 have their final sound now.
- Before V62, V64, or V65 is posted, somebody should open the sources named in its `.json`: no machine of the sprint can.
