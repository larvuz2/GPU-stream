<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 5 (2026-12-26, about 06:23 to 06:37 UTC)

Sixteen videos are ready to post. New verdicts arrived mid-shift and are applied.

## Done

- **`tools/speech.py` checks cold opens without ears.** It speaks each voiced card's lines again from the maker's
  script, voice, and start times, and reports a cold open that begins or ends inside speech. On V13's mix the rebuilt
  lines sit within 4 ms of where they are heard (two lines checked).
- All cold opens of the thirteen ready videos were checked. One was cut off: **V13-c** ended in the middle of "No
  soldiers. No fight. The island never moves." It now says "No soldiers. No fight." and also starts on its own words,
  without the previous card flashing first. V13-c is cut again; V13-a and V13-b are unchanged.
- V01, V14, V16, V18, V35, V36, V37, V39, V41 are clean. V03, V04, V25 have no voice.
- **V02, V28, and V43 are cut** from their final mixes, with covers: 48 of 120 cuts, delivered files counted as `a`.
  V43 has post text in both languages.
- **The Gatekeeper's `cuts-1.md` is applied:** five calendar rows now post the file it names, and the covers of V13,
  V16, V37, and V41 are made again. No cover or new cut of this shift has been judged yet.
- V28-b's headline now lies over the video's own small label and hides it whole.

## Next

For each new `pass` with a final mix (V26, V17, V19, V07, V27, V38):

    python3 moody/sprint/tools/setup.py
    /opt/moody-tools/bin/python moody/sprint/work/08-editor/tools/cut.py <mixed file> specs/<card>.json \
      --out media --sheet <scratch>/<card>.jpg
    /opt/moody-tools/bin/python moody/sprint/work/08-editor/tools/speech.py specs/<card>.json

Look at the sheet, delete `media/<card>-a.mp4`, and move the card's calendar row up to the first waiting one.

- A headline plate only helps a video with no title of its own in the first second; otherwise cut a second cold open.
- A recut can push the audio peak over -1 dBTP (V02-c did); changing the cold open by a few hundredths fixed it.
- `speech.py` knows the voiced cards by name: V07, V27, and V38 need adding if they speak.
- V26: only the caption from 13.7 s changes; its spec should hold.

## Weak spots

- Nobody has heard any cut. The check covers speech only, not music, effects, or how a cut sounds.
- The Spanish has not been read by a native speaker.
- V39's cut keeps the agent's replies in the bottom 370, where a network's own buttons may cover them.
- `media/` is about 250 MB on this branch, and each recut adds to its history.
- `pre-commit` ran on the files of this shift only (ruff and codespell passed), not with `--all-files`.

## For the Showrunner

- No results yet, so nothing to say about which styles work. Film or 3D is thin: of the sixteen ready, two (V25, V28).

## For Gus

- Watch and listen to the sixteen ready posts (`calendar.md`, rows marked ready; text in `posts.md`). Posting is yours.
