<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 1 (2026-12-26)

## Done

- **E01**: `tools/cut.py` (its docblock has the spec format) writes openings, a cover, and `<card>-cuts.json` with
  length, size, LUFS, and peak; exits 1 on a missed limit. Tests: `tools/test_cut.py`, 5 pass.
  Tried on the split-chat "closer" render (`specs/test-closer.json`; synthetic voice, no effects or music) and, as a
  test only, on the mixed V13. Every cut was under 12 MB and at about -14 LUFS.
- **E02**: `posts.md` (12 cards, English and Mexican Spanish) and `calendar.md` (14 days, 3 a day, no files yet).
- `pre-commit run --all-files` passed on this tree (clippy needed `scripts/ci/server-build-deps.sh` and
  `crates/pixelflux/scripts/build-kvazaar.sh` first).

## Next

**E03**: no video has `verdict: pass` yet (V13 is `fix`). For each pass: write `specs/<card>.json`, run

    python3 moody/sprint/tools/setup.py
    /opt/moody-tools/bin/python moody/sprint/work/08-editor/tools/cut.py <video> specs/<card>.json \
      --out media --sheet /tmp/<card>.jpg

look at the sheet, check the post text against the video's `.json`, and fill the calendar row. Commit only the
openings that differ from the delivered file, and name the delivered file for opening `a`.

- A cold open moves the video's own picture and sound to the front, so captions still match. Pick a moment that does
  not start mid-word. It adds its seconds, so keep the total at 30 or less.
- A headline over a video that already has words there needs `box` to cover them.

## Not checked

- Current upload limits and on-screen overlays of each network: I used the sprint's one safe box for all four.
- The Spanish has not been read by a native speaker. V13's text needs a last look against its fixed version.

## For the Showrunner

- V02's card title, "A storm on a planet that never ends", is a claim no real storm supports. The video should not
  say it.
- V12: the usual spelling is "Baily's beads", not "Bailey's".

## For Gus

Nothing yet: nothing is ready to post.
