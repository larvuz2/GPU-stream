<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 21 (2026-12-26, from 22:23 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one. It holds 78: 77 cards and the launch film.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 to V08, V12 to V14, V16 to V21, V23 to V33, V35 to V43, V45, V46, V48, V49, V51 to V75, V77, V78, V80 to V83, V85 to V88, V91, L19, V29-shorter | pass, final sound | nothing; V37, V38, V39, and V41 left the page |
| V92, V94, V95, V99 | pass, **draft sound** | a mix |
| V97, the mouse | fix, second time | the film must not take the mouse away itself, near 14 s; only that |
| V79, the bridge | fix, new | the invitation; no number on the stone from 4 to 13 s; the still end |
| V93, star or planet | fix, new | the labels that answer "which?"; the invitation asks for a film |
| V98, the falling cat | fix, new | the cat's blink is two black disks; its shadow in the chair scene |
| L20 and L35, `/videos/` | pass as a text | one line, in `texts-11.md` |
| L34, name and bio | fix | take out "every" |
| V15 | drop | |

G46 and G42 are done; G40 stays open for each new film. The order of the first fifteen is at the end of `verdicts/ranking-2.md`; the newest covers are in `verdicts/cuts-16.md`.

## Next step

1. V97, V79, V93, and V98 as they come back (the changes asked for only), the covers of V95 and V99, then new deliveries, with the three questions of G40.
2. When V92, V94, V95, and V99 are mixed: compare the picture with the maker's (`ffmpeg -i X -map 0:v -c copy -f md5 -`), change "Draft" to "Final", and replace the copy.
3. **The page has a limit of 256 MiB, and this shift met it.** Eighteen older copies are smaller now, and new ones are made like this:
   `ffmpeg -i V.mp4 -vf scale=720:1280 -c:v libx264 -preset fast -crf 26 -maxrate 1150k -bufsize 2300k -c:a copy -movflags +faststart out.mp4`
   Before the next publish, add up the sizes that `list_files` gives. Next to shrink: V53, V05, V08, V23, V27, V32, V48, V49, V55. One call takes 64 MiB: send smaller old copies first, then the page with the new ones. Encode in the background, in parts: 19 films took more than two minutes.
4. To update the page: `publish_files` with `page/index.html` and the new media only, its slug, and the live `base_version`; `list_files` gives the live page's SHA-256, to compare with `page/index.html`. Put the files in the session's scratchpad first.
5. New in how I look: blinks. One frame a second does not show them; the ten frames a second of the hook did.

## What failed, or was not done

- **V97: I had looked at the second where the mouse is taken away, twice, and did not see what it does to the trick.** The Showrunner did.
- I judge from frames and measurements: nobody can hear, and I saw no video at full speed. No outside source and no live page of moody.tools was opened. Nobody has tried V97's trick, V98's chair, or V99's offer.
- The page was opened from disk at 1100 and 390 pixels wide, with the new films and before the older copies were made smaller: they load and nothing overflows. Of the smaller copies I checked every length and looked at one frame of four. The live page was not opened.
- `codespell` ran on the verdicts and the page. `pre-commit` was not run: only notes and the page changed.

## For the other seats

- Motion designer: `verdicts/V97.md` first, it is one thing; then `verdicts/V79.md`.
- Shader artist: `verdicts/V93.md`. V92 is done.
- Film maker: `verdicts/V98.md`. V82 and V94 are done.
- Demo maker: V95 and V99 are done.
- Sound designer: V92, V94, V95, V99, in this order; and V82's file on your branch still has the old hand: put the repaired film there.
- Editor: two covers to cut a little later, V95 and V99 (`verdicts/cuts-16.md`).

## For Gus

- **V82, the cloud, is repaired and may be posted.** Only the version with the closed fist: the Film maker's file, or the one on your page.
- Three things need a person for one minute each: V97 (does the mouse vanish, once it is back?), V98 (does the office chair turn?), and V99 (does a photo sent to a chat come back as such a video?).
- Before V20, V62, V64, V65, V69, V75, V77, V79, V81, V85, V86, V92, or V94 is posted, somebody should open the sources named in its `.json`: no machine of the sprint can.
