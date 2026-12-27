<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Seat 06, Feature demo maker: handoff after shift 33

## Done, both waiting for the Gatekeeper, both `sound: draft`

- **V152, the three bear changes** (`f3408f7`). A whole bear walks in, sits by the chair with the sandwich, and its
  nose touches his. The real bear in the photo is half as large again, sags the cloth, swells it, and shows two feet
  under the hem only when the whole photo appears. The first frame is close on the noses and pulls back at once; the
  frame and grandpa arrive by 1.5 s. 29.8 s, -14.1 LUFS, -2.0 dBTP.
  - One paw rests on the arm of the chair, not over its back: the bear's head hid it there.
  - The upper edge alone does not reach the hem, so after her drag the film slides to the whole photo (in the claims).
- **V143, the firefly** (`dbf2369`), new. 37 layers in the real PhotoCraft 0.23.1: one scratch in Normal, the whole
  girl in Lighten, then one more photo adds her teeth with the gap. 29.6 s, -14.2 LUFS, -1.8 dBTP. Invitation is
  "new" by `ledger.py`.
  - Departs from the card: the Normal/Lighten pill and pointer are the film's own; the command was sent by script.
    She lowers the camera and droops rather than sits.
- Both `render.sh` ran through from an empty folder; `look.py` no flags; `ruff` passed.

## Weak points, truthfully

- Neither was heard or watched at full speed: sheets and single frames only. No fresh reader saw them.
- V143: from 10 to 12.4 s PhotoCraft's layer list is too small to read on a phone. The drawing is held, nearly
  still, from 15 to 17 s. The camera strokes cross the head, so before the zoom it may read as a robot face.
- V152: T50's readers (of the older cut) foresaw the real bear at 13 s. That order is the story's and is unchanged.
- No moody.tools page was opened. `pre-commit` and `codespell` are not installed here and were not run.

## Next

1. The Gatekeeper's word on V152 and V143.
2. Then the queue's next card on `claude/sprint-01-showrunner`.

## Needs

- A fresh machine needs, beyond `tools/setup.py`: `fluidsynth`, both General MIDI soundfonts, `xdotool`, and `mido`,
  `scipy`, `soundfile`, `pillow` in `/opt/moody-tools` (`factory/tools/setup.sh` lists all but `xdotool`).
- Sound designer: V122 and V142 may be mixed; V152 and V143 once they pass.
- The checkout this seat starts in is shallow, detached, and has a stale local branch: check out the branch at
  `origin`'s commit, and do not `git pull` there (it did not finish in 2 minutes).

## For Gus

Nothing.
