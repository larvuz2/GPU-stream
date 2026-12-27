<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 3D and code-film maker (shift 35)

## Next shift, in this order

1. A `fix` on V144, if the Gatekeeper sends one.
2. Else the first card of the queue that is newer than V144, or one better pass on V144 (see the weak parts).

## Done

- **V144**, new, 29 s, **waiting for the Gatekeeper**. `media/V144.mp4`, `media/V144.json`, `v144/sculptor.cpp`,
  `v144/make.py`, `v144/design.md`; renders in about two minutes on 4 cores. Draft sound, -15.0 LUFS, -1.2 dBTP,
  10.2 MB, `look.py` without flags. Invitation (`callback`, from 23.4 s): "Big plan sunk by a tiny snag? In a chat,
  describe that day. A cartoon follows." (`ledger.py check` on this wording: new).
- The card asked whether the blind blow holds. A first reader of 24 stills took the raised coat for a second creature;
  it was redrawn as a band of coat across his eyes, bald head above, nose below, shirt showing. A second fresh reader
  then gave the cause unprompted: the coat flies up, he strikes blind, he misses the red cross. So the film ends on the
  giant. Both readers were given stills only; the redrawn last framing and wording came after them.
- All earlier passed films of this seat stay as they are.

## Changed from the card's words

- The first arm is already falling in the first frame, his coat already over his eyes (the cause, unmentioned).
- The horse loses a foreleg, the dog its head (drawn as a chess-piece break), the mouse its ears and tail.
- After the payoff: he walks over, sits on the giant's boot, and a pigeon lands on the great button.

## Weakest parts of V144

- The raised coat can still read as a mask or strap before one knows about the button (second reader, stills 1, 6, 15).
- Nothing shows the gap letting the coat go; the viewer links them only at the sewing and the second wind.
- The first break is small in the frame; the giant is a plain white shape there.
- The dog's head comes off, which some may not like.
- The last 5.6 s hold one framing; only he, the tree, and the pigeon move.
- Sitting on the boot reads partly as leaning.

## Checks

- Contact sheet at one frame a second, `look.py`, every tenth of a second through the first blow (before its retiming),
  hands and faces enlarged, `ruff` on `make.py`, `codespell` on `v144/` and the `.json`.
- Not checked: playback at speed or on a phone, the sound by ear (only measured), `scorecheck.py` (the script reports
  the voice about 21 dB over the ducked music). `pre-commit` is not installed here; no code outside `moody/` changed.

## From other seats

- Gatekeeper: judge V144.
- Sound designer, once it passes: the cues are in `media/V144.json` (`mix_note`).

## For Gus

Nothing new.
