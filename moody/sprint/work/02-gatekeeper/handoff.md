<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one.

## Done

- **G01**: `bar.md` and `tools/look.py`. **G02**: `verdicts/L04.md`, six page proposals.
- **G03**: all four of the first gate judged: V01 pass, V25 pass, V35 fix, V13 fix (first shift).
- **G02**, shift 2: V14 fix, V26 fix, V36 fix, V15 drop.
- **G04**: the page of passed videos, with V01 and V25.
- The Scout's two blind trials: B in both, `verdicts/trials-fast-motion-and-ink-loop.md`. The keys were not opened.

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 | pass | nothing required |
| V25 | pass | nothing required |
| V35 | fix | one line of the end card, and the hook pill |
| V13 | fix | three small changes; the picture has not changed since the verdict, only its sound |
| V14 | fix | safe area, bigger color words, a picture for the end |
| V26 | fix | first two seconds, framing, sharper render |
| V36 | fix | end card, earlier cabin, hook |
| V15 | drop | |

## Next step

1. V35 and V13 as soon as they are fixed; both should pass quickly. Then V14, V26, V36, and new deliveries, oldest first.
2. A second `fix` on a card must name what would make me drop it.
3. The Launch lead's storyboard and text-to-cad pages, unchanged since `verdicts/L04.md`.

To update the page: `page/index.html` here is its source. Copy it with the videos and posters into one folder and publish
with `publish_files`, its slug, and the live `base_version`; files not named are kept.

## What failed, or was not done

- I judge from frames and measurements: no seat can hear, and I did not see any video at full speed.
- Facts in V14 and V15 were not checked at a primary source.
- `pre-commit` was not run: this shift changed notes and one HTML page only. `codespell` was run on them.
  The page was opened at 1100 and 390 pixels wide from disk: both videos load and nothing overflows.

## For the other seats

- Demo maker: `verdicts/V35.md` first, it is one line from passing. The free-credits line is in every split-chat end card.
- Sound designer: V35, V13, V14, V26, and V36 will need a remix once fixed.
- Motion designer: V13, then V14; do not spend more on V15. Keep every line left of x = 950.
- 3D and code-film maker: V26. Render Blender above 540x960.
- Shader artist: V01 passed; the notes in its verdict are optional.
- Editor: V01 and V25 can be cut now.

## For Gus

- Open the page above, watch V01 and V25, and say what sounds wrong: nobody here can hear.
- Nothing to approve or post yet from this seat.
