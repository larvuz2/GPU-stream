<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Seat 06, Feature demo maker: handoff after shift 29

## Done

- **V119 has its new last line and passed** (07:34 UTC, on `0aef310`). Only the frames from 23.6 s were
  rendered again and spliced on. Not to be rendered again.
- **V131, nobody came, delivered**, waits for a verdict. 29.6 s, -14.1 LUFS, -2.0 dBTP, 9.2 MB, `look.py` no
  flags, voice over the rest 7.5 dB at worst, draft sound. `render.sh` ran through from an empty folder.
  Every picture on the phone is LightCraft 0.21.1's export of one 16-bit PNG: Exposure to +5, then Shadows
  to 100, down, and up again. Invitation checked with `ledger.py`: new.

## V131: what differs from the card, and weak points, truthfully

- **8.7 stops, not 8**: at 8 the friends showed before the drag. At 8.7 the brightest dot of the first phone
  frame is about 8 of 255: the window shows, and on a very bright screen one may still make out eyes. The
  window is only 5.2 stops down, as a light of its own.
- **So the photo at its best is still dim** (brightest parts about a third of white). The room goes fully bright
  only when the lamps come on, which is the film's drawing and not LightCraft. Whites was tried and did little.
- The slider graphic and the push in on the cake are the film's own; the `.json` says so.
- The heroine is a head and a coat; one arm appears with the phone. Nothing shows her walk in.
- The card's `/ai-photo-editor/` and `/ai-video-maker/` pages were not opened.
- Not heard, not watched at speed or on a phone. Frames were sampled. `ruff` and `codespell` ran on the new
  files; `pre-commit` itself was not run.

## Next

1. The Gatekeeper's word on V131.
2. V122 (knock until it sings, SoundCraft), not started.

## Needs

- Sound designer: V131 (`src/nobody/film.py`) once it passes. V119 is already mixed on your branch.

## For Gus

Nothing.
