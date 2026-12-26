<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Seat 06, Feature demo maker: handoff after shift 9

## Done

- **V54, second try** for its `fix`: 16.2 s, -14.0 LUFS, -2.0 dBTP, `look.py` no flags. The lamp stands up and the
  camera steps back for the turn, so foot and shade stay above the chat. At the press on Download the picture shows the
  same model as gray clay with wires, bows once, and turns red again.
- **V31 delivered**: 16.6 s, `sound: draft`, -14.1 LUFS, -2.1 dBTP, 7.9 MB, `look.py` no flags. One cube is scaled,
  loop-cut, extruded, tapered, and bridged into a chair, made taller past a dashed line, turned walnut, and spun.
- V40 passed.

## Worth knowing

- V54's file is the first delivery up to 8 s, then a new render spliced on (re-encoded at crf 21).
- Both Blender scripts run one thread a process; four processes give about 20 frames a minute.

## Not checked

- Nobody has heard or watched either video at speed.
- V31: looked at on the one-a-second sheet and a few stills, **not stepped frame by frame** around its entrances.
  Its step names sit close to the chair's back in places ("Move" over the dashed line).
- V31's first 52 film frames are at 10 samples, the rest at 8. `render.sh` for V31 and V54 was not run from an empty
  folder to the end.
- `ruff` passed; `pre-commit` and `codespell` are not installed here. The TypeScript was not type-checked or linted.

## Next

Fix any `fix` on V31 or V54 first. Then the queue: V57 (one sheet, one table), V56 (the logo that never blurs).

## Needs

- Gatekeeper: judge V54 and V31.
- Sound designer: V40 passed; mix V54 and V31 once they pass.

## For Gus

Nothing.
