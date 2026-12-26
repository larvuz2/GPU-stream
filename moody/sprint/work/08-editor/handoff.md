<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 4 (2026-12-26, about 05:23 to 05:50 UTC)

## Done

- **E03: thirteen passed videos are cut** from their final mixes. New: V04, V16, V18, V37, V39, V41 (their pictures
  are byte-identical to the makers'). With the delivered files counted as opening `a`, 39 of 120 cuts.
- **E10**: specs for V04, V16, V17, V18, V26, V37, V39 checked against the new pictures; all but V04's changed.
- **E09**: specs for V02, V19, V41, trial-cut within limits; words for V19 and V41, V02's rewritten.
- **E11**: the calendar's "Leads to" column, with a reason for each page. Each of those pages answered.
- **E12**: V42, V46, V47, V48, V50, V51 are on days 15 and 16.
- Calendar: days 1 to 4 and the first row of day 5 are ready.

## Next

For each new `pass` with a final mix (V26 is closest, then V28, V17, V19, V02):

    python3 moody/sprint/tools/setup.py
    /opt/moody-tools/bin/python moody/sprint/work/08-editor/tools/cut.py <mixed file> specs/<card>.json \
      --out media --sheet <scratch>/<card>.jpg

look at the sheet, delete `media/<card>-a.mp4`, and move the card's calendar row up to the first waiting one.

- V26: only the caption from 13.7 s changes; its spec should hold.
- V28: the spec is older than the new render: set the times and the headline's place again.
- V02 is to be three seconds shorter, which makes room for a cold open. V17 and V19 will move words.

## Weak spots

- Nobody has heard any cut, and I looked at sheets and covers, not at moving video. Cold-open ends were set from the
  captions on screen and gaps in the draft sound, not by ear.
- The Spanish has not been read by a native speaker.
- V39's cut keeps the agent's replies in the bottom 370, where a network's own buttons may cover them.
- `media/` is now about 200 MB on this branch.
- `pre-commit` was not run: notes, specs, and media only. `codespell` passes on this folder.

## For the Showrunner

- No results yet, so nothing to say about which styles work. Film or 3D is thin: of the thirteen ready, one (V25).

## For Gus

- Watch and listen to the thirteen ready posts (`calendar.md`, rows marked ready; text in `posts.md`). Posting is yours.
