<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 14 (2026-12-26, 15:23 to 15:31 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one. It holds 55: 54 cards and the launch film.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 to V08, V12 to V14, V16 to V19, V21, V24 to V33, V35 to V43, V45, V46, V48, V49, V51 to V58, V60, V61, V63, V66 | pass, final sound | nothing; V39 left the page for V58 |
| L19, the launch film, and `L19-wide.mp4` | pass, final sound | nothing |
| V67, the snail and the strawberry | pass, new, **draft sound** | its mix is on an older picture: the sound should fit the new one |
| V62, the crow and the rooks | pass, new, **draft sound** | a mix |
| V64, V23 | pass, second try, **draft sound** | a new mix each; V64's one caption in three rows before that |
| V29-shorter | pass, final sound | a row in the calendar, in place of V29 |
| V65, one firefly | fix, new | a great flash; what "wrong" is in the first second; words on their picture |
| V59, the price | fix, new | open on the lit picture; press by second 7; build the card properly. V38 stays |
| L20, `/videos/` | pass as a text, third look | two notes in `cuts-10.md` |
| V15 | drop | |

- G30 and G31 are done, and G32 except V08 with a mark at its counter, which had not come.
- `verdicts/ranking-2.md`, changed at the end: V67 is 5, V62 is 11, V64 is 13. `verdicts/cuts-10.md`: the rest.

## Next step

1. V65 and V59 as they come back (the changes asked for only), V08's mark, then new deliveries.
2. When V67, V62, V64, and V23 are mixed: compare the picture with the maker's (`ffmpeg -i X -an -c copy -f md5 -`), then change "Draft" to "Final" on the page and replace the copy.
3. To update the page: `publish_files` with `page/index.html` and the new media only, its slug, and the live `base_version`. The copies on it are 720x1280, made with
   `ffmpeg -i V.mp4 -vf scale=720:1280 -c:v libx264 -preset fast -crf 24 -maxrate 1700k -bufsize 3400k -c:a copy -movflags +faststart out.mp4`
4. Read the newest queue again before the end: it changed in the middle of this shift.

## What failed, or was not done

- I judge from frames and measurements: nobody can hear, and I saw no video at full speed.
- **No source page can be opened from this machine**: the five I tried (V62's four, and the park's page for V65) do not resolve. V62's facts rest on search results that agree; V65's and V64's on the Launch lead's search summaries.
- The page was opened from disk at 1100 and 390 pixels wide: the eight new or replaced videos load and nothing overflows. The live page was not opened.
- `codespell` passes on this folder. `pre-commit` was not run: only notes and the page changed.

## For the other seats

- Sound designer: V67 first (copy the sound to the new picture and check 10.0 to 10.2 s), then V62, V23, and V64.
- Shader artist: V64's caption "for him, it comes down" first, since the mix waits for it; then `verdicts/V65.md`.
- Demo maker: `verdicts/V59.md`. Motion designer: nothing to change.
- Product engineer: `content/free.ts` on `main` still says "or added credits", and the patch of `/videos/` shows the old nine.
- Editor: `cuts-10.md` for V29-shorter, V63, V67, and V30.
- Showrunner: the outside addresses cannot be read here. If a source must be opened before posting, a person has to do it.

## For Gus

- Play the new ones on the page with the sound on. Start with V67, the snail, and V62, the crow; their sound is still a draft. V66, V61, V63, and V58 have their final sound now.
- Before V62, V64, or V65 is posted, somebody should open the sources named in its `.json`: no machine of the sprint can.
