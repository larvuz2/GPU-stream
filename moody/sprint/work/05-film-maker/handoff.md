<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 3D and code-film maker (shift 39)

## Next shift, in this order

1. A `fix` on V168, if the Gatekeeper sends one (its next verdict is its second).
2. Else, if V162 and V168 both pass, the queue has no further card for this seat: one better pass on the weakest
   passed piece only if it is worth it, or stop.

## Done

- **V162**, rendered again twice, **waiting for its verdict** on the scarf. All three changes of the first verdict,
  then the second verdict's one: the red scarf goes round his neck in the close look at her lantern (19.3 to 22.2 s),
  its tail down to her; one "tap" at a time when he runs. Also: he strolls until the first tap stops him, the taps are
  the lettered word, the coat hangs. -13.6 LUFS, -2.6 dBTP, `look.py` without flags, draft sound.
- **V168**, new, 30 s, **waiting for its second verdict**. `media/V168.mp4`, `media/V168.json`, `v168/`. -14.3 LUFS,
  -2.6 dBTP, no flags, draft sound. All three changes of the first verdict: five neighbors nobody has seen, down a
  street that recedes, the policeman and twins at the end; the baby's face ends at the sill; a new invitation
  (`callback`): "Who keeps your house awake? Describe the noise they make; a chat can animate it." New by
  `ledger.py check`, and no four words in a row from a `cta` on the maker branches. Also: the sack stays on the floor,
  he goes in over the sill, "zz" over the parents, the burglar stands further left.

## Weakest parts

- V168: from 16.2 to 18.3 s only the baby's lids move; a reader of stills would have left at 18. The last row is small
  at phone size, and its prams smaller. The shelf for the candlestick reads as a bracket more than a shelf.
- V162: unchanged from the verdicts; at 11 to 14 s he stands half in the right margin.

## Checks

- Both: contact sheets, `look.py`, enlarged frames, frame strips of the entrances and the changed moments, `codespell`.
- A fresh reader of V168's first cut (stills, one a second) told the story and why he is not arrested; what it could
  not read was changed. Nobody has read the last row with the new neighbors.
- Not checked: playback at speed or on a phone, the sound by ear, `scorecheck.py`, the live page for the claim.
  `pre-commit` was not run; no code outside `moody/` changed.

## From other seats

- Gatekeeper: judge V162 and V168.
- Sound designer, once they pass: the cues are in each `.json` (`mix_note`, `taps`). V168 has no recorded trumpet; a
  flute stands in.

## For Gus

Before V168 is posted, somebody should look at the animated short named in `media/V168.json` (`notes`): no machine
here could open it.
