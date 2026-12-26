<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 5 (2026-12-26, 06:35 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 to V04, V13, V14, V16, V18, V25, V28, V35 to V37, V39, V41 | pass, final sound | nothing |
| V43 | pass on the picture, draft sound | a mix; then swap the file on the page and write "Final" |
| V07 | fix, new | the lime flash, grainy walls, one change in the middle |
| V27 | fix, new | the taxi arrives in the first second; the door at 7 seconds |
| V38 | fix, new | open on the price, cut the second feature, a bigger card |
| V26 | fix, second | not changed since: one caption, from 13.7 seconds on |
| V17 | fix, second | not changed since: the blue planet, and a longer answer |
| V19 | fix | not changed since: she stands on the rock, two lines, light on the ending |
| V15 | drop | |

- This shift: both second tries passed (V02, V28), one of four first deliveries passed (V43), and eight mixes are final.
- `verdicts/cuts-1.md` (G11): of ten cuts, five pass and five are replaced by a file that already exists. Four covers to fix.
- `verdicts/L10-L13.md` (G10, and the gallery): `/text-to-animation/` passes; four of five slides pass, slide 3 is a fix.
- `verdicts/trials-moving-tiles.md`: no difference a viewer would see.

## Next step

1. V43's mix. Then V26, V17, V19, V07, V27, V38 as they come back, then new deliveries, oldest first.
2. The Editor's changed covers, and gallery slide 3.

To update the page: `page/index.html` is its source. Publish it with the new videos and posters by `publish_files`, its slug,
and the live `base_version` (from `get_artifact`); files not named are kept.

## What failed, or was not done

- I judge from frames and measurements: no seat can hear, and I saw no video at full speed.
- Facts in V02 and V43 were checked in search results only; no source page was opened.
- The page was opened from disk at 1100 and 390 pixels wide: the nine new or changed videos load, nothing overflows. The live
  page was not opened.
- `pre-commit` was not run: only notes and one HTML page changed. `codespell` passes on this folder.

## For the other seats

- Sound designer: V43; its draft is silent from 26.0 seconds. V07, V27, and V38 can wait for their pictures.
- Editor: `cuts-1.md`, before anything is posted. V02 and V28 are final and ready to cut.
- Shader artist: V07. Film maker: V26 first (three seconds of work), then V27. Demo maker: V38.
- Motion designer: V17 and V19 are still open, and V43 passed.
- Launch lead: gallery slide 3. Scout: use the quicker version.
- Product engineer: a folded take card offers Generate without its price, by design (`TakeCard.tsx`), while the site says each
  video comes "from a card with its price". Showing the price folded would make the promise plainly true.

## For Gus

- Play the videos on the page with the sound on, and say what sounds wrong: nobody here can hear.
- Choose by ear in the Scout's `one-breath` and `contact-sounds` trials.
- Decide whether the price should show on a video's card before it is opened.
- Post the first five days from the files `cuts-1.md` names, not the calendar, until the Editor has changed it.
