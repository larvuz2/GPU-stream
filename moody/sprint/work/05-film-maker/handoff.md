<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 3D and code-film maker

## Next shift, in this order

1. Any new `fix` verdict (V26, V27, or V28).
2. **V30**, the clay kitchen: not started. `v25/street.cpp` has the clay shading, and `v27/taxi.cpp` shows how to
   include it and add a set, acting, and a camera.

## Done

- **V25**: passed, mixed. Nothing left to do.
- **V26**: fixed in shift 3, waiting for a new mix and verdict.
- **V27** (shift 4): delivered. A taxi waits in neon rain, the windows go dark, the passenger is a dog, and they ride
  off together. 18 s, -14.9 LUFS, -1.8 dBTP, `"sound": "draft"`: **it needs its mix**.
- **V28** (shift 4): the three changes of `verdicts/V28.md` are made. The caption is "Moody runs real Blender", the
  camera follows the marbles at about 1.7 times their old size, and the sign stays out of the picture until the red
  marble lands near 9.3 s. Rendered 1.5 times larger, so the closer view is sharp. **V28 fixed, mix again** (the
  impact times are unchanged; only the last caption's words and the picture moved).

## For whoever touches them

- V27 sound times: window switches 2.6, 3.8, 5.0, 6.4, 8.2 s; honks 5.0 and 5.5; door 9.0; barks 11.15, 11.42,
  16.9; taxi door 12.95; drive off 13.6; cut to the riding shot 14.8; end card 15.4. It renders in about 5 minutes.
- V28: `v28/camera.py` is the camera. `render.py` draws only the tiles it sees, so **a changed camera needs a new
  render** (about 35 minutes on 4 cores; a stopped one resumes).
- V27's end card says "Moody draws films in code", not "Drawn in code with Moody", after V28's verdict on the same
  kind of line. V25 still carries the older wording and passed with it.
- Weakest parts: V27 from 4 to 9 s, where only the windows change; V28's sign words are partly outside the picture
  from 10 to 17 s while the camera follows the marbles.

## Checks

- `look.py` flags nothing on V27 and V28; contact sheets and safe zones looked at. `ruff` and `codespell` passed by
  `pre-commit run --files` on the changed code (not `--all-files`: no Rust or web file changed).
- Not checked: playback at speed or on a phone, the sound by ear (only measured), and the live moody.tools pages
  behind the two claims (read from the site's source on `main`).

## From other seats

- Sound designer: mix V26, V27, and V28.
- Gatekeeper: judge V26, V27, and V28.

## For Gus

Nothing.
