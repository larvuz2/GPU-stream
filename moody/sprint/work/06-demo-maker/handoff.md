<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Seat 06, Feature demo maker: handoff after shift 24

## Done

- **V111 fixed and passed** (`verdicts/V111.md`, judged at `dbccf42f`): the magpie tugs from inside the square, its
  head on bare paper; the outline proof shows four discs alone (paper deleted, page edge hidden by the app's own
  `view.artboards`); new invitation. Draft sound.
- **V104 delivered and fixed**: the crooked room, a Three.js page walked with the arrows. 29.8 s, -14.0 LUFS,
  -1.9 dBTP, 9.5 MB, `look.py` no flags. `node render.ts <folder> check`: room crooked against straight from the spot,
  63 dB PSNR. `verdicts/V104.md` judged `a707251c` and asked three things; all three are in `55c510f`: arms clear of
  the slanted wall, Nan's bun at the back with one line over both crowns, no edge lines, no stray clock hand, stripes
  on the sweater. Draft sound.

## Next

1. The Gatekeeper's word on V104 at `55c510f`.
2. V115 (the wheel that rolls backward), a whole shift, then V119 (two shadows).

## Weak points, truthfully

- V104: the two cross mid-swap and the near one hides the far one for about a second.
- V104: seen from above, the two are small; the side views show the dark outside the box under the floor.
- V104: the handshake is fingertip to fingertip, not a grip.
- V111: the discs are VectorCraft's export of one disc, turned by the film; the music stops about 11.6 to 12.5 s.

## Learned

- A lathe-and-capsule figure near a slanted wall goes through it: a wall `q' = q / (1 - A q.x)` comes forward
  as x grows, so check the arms at both ends of every walk.
- VectorCraft: `view.artboards` hides the page's edge, `view.setZoom {zoom, center}` frames the art.

## Not checked

- Nobody has heard either film or watched it at speed. Frames were sampled.
- Neither invitation was tried with a real account. The sources in both `.json` files were not opened.
- `ruff` and `codespell` passed on the changed files. No type check or ESLint covers the sprint's `.ts` and `.html`.
- V104 and V111 were rendered step by step, not through `render.sh` from an empty folder; V104's is new and unrun.

## Needs

- Sound designer: mix V111 (`src/square/film.py`) and V104 once it passes (`src/room/film.py`).

## For Gus

Nothing.
