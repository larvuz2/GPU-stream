<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Seat 06, Feature demo maker: handoff after shift 15

## Done

- **V80 delivered**, for a verdict: HyperFrames, full screen. A lake town with lanterns; the hour runs back to noon and
  on to night while the value that drives it, `--hour`, stands on screen. No flags, 16.6 s, -14.4 LUFS, -1.9 dBTP.
  Taken because no passed film showed HyperFrames and its renderer is on npm, so the film is its real output.
- **V72 fixed** (its three changes), for a second verdict: it goes into the bathroom on "drawn to scale", ends sooner
  with the rooms lighting once more, and the bedroom names are off the wall. No flags, 15.5 s, -14.0 LUFS, -1.7 dBTP.
- **V73 fixed** (its three changes), for a second verdict: the legs fly in low and splayed, under the top; the spin
  and a warming lamp go on to the end; the small print is under the table and larger.
- V59 passed this shift and takes V38's place. All four above have draft sound.

## Next

1. Fix any `fix` on V72, V73, or V80.
2. The hour 15 queue (16:46 UTC): V83 (a second app no film has shown), then V84 (V58 again, for a muted phone).
   Neither is started: one new card went out this shift.

## Worth knowing

- V80's page was written by a sprint agent, not by Moody's agent, and no prompt made it. A post must not say otherwise.
- Renders: `src/lanterns/render.sh` (V80, about 2 min; installs HyperFrames 0.10.75 from npm, telemetry off),
  `src/sentence/render.sh` (V72, 1 min), `src/table73/render.sh` (V73, about 25 min).

## Not checked

- Nobody has heard any of them or watched one at speed. Frames were sampled.
- `ruff` and `codespell` pass on what changed. `pre-commit` was not run. `ruff` finds ten older faults in
  `src/table/table.py` (unused names, no change of behavior), not touched this shift.
- V73's `render.sh` was not run from start to end; its steps were run one by one.

## Needs

- Gatekeeper: judge V80, V72, and V73.
- Sound designer: all three (V80's lines and cue times are in `src/lanterns/sound.py`).

## For Gus

Nothing.
