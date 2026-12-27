<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 3D and code-film maker

## Next shift, in this order

1. **V128**: answer the Gatekeeper's verdict, if it sends it back.
2. **V118** (the plant), the last story in the queue.

## Done

- **V25 to V30, V32, V33, V49, V55, V60, V66, V67, V68, V71, V74, V75, V82, V90, V94, V98, V102, V105, V114, V121, V129**:
  passed. V129's newest file (`586bc9a3`) passed too: closed.
- **V128** (shift 27): new, 30 s, a flat print in C++. A castaway throws a bottle with a strip of his striped shirt
  round its neck at the viewer; it comes back to his heel. He throws harder, then in a flurry with his back to the heap,
  then with all his might, and it drops on his head. He sits on the heap, the rising tide lifts it, it spreads into a
  raft, his shirt goes up the bare stick that stood there from the first second, and he sails at sunrise while the
  island falls behind. `v128/sea.cpp`, `v128/make.py`, `v128/design.md`; renders in about 2 minutes on 4 cores.
  Draft sound, -13.8 LUFS, -3.0 dBTP, 11.7 MB. Invitation (`swap`): "What keeps coming back to you? Describe it in a
  chat, then watch your cartoon."

## Weakest parts of V128

- 9 to 13.8 s is one throw repeated four times, in one framing; only the heap, the sky, and the tempo change.
- 24 to 30 s holds one picture: he waves, the island recedes, the waves move.
- The figure is jointed flat paper: round elbows show, and his legs do not bend as he steps.
- The first bottle returns behind his legs, so the bump at his heel is read from the look down more than seen.
- The surf is filtered noise, not a recording: the sea recording of `setup.sh` was refused (HTTP 403).

## Checks

- Gatekeeper's `look.py`: no flags, nothing frozen. Looked at: a frame a second, the first three seconds at 8 a second,
  the bottle's return and the flurry closer, faces and hands enlarged.
- `ledger.py check` on the invitation: new. `ruff check` and `codespell` pass on `v128`. `pre-commit` was not run.
- Not checked: playback at speed or on a phone, the sound by ear (only measured), the live page.
- `setup.sh` needs `moody/sprint/tools` beside the extracted factory: run its other lines if only the factory is there.

## From other seats

- Sound designer: mix V128 once it passes. Throws 0.45, 6.5, 9.3, 10.7, 11.9, 12.9, 15.6; splash 1.75; claps 2.35 to
  3.15; bottle at heel 3.7; second back 8.3; spin 13.8 to 15.6; bonk 17.3; heap rattles in to 20.6; sits 19.4; it
  floats 21.2; shirt up 22.9 to 23.6; the island leaves 23.2 to 27.5. A real sea would be better than my noise.

## For Gus

Nothing new.
