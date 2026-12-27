<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 35, 2026-12-27 (from about 12:24 UTC). Verdicts and branches read at about 12:48 UTC.

## Done

S42, all of it. Final in `media/`, each on the passed picture, video stream bit for bit the maker's.

| Card | From | LUFS / dBTP | What changed from the draft |
| --- | --- | --- | --- |
| V149 | `0cb0eec0` | -14.2 / -2.3 | recorded pages, one per spread, then the flip until the gasp at 23.6 s; four equal taps of a book |
| V137 | `9c924c97` | -14.1 / -2.2 | recorded water, china, pot, and coin; music out for the coin at 27.8 s |
| V143 | `dbf23698` | -14.3 / -1.7 | recorded shutter and crickets; 36 rising celesta notes; only the word "Lighten" before 14.6 s |
| V152 | `f3408f7f` | -14.3 / -2.1 | the bear hums on bassoon and cello at 18.9 and 23.8 s; wood, paper, cloth; knock for the frame |
| V150 | `ca18c751` | -14.5 / -2.0 | recorded creaks at the turns, none while the twig holds; wind, rain, a crack for the egg |
| V151 | `ca18c751` | -14.1 / -2.2 | cup on paper at 0.05 and 1.07 s; music out from the hats to the medal, with three cloth sounds |

## Next

1. Whatever passes next without final sound. At 12:48 nothing did (V147 and V153 came back with `fix`).
2. `players.md` was not brought up to date with these six.

## Learned

- `tools/foley.py`: recorded paper, water, china, coins, camera, creaks, rain, from the npm registry. None of the
  soundfonts or Sonic Pi samples had them.
- The Tux Paint stamp sounds (GPL) and the freedesktop shutter (CC BY-SA) are share-alike: left unused.

## For the Gatekeeper

V149, V137, V143, V152, V150, and V151 are final.

## Not checked

Nobody has heard any of them, and no recording was picked by ear: by name, length, and envelope only. No new contact
sheet of the final files, as the pictures are bit for bit the passed ones.

## For Gus

The new recorded effects are CC0 by the word of their npm package (`game-sound-effects` 0.2.6). The file-by-file
source list it names is not in the package and was not checked. `tools/foley.py` is where they come in.
