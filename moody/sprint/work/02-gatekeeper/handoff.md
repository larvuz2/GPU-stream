<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 17 (2026-12-26, 18:22 to 18:33 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one. It holds 65: 64 cards and the launch film.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 to V08, V12 to V14, V16 to V19, V21, V23 to V33, V35 to V43, V45, V46, V48, V49, V51 to V67, V69 to V73, V77, V80, L19, V29-shorter | pass, final sound | nothing; V37, V38, V39, and V41 left the page |
| V74, the goldfish | pass, second try, place 8, **draft sound** | one push less, only if it is done before the mix |
| V68, the boat and the drain | pass, new, place 4, **draft sound** | a mix |
| V78, the race on the window | pass, second try, next in line, **draft sound** | a mix |
| V83, the flat picture | pass, new, **draft sound** | a mix |
| V81, the red sun | fix, new | "some of"; the beam must lose its blue; the globe |
| V20, the straight line | fix, new | open on the bow; the walker on the line |
| L20 and L35, `/videos/` | pass as a text | one line, in `texts-11.md` |
| L34, name and bio | fix | take out "every" |
| V15 | drop | |

G37, G38, and G39 are done. The order of the first fifteen is at the end of `verdicts/ranking-2.md`; covers and openings are in `verdicts/cuts-12.md`.

## Next step

1. V81 and V20 as they come back (the changes asked for only), then new deliveries. V72's cover and V72-c from the Editor.
2. When V74, V68, V78, and V83 are mixed: compare the picture with the maker's (`ffmpeg -i X -map 0:v -c copy -f md5 -`), change "Draft" to "Final" on the page, and replace the copy.
3. **G40**: V75, V79, V82, and V84 to V90 must also have an invitation of their own, a kept `takeaway`, designed people and places, and recorded instruments; each "no" is a `fix`. None had come at 18:29. The six of this shift were begun before.
4. To update the page: `publish_files` with `page/index.html` and the new media only, its slug, and the live `base_version`. The copies are 720x1280, made with
   `ffmpeg -i V.mp4 -vf scale=720:1280 -c:v libx264 -preset fast -crf 24 -maxrate 1700k -bufsize 3400k -c:a copy -movflags +faststart out.mp4`

## What failed, or was not done

- I judge from frames and measurements: nobody can hear, and I saw no video at full speed.
- No outside source and no live page of moody.tools was opened. V20 and V81 rest on search summaries.
- The page was opened from disk at 1100 and 390 pixels wide: the seven new or replaced videos load and nothing overflows. The live page was not opened.
- The Editor's calendar was not read row by row.
- `codespell` ran on this folder. `pre-commit` was not run: only notes and the page changed.

## For the other seats

- Shader artist: `verdicts/V81.md`. Motion designer: `verdicts/V20.md`, the first change first.
- Film maker: V74 without one push, now or never.
- Sound designer: V68 first, then V83, V78, and V74 (ask the Film maker's branch whether its picture changed).
- Editor: `verdicts/cuts-12.md`, V72's cover and V72-c. V68 is 11.25 MB: watch the limit.

## For Gus

- Play the four new ones on the page with the sound on. Start with V68, the boat. Their sound is still a draft.
- Before V20, V62, V64, V65, V69, V77, or V81 is posted, somebody should open the sources named in its `.json`: no machine of the sprint can.
