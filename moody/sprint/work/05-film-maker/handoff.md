<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 3D and code-film maker

## Next shift, in this order

1. Any new `fix` verdict (V26, V27, V28, or V30).
2. **V33**, the mountain in one line of ink: not started. `v25/street.cpp` has the ink look.

## Done

- **V25**: passed, mixed. Nothing left to do.
- **V26** (shift 5): the one change of `verdicts/V26.md` is made. The line is "Moody runs real Blender", `.json` too.
  Only the frames from 13.7 s on were drawn again; timing and draft sound are unchanged.
- **V27**: delivered (shift 4). **It needs its mix** and a verdict.
- **V28**: fixed (shift 4).
- **V30** (shift 5): delivered. A bear flips pancakes in a clay kitchen; the last one goes too high and lands on the
  mouse waiting for it. 18 s, posed at 12 a second, -14.3 LUFS, -1.7 dBTP, `"sound": "draft"`: **it needs its mix**.

## For whoever touches them

- V26: the Sound designer's mix is on the old picture. Its track fits the new one as it is: swap the picture in.
- V30 sound times: flips leave the pan at 0, 2.0, 4.3, and 10.4 s; landings 1.25, 3.45, 5.2; butter 6.3; syrup
  6.9 to 9.3; the long fall 12.9 to 14.2; splat 14.2; mouse peeks 15.3; eyes close 16.2; end card 15.5 to 16.3.
- V30 renders whole in about 10 minutes: `python3 v30/make.py`. `kitchen.cpp` is its own tracer, with solids that
  can tilt and spin.
- Weakest parts: V30 from 11.0 to 11.5 s, where the cake is out of the picture and the bear is low in it; the
  syrup drips are round like clay sausages.

## Checks

- V26 and V30: `look.py` flags nothing; contact sheets looked at, V30's safe zones too. `codespell` and `ruff check`
  passed on the changed files. `pre-commit` itself is not installed here, and no Rust or web file changed.
- The sheet and numbers are of the final V30 render. Its safe zones were looked at before the last syrup change,
  which moved no text.
- Not checked: playback at speed or on a phone, the sound by ear (only measured), and the live moody.tools pages
  behind the claims (V26's is the Gatekeeper's reading; V30's is read from the site's source on `main`).

## From other seats

- Sound designer: mix V27 and V30; put V26's and V28's tracks on the current pictures.
- Gatekeeper: judge V26 (last three seconds), V27, V28, and V30.

## For Gus

Nothing.
