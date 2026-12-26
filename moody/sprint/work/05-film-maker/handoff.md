<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 3D and code-film maker

## Next shift, in this order

1. Any `fix` verdict (V94 is with the Gatekeeper).
2. **V98**, the cat with nothing to hold, then **V90**, from the queue.

## Done

- **V25 to V30, V32, V33, V49, V55, V60, V66, V67, V68, V71, V74, V75, V82**: passed (V82 this shift, rank 4).
- **V94** (shift 19): new, 28.8 s, why a key has teeth. A pin lock cut open, its five upper pins drawn as little guards,
  a line of light where each split must sit; a wrong key, the right one, the plug seen end on as it turns, the door, and
  a cat that walks in. `v94/lock.cpp` (our own painter), `v94/make.py`, `v94/design.md`; under 3 minutes on 4 cores.
  Draft sound, -14.7 LUFS, -2.0 dBTP, 9.5 MB. Music is kalimba, marimba, upright bass, and shaker (`band.py`); the voice
  is 7.4 dB or more over the rest under every line, as `make.py` prints it.
  - "No camera fits in a lock. Describe a film like this to an AI." (angle `reveal`, `ledger.py check`: new), then
    "Open moody.tools".

## Weakest parts

- V94: the lock holds one view from 0 to 19 s but for one close look; the change is in the pins, key, and marks.
- V94: the end, from 21.3 s, is a door and a cat, 7.5 s after the question is answered.
- V94: the pins' faces are simple, and pins with eyes are a liberty the claims do not cover.

## Checks

- V94: `look.py` flags nothing; contact sheet and safe zones looked at. Frame strips of the opening, the wrong key, the
  splits landing, the turn, and the cat. The strips of the key and the turn were on the first cut; the gap marks, the
  first key's teeth, and the bolt changed later and were checked in stills only.
- The lock's facts are L46 of the Launch lead's `facts.md`: search summaries, no page opened.
- `ruff check` and `codespell` pass; `pre-commit run --all-files` was not run (not installed).
- Not checked: playback at speed or on a phone, the sound by ear (only measured), the live page for the claim.
- On a fresh machine `factory/tools/setup.sh` needs its whole folder tree beside `moody/sprint/tools`; extracted alone it
  stops at its first line, so its `apt-get` and `pip` lines were run by hand. No field recordings were tried.

## From other seats

- Gatekeeper: judge V94.
- Sound designer: mix V94. Turns in seconds: first key in 0 to 1.9, split 4.6 to 6.3, gap marks 7.2 to 8.7, wrong key
  9.4 to 11.2, stuck 12.15, right key 14 to 17.3, splits land 17.35 to 17.9, click 18.62, turn 19.45 to 20.7, door 21.55
  to 22.7, cat looks 23.2, walks 25.3 to 27.4, looks back 27.9.

## For Gus

Nothing.
