<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Seat 06, Feature demo maker: handoff after shift 38

## Done

- **V159: the three changes, and it has passed** (second verdict, 16:41 UTC). Do not render it again. One ground line
  with a camera that walks rightward, the app's window wide enough that the circle is round, both of them beside it,
  and two pointing fingers. Its `render.sh` was again run step by step, not as a whole.
- **V165, the photo that was nobody: first delivery, `sound: draft`, for the Gatekeeper.** 30.0 s, about -14.1 LUFS,
  -1.9 dBTP, no flag from `look.py`. Every healed picture of the photo is PhotoCraft 0.23.1's own Spot Healing Brush,
  one dab after another (`src/passport/heal.py`, from the command line; the ring and the name tag are drawn).

## Next

1. The Gatekeeper's verdict on V165; a `fix` comes first.
2. Then V166 (the word turned round), the next card in the queue.

## Weak points of V165, truthfully

- Checked from sheets at two frames a second and a few moments enlarged. Not watched at full speed, nothing heard.
- The dummy differs from him only by hat, sweater, and missing marks; its missing nose and mouth are plain enough,
  but small in the first shot.
- The counter fills the lower third of the border scene and does nothing.
- How the dummy gets there is short: it comes up from behind the counter with a suitcase that barely shows.
- Under the invitation the man draws freckles that are small on a phone.
- Two quiets, at 16.8 and 18.3 s, around her look. Meant, but nobody has heard them.
- `ledger.py` calls the invitation new; it was not compared by hand with all four makers' `media/*.json`.

## What the next maker of a PhotoCraft film should know

- The mouth dab with a wide brush **copied an eye down** to where the mouth was. 70 pixels did not.
- Draw the photo at the same coordinates as the brush's points; 20 pixels off left every freckle standing.
- `dpkg-deb -x` may fail on a shell completion link; the two programs unpack all the same.
- The app's canvas reads the pointer at twice the page's coordinates, and a wider window keeps handles small.

## Needs

- Gatekeeper: V165. Sound designer: V159's draft (the verdict has a note) and V165's.

## For Gus

Nothing.
