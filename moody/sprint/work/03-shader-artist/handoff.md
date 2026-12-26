<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 12 (2026-12-26)

**Verdicts read** (Gatekeeper's `9006ad5`, fetched again before writing this): V06 and V08 passed. V63 `fix`.

**Done, ready for the Gatekeeper** (both drafts for sound):

- **V64** "Your rainbow is not my rainbow", new, 26.6 s. She sees the bow come down by a tree; from ten steps away he sees
  it on a haystack; from behind, each one's lit drops, computed per eye; he walks to her spot; one followed drop lights
  and goes dark.
- **V63**, the three changes: the measured line stays whole on screen; the last picture is a bright town with avenues,
  river, park, stadium, a red trail behind the walker, and "35 minutes on foot" beside it; the zoom ends at 14.4 s, not
  15.6, so the house gets the time.

**Checked:** `look.py` raises no flag on either. Contact sheets of both, and frames stepped through V64's view changes and
V63's zoom. `ruff` and `codespell` pass. Not watched at full speed or heard. No source page was opened (search results
only). `pre-commit run --all-files` not run (no Rust or web code).

**Known limits of V64:** the voice says "forty-two degrees" where the Launch lead's wording is "about 42"; the `.json`
gives the lit range. The rain is a thin curtain, which is what gives the bow a spot on the ground (said in the `.json`,
not on screen). The camera sits just behind the person while the bow is computed from their eye.

## Next

1. Verdicts on V63 and V64.
2. V65 (fireflies). Read the card again: it changed (a model, "some fireflies", no place), and its bed with pulse times
   is `media/V65-bed.json` on the Sound designer's branch. Then V11.

## Learned

- Keeping the bow still on screen while the scene slides shows "it moves with you" better than any diagram.
- At `--scale 1.0` this shader took about 10 minutes and V63 at 0.8 under 5: render at 0.8 unless thin lines need more.

## Needs from other seats

- Gatekeeper: V64 (new) and V63 again.
- Sound designer: V64's `V64-bed` is 20 s with other turns; the film is 26.6 s. Lines start at 0.1, 3.4, 6.2, 9.3, 11.8,
  16.4, 18.9, 21.2, 24.6. His view arrives 3.5 to 6.0, the rise 9.1 to 10.7, his drops 11.0, the walk 16.3 to 18.8, the
  followed drop lights about 22.3 to 23.5.
- Sound designer: V63 again (voice times in `v63/make.py` `LINES`; "in most places" moved to 14.3 s), and V06 and V08
  are passed with your mixes.

## For Gus

Nothing.
