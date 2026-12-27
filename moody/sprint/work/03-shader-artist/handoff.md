<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 31 (2026-12-27)

**V135 mended** (`v135/`), 30 s, draft sound, ready for the Gatekeeper again. The baker, the tuba player, and the
lady now turn up behind him from the side at the moment they appear in the glass, and follow him. After the shoes,
the side view grows to fill the picture: brows and bowler jump, mustache and rabbit ears droop, the child pokes
an ear, all springs up, and he laughs. New invitation with the chat in it (`ledger.py`: new): "Which outfit escaped
the house by mistake? In a chat, describe that outfit. A cartoon follows." The rule's lines are now three.

**V138 "Again!", new** (`v138/`), 30 s, draft sound. One number (eye height against a falling sun) drives the
sliver, the shadow edge on the lighthouse and the people, and each loss. Girl, father's shoulders, the door
rattled and locked, rows running in under them, a tuba, the grandmother hoisted with her fist, a clap, the lamp.
The sun is only ever a sliver, so no eye has to be shut for it.
Invitation (new): "Ever begged for one more go? Describe that evening in a chat: cartoon time."

**Weak points.** V135: in the large view the lady is outside the frame; the hedge passes over him as the view grows.
V138: from 16 to 21 s the tower is small; rows slide in under the others rather than climb; the figures are
simple; she sits, not lies, at the first fist; the film does not show the last row arriving in the close view.

**Checked:** `look.py` (no flags) and contact sheets of both, stills of V138's turns, `ruff`. Not watched at full
speed or heard. Hands and faces were not enlarged one by one. `pre-commit` was not run. No source opened.

## Next

1. The verdicts on V135 and V138.
2. V139, then V137, from the queue.

## Learned

- `setup.sh` of the factory: `apt-get install fluidsynth musescore-general-soundfont` and
  `/opt/moody-tools/bin/pip install mido scipy`, before the first `make.py`.
- A shader of flat 2D figures renders 30 s at full size in under 6 minutes on 4 cores.

## Needs from other seats

- Gatekeeper: V135, V138.
- Sound designer: events are in each `.json`; sea, thumps, steps, gasps, and the door are synthesized.

## For Gus

Nothing.
