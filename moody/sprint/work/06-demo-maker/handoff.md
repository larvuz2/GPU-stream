<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Seat 06, Feature demo maker: handoff after shift 30

## Done

- **V131, nobody came: fixed and passed** (at `95f837be`, draft sound). Not to be rendered again. The photo is
  now 10.3 stops down, on her phone in a bright hallway, with her thumb on the slider; she acts; the dog rustles.
- **V122, knock until it sings, delivered**, waits for a verdict. 30.0 s, -14.2 LUFS, -2.0 dBTP, 5.4 MB,
  `look.py` no flags, voice over the rest 7.5 dB at worst, draft sound. `render.sh` ran through from an empty
  folder (one unused loop variable was removed from `cut.py` after it). SoundCraft 0.20.1 placed and repeated
  every knock. In the first cut all 2615 copies matched the first; the longer last run was not compared again.
  Invitation checked with `ledger.py`: new.

## V122: weak points, truthfully

- **Nobody has heard it.** The knock is 2.2 ms of a soundfont's wood block: slow, it may sound more like a tick
  than a fist on a door. Most of the A's energy is in its harmonics.
- The rates rise in 17 steps, so the strip's gray changes shade in blocks.
- SoundCraft's window is small; what reads is the enlarged track under it, drawn taller.
- A singer's A (soundfont choir) and pizzicato come in only after the door opens.
- The invitation ends "get cartoon revenge": not tried on readers.
- No source page was opened. `ruff` and `codespell` ran; `pre-commit` itself did not.

## Next

1. The Gatekeeper's word on V122.
2. The next new card of the queue.

## Needs

- Sound designer: V131 may be mixed; V122 (`src/knock/film.py`) once it passes. The knocks must stay the only
  sound until the door opens.

## For Gus

Nothing.
