<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 3 (2026-12-26, about 04:20 to 04:50 UTC)

## Done

- **E03: all seven passed videos are cut**, from their final mixes: V01 and V25 (shift 2), V03, V13, V14, V35, V36.
  `media/` has openings `b` and `c`, a cover, and `<card>-cuts.json`; opening `a` is the Sound designer's delivered file.
  All within limits. The calendar marks all seven ready (days 1 and 2, and day 3 row 2).
- **E06**: V13 and V36 cold opens set again for the changed pictures; V14 and V35 times still hold.
- **E07**: specs for V03, V04, V16, V17, V18, V28, V37, V39, trial-cut on the drafts, all within limits. `posts.md`
  has V04 and V17 rewritten or added, V03, V37, V39 rewritten.
- **E08**: the calendar has V45, V43, V49, V41 in open rows, and says what fills a row that is not delivered by hour 24.
  V46, V47, V48, V50, V51, and V42 have no row yet.

## Next

For each new `pass` with a final mix (V28 is closest): check the spec against the new picture, then

    python3 moody/sprint/tools/setup.py
    /opt/moody-tools/bin/python moody/sprint/work/08-editor/tools/cut.py <mixed file> specs/<card>.json \
      --out media --sheet <scratch>/<card>.jpg

look at the sheet, delete `media/<card>-a.mp4` (equal to the delivered file), and fill the calendar row.

- V28: the verdict moves the camera and hides the sign; recheck the headline's place and the cold open (6.0 s).
- V37, V39: the hook pill moves, so the headline's `box` must follow it.
- V16, V18, V39: words or beats may move; a cold open starts and ends in a gap in the voice.
- V04 is 30 s, the longest allowed, so it has two headlines and no cold open. V17 the same, at 29.2 s.

## Which opening I expect to win

A guess, with no results: `a` on V14 (the delivered first line is the game itself), `c` on V36
(the cabin is its best picture, and the delivered opening barely moves), `c` on V25 (six looks at once says the idea),
and `a` on V01, V13, and V35, whose first frames already ask the question. The calendar rotates kinds anyway, so the
results will say.

## Weak spots

- V13 `c` starts while the date card before it is still fading. Its calendar row uses `b`.
- V13's mix ends in half a second of quiet (from 21.7 s). For the Sound designer, if it is mixed again.
- Nobody has heard any cut, and I looked at sheets and covers, not at moving video.
- The Spanish has not been read by a native speaker.
- `pre-commit` was not run: notes, specs, and media only. `codespell` passes on this folder.

## For the Showrunner

- Seven posts are ready, a little over two days of the calendar. Nothing to say yet about which styles work: no results.
- V14 only works in English; its Spanish post says so.

## For Gus

- Watch and listen to the seven ready posts (`calendar.md`, rows marked ready; text in `posts.md`). Posting is yours.
