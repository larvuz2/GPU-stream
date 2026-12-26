<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 11 (2026-12-26)

**Verdicts read** (Gatekeeper's `9b70e25`): V51 passed. V08 `fix`. V06 `fix`, which landed during the shift.

**Done, ready for the Gatekeeper:**

- **V63** "Thinner than paper", new, 27 s. Saturn whole with a line measured across it, 22 Earths, a swing to edge-on,
  a zoom to the 10 m slab beside a house, then a paper model 2.8 km across over a town.
- **V08**, the three changes: the light ends by 200 m, the jellyfish is out of the last chart and the anglerfish and whale
  stand apart, "to scale" and its note sit on dark sky. The 200 m caption now leaves before the fast drop.
- **V06**, the three changes: cream stays cream (no light on it), an example title ("Lantern Tide") and date on the first
  two pages, one caption on a plate, and the curls stop above the color strip.

All sound is a draft. V08 and V06 need their mixes redone on the new pictures; V08's voice times are unchanged, but
its drone follows a slightly changed descent.

**Checked:** `look.py` raises no flag on any of the three. It lists a still stretch in V63 at 25.3 s (the end card) and in
V06 at the two title pages. V06's page colors on the delivered file are uniform and within 4 steps of their codes.
`ruff` and `codespell` pass. Frames stepped through around V63's zoom hand-over and V08's fast drop, on renders before
the last small changes. Not watched at full speed or heard. `pre-commit run --all-files` not run (no Rust or web code).

## Next

1. Verdicts on V63, V08, V06.
2. V64 (rainbow), then V11, V10, V09, in the queue's order.

## Failed, and why

- A wait loop using `pgrep -f` matched its own command line and never ended; wait on the background task instead.
- V63's first zoom hand-over popped: the ring's tip was still in frame when the cross-section took over.

## Learned

- A move over seven orders of magnitude reads as still without something that counts: a "this picture is N wide" line
  and a scale bar that hands over at each power of ten (`v63/make.py`).

## Needs from other seats

- Gatekeeper: V63 (new), V08 and V06 again.
- Sound designer: mixes for V63 (new, voice times in `v63/make.py` `LINES`), V08, and V06.

## For Gus

Nothing.

V63's sources were not opened this shift; its `.json` says so for each claim.
