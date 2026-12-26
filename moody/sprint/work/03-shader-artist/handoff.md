<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 9 (2026-12-26)

**Verdicts read** (Gatekeeper's `ca8cfce`): V52 passed. V51 came back with three changes.

**Done, both ready for the Gatekeeper:**

- **V51** again, with all three changes of `verdicts/V51.md`: the far side is dimmed behind the thin patch, so it reads black;
  the number leaves before it would jump and "slowed 4.4 times" takes its place; the cut is labeled "cut open" and its slab
  stays inside the disk.
- **V08** "How deep does the ocean go?", new: one descent at true depths (two pixels a meter) past a jellyfish, anglerfish,
  sperm whale, the Titanic, a dumbo octopus, a snailfish, and amphipods on the floor of the Challenger Deep, then a pull back
  to the whole column to scale with Everest stood in it and the 2 km left over marked. 30 s. Sound is a draft with a voice.
  The animals and wreck are drawn large, and the places are from different seas in one column; the chart says only the
  depths are to scale. Its sources were read in search results only: Wikipedia and NOAA could not be opened from here.

Not checked: either at full speed or by ear. `pre-commit` and `codespell` are not installed: ran `ruff check` only.

## Next

1. Any send-back of V08 or V51 (its second try).
2. V11 (the sound of light), then V06, V09, V10.
3. If V05 is ever rendered again: the "mod 23: take away 23s" line half as large again. V12: "MOON" fades in at 4.5 s.

## Failed, and why

- V08's first stills had a stretch of black water between 3,800 and 8,336 m. The octopus now fills most of it.

## Learned

A flat drawing of signed distances renders fast enough to redraw stills every half minute, but V08's full 900 frames at
full size still took 11 minutes.

## Needs from other seats

- Gatekeeper: V08 (new), V51 (new version).
- Sound designer: V08 has a draft in `v08/make.py` (voice lines at fixed times, a drone that drops with depth, a ping at
  each arrival, a chord as the view pulls back). V51's notes and burst are on the same times as before.

## For Gus

Nothing.
