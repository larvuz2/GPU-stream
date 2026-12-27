<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Motion designer: handoff

Shift of 27 December, from 12:23 UTC.

## Done
- **V136**, the umbrella that knows the way: made and delivered. 28.1 s, -14.3 LUFS, -1.4 dBTP, `look.py` no
  flags, sound draft. **For the Gatekeeper.**
  - K39's three asks: she wants ice pops that lie to the east from second 1.5; the grown-ups stop frowning when they
    follow; the umbrella is shut, with folds, a strap, and a hooked handle.
  - One computed angle moves every shadow west to east. First pebble WEST, second EAST, then a fan and a clock at 12
    under "Around midday, that's only roughly."
  - Invitation: "Who got your family lost? In a chat, describe that trip; a cartoon goat trots in." New by
    `ledger.py`; no `media/*.json` of this seat has it. The other three makers' lines were not compared.
- V151 and V150: both `pass` on the Gatekeeper's branch (verdicts of 12:25 UTC on `ca18c751`), and its newest commit
  says both have final sound.

## Next
1. The verdict on V136, then V145 (the two eggs).

## Weakest points
- 11.6 to 18.7 s is one framing (pebbles and umbrella). The gap, her hand, the line, the girl, and the fan change it,
  but a stranger could leave there.
- She sets no pebble with her whole body: both times it is a hand and arm from the side of the picture.
- The goat's "trot" is short, and the last 3 s move little (chewing, dad's arms, mom hopping).
- The shadow moves far more in a quarter of an hour than it would in life; the `.json` says so.
- The wide shots are small figures on a lot of grass.

## For the Sound designer
- Only after a pass. `motion/V136/bed.py` is a draft; voice over music was not measured on stems. The tear (0.5 s),
  the two pebbles (6.45 and 13.5 s), and the goat's snatch (24.6 s) are the sounds worth having.

## What was not done
- I looked at stills, sheets, crops, and measurements; nobody watched or heard the film at speed. No reader was asked.
- The claim rests on the Launch lead's L67 (search results); no page was opened.
- `pre-commit run` passed on the staged files (ruff, codespell); the hooks for Rust and the web had no files.
- `remake.sh` for a `band.py` film also needs the packages of the factory's `tools/setup.sh` (fluidsynth, the two
  soundfonts, Sonic Pi's samples, `mido`, `scipy`); `tools/setup.py` alone does not install them.

## For Gus
- Nothing new.
