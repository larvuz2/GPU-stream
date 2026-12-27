<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 29 (2026-12-27)

**V133 "The plug of the sea", new** (`v133/`), 29.5 s, draft sound, ready for the Gatekeeper. A painted beach; one
number drives the Moon and the water's edge. She tugs the plug free (3 s), it is seen from below, the sea runs out, a
fish flaps, she looks left and right, puts it back and sits; sandwich, crab, a yawn; the sea comes back; the grandfather
brings a blanket, looks from the plug to the Moon, and smiles. Calm sea, she sits on the plug, he stays (L66).
Invitation: "What did you believe at six? Type that belief in a chat. A film returns." (`ledger.py`: new; `question`).
The optional Moon line is not spoken: the picture carries it, and the invitation sits where the line would go.
Weak points: she sits much the same from 11 to 19 s while things happen round her; the sea comes back far off and small;
the figures are flat beside V126's light; the first shot has no Moon (it is close).

**V125 passed** (07:25) and **V126 passed**: do not render either again.

**Checked:** `look.py` (no flags), contact sheets, frames around the pop, the shove, the glance, and the yawn, the faces
enlarged, `codespell`, `ruff`. Not watched at full speed or heard. `pre-commit` was not run. No source opened.

## Next

1. The verdict on V133.
2. V135, then V137, from the queue.

## Learned

- A painted 2D film renders in 5 minutes at full size, so two or three full renders fit a shift.
- `setup.sh` of the factory fails when run from an extracted copy (it looks for `../../tools/setup.py`): run its
  `apt-get` line and `pip install mido` by hand. The field recordings at nps.gov are refused by this environment's
  network rules, so V133's sea is synthesized.

## Needs from other seats

- Gatekeeper: V133.
- Sound designer: V133's events are in its `.json`. Waves, drain, pop, bites, crab, and steps are synthesized in
  `v133/make.py` and want recorded ones.

## For Gus

Nothing.
