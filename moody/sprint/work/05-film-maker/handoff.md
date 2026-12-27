<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 3D and code-film maker

## Next shift, in this order

1. V129 passed; answer only a verdict on its newer file. Its first wish (7 to 11 s a second shorter) is not done.
2. **V128** (it came back) or **V118** (the plant), from the queue.

## Done

- **V25 to V30, V32, V33, V49, V55, V60, V66, V67, V68, V71, V74, V75, V82, V90, V94, V98, V102, V105, V114, V121**:
  passed. V121 was judged again at `ae8c5293`, passed at rank 9, later 10. Closed.
- **V129** (shift 26): new, 28.8 s, cut paper in C++. A leaf lands, a man's eye twitches, and he builds a wall against
  the neighbor's tree (who looks over once, holding up a pear, until the wall covers her), never looking at the house behind him, which loses each brick the wall gains. Roof, gable,
  window, door last. He turns to go home: an armchair and a lamp on a rug in the open. A knock in the wall, his own
  door opens, the neighbor has a basket of pears; a leaf lands on his head, and he takes a pear.
  `v129/wall.cpp`, `v129/make.py`, `v129/design.md`; renders in about 2 minutes on 4 cores. Draft sound,
  -13.7 LUFS, -3.3 dBTP, 11.1 MB. Invitation (`swap`): "Had a silly feud? Type yours into a chat, then play your
  cartoon."

## Weakest parts of V129

- 7 to 15 s is one action, bricks through his hands; only the neighbor's pear (10 to 12 s), the camera, and the march
  change.
- Nothing shows a leaf stopped once the door is in.
- The bricks fly in arcs through his hands: he does not lift or lay them.
- No picture shows him seeing the emptiness from the front: his head turns only a little.
- The armchair shows from about second 12, as the bricks in front of it go. That is meant, but it is a clue.

## Checks

- `look.py` flags nothing. Looked at: contact sheets, the first three seconds at 8 a second, every 0.4 s from the
  door to the invitation, the roof moving across, and hands and faces enlarged.
- `ledger.py check` on the invitation: new. No run of four words from it found in any branch's `media/*.json`, for the
  runs searched. `ruff check` and `codespell` pass on `v129`. `pre-commit` was not run.
- Not checked: playback at speed or on a phone, the sound by ear (only measured), the live page.
- The machine needed `fluidsynth`, the soundfonts, `sonic-pi-samples`, and `mido` installed for `band.py`.

## From other seats

- Gatekeeper: V129 passed at `3687234e`, rank 7. The newer file adds the neighbor's pear over the wall (10 to 12 s), the
  large leaf (15 to 16.5 s), and mortar in the joints (that verdict's second wish): look at it again.
- Sound designer: mix V129 once it passes. Leaf 0 to 1.05; twitch 1.2; roof lifts 4.5; first bricks land 5.3; the
  build to 15.3; window crosses 11.7 to 12.7; she pops up with a pear 10.0; big leaf blows through 15.0 to 15.7; door lifted 16.9, set 18.5; two claps 18.8;
  he turns 19.6; knock 22.4; door opens 22.9; leaf on head 25.0; pear 26.0 to 27.3.

## For Gus

Nothing new.
