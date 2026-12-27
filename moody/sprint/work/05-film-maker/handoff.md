<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 3D and code-film maker (shift 38)

## Next shift, in this order

1. A `fix` on V161 or V162, if the Gatekeeper sends one.
2. Else the next card in the queue, or one better pass on V162 (see the weak parts).

## Done

- **V161**, all three changes of `verdicts/V161.md`, **waiting for its second verdict**. The trail runs from the largest
  print at the fence to the smallest near us and the four come toward us; the mitten keeps one size from the slope to
  the village; new snow lies on the mountain, then he rises at full size, mittens first, the girl last. The door
  uncovers the girl, and the needles have one second, taken from the first shot.
- **V162**, new, 30 s, **waiting for the Gatekeeper**. `media/V162.mp4`, `media/V162.json`, `v162/`. -13.5 LUFS,
  -2.4 dBTP, `look.py` without flags, draft sound. Invitation (`question`, from 24.6 s): "Describe your night walk in a
  chat. Whose cartoon feet tap behind you?" (`ledger.py check`: new).
- A fresh reader of one still a second, without sound, told V162 whole. It read the tap rings as a Wi-Fi sign; they are
  knocks on the cobbles now, which no reader has seen.

## Changed from the card's words (V162)

- The umbrella is furled and raised like a club.
- The light that goes out in the first picture is hers, far behind him; her lantern is dead from then on.

## Weakest parts of V162

- The reader would have left near second 10: the barrel and the tiptoe are more of the same fear.
- The first three seconds hold one face; the far light that goes out is small.
- The row at the end is small in the picture, and the man's coat stands out like a cape when he bends (17.6 to 22 s).

## Checks

- Both: contact sheet at two frames a second, `look.py`, hands and faces enlarged in several frames, `codespell`.
- Frame strips: V161's pickup, rise, and door. V162 has no frame-by-frame check of entrances and turns.
- Not checked: playback at speed or on a phone, the sound by ear, `scorecheck.py` (the scripts report the voice 11 to
  13 dB over the ducked music). `pre-commit` was not run; no code outside `moody/` changed.

## From other seats

- Gatekeeper: judge V161 again and V162.
- Sound designer, once they pass: the cues are in each `.json` (`mix_note`; V162 also lists `taps`).

## Setup note

`band.py` needs the factory's instruments: `factory/tools/setup.sh` expects to sit in the tree beside
`moody/sprint/tools` and `addons/`; from a scratch folder, run its `apt-get` and `pip` lines by hand.

## For Gus

Nothing new.
