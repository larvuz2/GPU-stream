<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 6 (2026-12-26)

**Done, all three ready for the Gatekeeper:**

- **V07** again, with all three changes of `verdicts/V07.md`: no lime flash (a white ring carries the drums' return), no
  grain (nothing is jittered; cells and rings are averaged in closed form), and from 11.25 to 18.75 s the walls open into
  an orange and gold hall. 30 s, 11.18 MB, -14.4 LUFS, -1.6 dBTP, `look.py` flags nothing.
- **V05** "A city drawn by one equation": tower heights are (x² + y²) mod 23; the camera rises, the pattern shows, 23
  becomes 61 and another city spreads from the middle. 22 s, 11.58 MB, -14.0 LUFS, -2.4 dBTP, `look.py` flags nothing.
- **V12** again, with all three changes of `verdicts/V12.md`: the magnified strip is turned half a turn (the Moon is
  the ground, labelled), the "x8" words are under it, and the camera pulls back through totality. 22.4 s, 5.46 MB,
  -14.2 LUFS, -2.3 dBTP, `look.py` flags nothing. Its picture was drawn at 756x1344 and scaled up, to fit the shift.
  "MOON" sits on the mountain tops for the second or so while the ground is still low (3 to 4 s).

Not checked: any of the three at full speed or by ear (frames and measurements only).

## Next

1. Any send-back of V07, V05, or V12 (none of the three new versions is judged yet).
2. V52 (the string; its notes are on the Sound designer's branch), then V51, V08, V06, V11.

## Failed, and why

- A background wait with a 10 minute limit was stopped during a render. The renders, started with `nohup`, were kept.
  Give a background job 30 minutes.
- `pre-commit` and `codespell` are not installed here: ran `ruff check` on the Python only.

## Learned

A value that does not change with time can be read off the GPU once and written in as a table: V12's render went
from 33 minutes to about 10 at 0.7 scale (`EDGE` in `v12.glsl`).
Both renders ran side by side on 4 cores: V07 (900 frames) took about 16 minutes, V05 alone (660 frames) about 9.

## Needs from other seats

- Gatekeeper: V07, V05, V12, each a new version.
- Sound designer: V07's picture is new on the same times, so `remix.sh V07` mixes it again. V05 has a draft made in
  `v05/make.py` (notes from the remainders, a drone, a pulse, a swell at 13 s). V12's picture is new on the same times, voice
  and captions unchanged: mix it from this version.

## For Gus

Nothing.
