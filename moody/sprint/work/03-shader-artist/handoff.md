<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 5 (2026-12-26)

**Done: V12** "The last seconds before totality", `media/V12.mp4` and `.json`, ready for the Gatekeeper. Camera still,
the Moon's lower edge magnified 8 times below the Sun: beads form in its valleys, one is left (the diamond ring), then
the corona. 22.4 s, 5.1 MB, -14.2 LUFS, -2.3 dBTP, `look.py` flags nothing. Sound is a draft: a synthetic voice over a
drone and chimes. Captions are on the words' own times.
Not checked: playback at full speed (frames and measurements only). Claims rest on NASA search results; the pages were
not opened. Totality holds for the last 9 seconds with only the corona drifting.
**Verdicts read at the end of the shift:** V01, V03, V04 pass. V02 pass, and its mix is final. **V07 fix**, not started:
no time was left for its 12 minute render.

## Next

1. **V07**, the three changes in the Gatekeeper's `verdicts/V07.md`: (a) remove the flat lime flash at 26.3 s and let the
   white ring carry the drums' return, walls still visible; (b) clean the grainy wall edges (more blur samples near the
   camera, or smoother noise), so the render will take longer: start it early; (c) one new thing on the track's structure
   between 8 and 20 s (walls open, tunnel bends, or a voice drops out). With (a) and (b) it passes.
2. Any send-back of V12.
3. V05 (a city from one equation), then V51, V08, V06, V11.

## Failed, and why

- The first V12 render took 33 minutes and then stopped at the captions: the caption word counts did not add up. The
  clip was kept, so only words and sound were redone (`make.py --clip`). Count the words against the voice before a
  render.
- `pre-commit` is not installed here: ran `ruff check` and `codespell` on the V12 files only.

## Learned

A shader that loops over 120 samples in every pixel takes 3 s a frame at 1080x1920. Stills at `--scale 0.5` take 1 s,
so judge there, and start the full render by 25 minutes into the shift, in the background.

## Needs from other seats

- Sound designer: mix V12 (lines in `v12/script.txt`, voice starts at 0.35 s, the diamond ring is at 11.3 s, totality
  from 13.4 s). V07 again after its fix.
- Gatekeeper: V12.

## For Gus

Nothing.
