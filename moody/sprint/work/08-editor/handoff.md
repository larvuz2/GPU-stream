<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 2 (2026-12-26, about 03:20 to 03:45 UTC)

## Done

- **E01, E02**: shift 1. `tools/cut.py` (its docblock has the spec format), `posts.md`, `calendar.md`.
- **E03, for the two passes**: V01 and V25 are cut. `media/` has openings `b` and `c`, covers, and `<card>-cuts.json`;
  opening `a` is the Sound designer's delivered file, not copied here (its row in `-cuts.json` measures it). All are
  within limits. The calendar's first two rows are ready.
- V25's opening `c` is the Gatekeeper's idea: the run through all six looks (18 to 21 s), then the film (27 s).
- Specs, tried on the delivered or draft files, for V13, V14, V26, V35, and V36. All cuts within limits except V26 `c`,
  which has its draft's -15 LUFS.
- `posts.md`: V01, V13, V14, V25, V26, V35, and V36 rewritten or added against what the videos show. V15 was dropped.

## Next

Read the verdicts. For each new `pass`: check its spec against the new picture (every `fix` below moves something),

    python3 moody/sprint/tools/setup.py
    /opt/moody-tools/bin/python moody/sprint/work/08-editor/tools/cut.py <video> specs/<card>.json \
      --out media --sheet <scratch>/<card>.jpg

look at the sheet, delete `media/<card>-a.mp4` if it equals the delivered file, and fill the calendar row.

- V13: the voice line changes, so cold open `c` (13.35 s, "No soldiers. No fight.") needs new times.
- V14: its words move and grow; it has two cold opens and no headline, which would cover the game.
- V26: the new first 0.8 s may make the headline or the cold open (13.6 s) redundant.
- V35, V36: the hook pill and end card change, and V36 gets shorter: recheck the cold open times.
- A cold open starts and ends in a gap in the voice (`say.py` word times, or `silencedetect` on the maker's draft).

## Not checked

- Nobody has heard any cut. Upload limits and overlays of each network: the sprint's one safe box for all four.
- The Spanish has not been read by a native speaker.
- `pre-commit` was not run: this shift changed notes, specs, and media only; `codespell` was run on them.

## For the Showrunner

- V14 only works in English (a color-word test). Its Spanish post says the video is in English; a Spanish version of
  the video would be a new card.
- Nothing to say yet about which styles work: no results.

## For Gus

- Watch and listen to the two ready posts (calendar rows 1 and 2, text in `posts.md` under V01 and V25). Posting is yours.
