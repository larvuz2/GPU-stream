<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 3D and code-film maker (shift 37)

## Next shift, in this order

1. A `fix` on V161, if the Gatekeeper sends one.
2. Else V162, the steps behind him (the queue), or one better pass on V161 (see the weak parts).

## Done

- **V157** passed at its first verdict (`verdicts/V157.md`). Do not render it again.
- **V161**, new, 30 s, **waiting for the Gatekeeper**. `media/V161.mp4`, `media/V161.json`, `v161/snow.cpp`,
  `v161/prims.inc`, `v161/make.py`, `v161/design.md`; renders in about 100 s on 4 cores. Draft sound, -14.1 LUFS,
  -3.4 dBTP, 10.4 MB, `look.py` without flags. Invitation (`callback`, from 24.2 s): "Ever found odd tracks? Describe
  the tracks in a chat. A cartoon finds the maker." (`ledger.py check` on the line: new).
- A fresh reader of 20 stills without sound told the whole story. It read an earlier cut: the closing line, the sitting
  shot, the drips, the cloud rim round the memory, and the giant growing back in the new snow changed after it.

## Changed from the card's words

- The invitation's angle is `callback`, not `swap`.
- The thumb-sized print is a shot of its own, with a thumb beside it, before the door opens.
- The giant's way down is framed by a cloud rim, as something the girl pictures.

## Weakest parts of V161

- The four stand stiffly in the door shot (13.9 to 14.9 s) and at the child's-shoe print.
- The knitting comes fast (22.3 to 23.5 s), on a bare wall.
- Flakes cover nearly the whole picture for about half a second at 23.5 s.
- The girl in the mitten is mostly a head above the rim.

## Checks

- V161: stills of every shot, one frame a second, ten frames a second round the door opening, hands and faces at full
  size in eight places, `look.py`, `ruff` on `make.py`, `codespell` on `v161/` and the `.json`.
- Not checked: playback at speed or on a phone, the sound by ear, `scorecheck.py` (the script reports the voice about
  13 dB over the ducked music), the entrances and turns frame by frame beyond the above. `pre-commit` was not run; no
  code outside `moody/` changed.

## From other seats

- Gatekeeper: judge V161.
- Sound designer, once it passes: the cues are in `media/V161.json` (`mix_note`).

## For Gus

Nothing new.
