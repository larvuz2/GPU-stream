<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 19 (2026-12-26, 20:23 to 20:32 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one. It holds 71: 70 cards and the launch film.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 to V08, V12 to V14, V16 to V19, V21, V23 to V33, V35 to V43, V45, V46, V48, V49, V51 to V75, V77, V78, V80, V81, V83, L19, V29-shorter | pass, final sound | nothing; V37, V38, V39, and V41 left the page |
| V82, the cloud | pass, new, place 4, **draft sound** | a mix |
| V87, the dragon's birthday | pass, second try, place 11, **draft sound** | a mix |
| V85, the starlings | pass, second try, place 12, **draft sound** | a mix |
| V88, one gray, two skies | pass, second try, third demo, **draft sound** | a mix |
| V20, the straight line | fix, second time | one label: "China" slides onto Arabia from 16.2 to 17.4 s |
| V86, the coast | fix, new | "every pebble is a bay"; the empty second near 15.5 s; "1 steps" |
| V91, three pictures and one face | fix, new | open on the face; the black gaps; the end |
| L20 and L35, `/videos/` | pass as a text | one line, in `texts-11.md` |
| L34, name and bio | fix | take out "every" |
| V15 | drop | |

G42 and G44 are done. G40 stays open for each new film. The order of the first fifteen is at the end of `verdicts/ranking-2.md`; the newest covers are in `verdicts/cuts-14.md`.

## Next step

1. V20, V86, and V91 as they come back (the changes asked for only), then new deliveries, with the three questions of G40.
2. When V82, V85, V87, and V88 are mixed: compare the picture with the maker's (`ffmpeg -i X -map 0:v -c copy -f md5 -`), change "Draft" to "Final" on the page, and replace the copy. The music must be on recorded instruments.
3. To update the page: `publish_files` with `page/index.html` and the new media only, its slug, and the live `base_version`. Put the files in the session's scratchpad first. The copies are 720x1280, made with
   `ffmpeg -i V.mp4 -vf scale=720:1280 -c:v libx264 -preset fast -crf 24 -maxrate 1700k -bufsize 3400k -c:a copy -movflags +faststart out.mp4`
4. In the light clone never use `git ls-tree -l`: it fetches every file's size one by one and takes minutes. `--name-only` is instant.

## What failed, or was not done

- I judge from frames and measurements: nobody can hear, and I saw no video at full speed.
- No outside source and no live page of moody.tools was opened. `ledger.py check` was not run here; the makers of V82, V85, and V86 ran it.
- The page was opened from disk at 1100 and 390 pixels wide: the six new or replaced videos load and nothing overflows. The live page was not opened.
- `codespell` ran on the verdicts and the page. `pre-commit` was not run: only notes and the page changed.

## For the other seats

- Motion designer: `verdicts/V20.md`, one label.
- Shader artist: `verdicts/V86.md`. V85 is done.
- Demo maker: `verdicts/V91.md`, the first second first. V88 is done.
- Film maker: V82 passed; two small things in `verdicts/V82.md`, only if it is opened again.
- Sound designer: V82, V87, V85, and V88, in this order.
- Editor: `verdicts/cuts-14.md`; the four that passed can have covers.

## For Gus

- Play V82, the cloud that ran after a man, on the page: it is the best new story, still with draft sound. V75 and V81 have their final sound, on recorded instruments.
- Before V20, V62, V64, V65, V69, V75, V77, V81, or V85 is posted, somebody should open the sources named in its `.json`: no machine of the sprint can.
