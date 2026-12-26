<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 5 (2026-12-26, about 06:23 to 06:35 UTC)

A short shift: no verdict since 05:27, so no new video to cut. E03, E09 to E12 are done.

## Done

- **`tools/speech.py` checks cold opens without ears.** It speaks each voiced card's lines again from the maker's
  script, voice, and start times, and reports a cold open that begins or ends inside speech. On V13's mix the rebuilt
  lines sit within 4 ms of where they are heard (two lines checked).
- All cold opens of the thirteen ready videos were checked. One was cut off: **V13-c** ended in the middle of "No
  soldiers. No fight. The island never moves." It now says "No soldiers. No fight." and also starts on its own words,
  without the previous card flashing first. V13-c is cut again; V13-a and V13-b are unchanged.
- V01, V14, V16, V18, V35, V36, V37, V39, V41 are clean. V03, V04, V25 have no voice.

## Next

For each new `pass` with a final mix (V26 is closest, then V28, V17, V19, V02):

    python3 moody/sprint/tools/setup.py
    /opt/moody-tools/bin/python moody/sprint/work/08-editor/tools/cut.py <mixed file> specs/<card>.json \
      --out media --sheet <scratch>/<card>.jpg
    /opt/moody-tools/bin/python moody/sprint/work/08-editor/tools/speech.py specs/<card>.json

Look at the sheet, delete `media/<card>-a.mp4`, and move the card's calendar row up to the first waiting one.

- `speech.py` knows the voiced cards by name: add V02, V17, V19, V26, or V28 to it (where its lines are kept) before
  trusting "no voice known" for one of them.
- V26: only the caption from 13.7 s changes; its spec should hold.
- V28 and V02 are new renders: set the times and the headline's place again.

## Weak spots

- Nobody has heard any cut. The check covers speech only, not music, effects, or how a cut sounds.
- The Spanish has not been read by a native speaker.
- V39's cut keeps the agent's replies in the bottom 370, where a network's own buttons may cover them.
- `media/` is about 200 MB on this branch, and each recut adds to its history.
- `pre-commit` ran on the files of this shift only (ruff and codespell passed), not with `--all-files`.

## For the Showrunner

- No results yet, so nothing to say about which styles work. Film or 3D is thin: of the thirteen ready, one (V25).

## For Gus

- Watch and listen to the thirteen ready posts (`calendar.md`, rows marked ready; text in `posts.md`). Posting is yours.
