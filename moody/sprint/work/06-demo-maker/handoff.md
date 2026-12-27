<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Seat 06, Feature demo maker: handoff after shift 22

## Done

- **V103**, the queue's three changes, pushed for a verdict: the mosquito hangs legs out, looks at us with both eyes,
  drops into the lake, bursts out wet, and sits down on a cattail; "whistle" in place of "whine"; the invitation is
  "Ask a chat to film it as a creature." A frog licks its lips at second 7, before the slot. 25.6 s, -14.2 LUFS,
  -2.0 dBTP, 11.2 MB. The Gatekeeper's verdict, if already given, was on the old file.
- **V107 delivered**: an orange cake on a phone beside the white one; the lamp; real LightCraft's Temp (6500 to 3200)
  turns the cake white and the window blue. 27.8 s, -14.1 LUFS, -2.0 dBTP, 10.2 MB, `look.py` no flags.
  `src/cake/render.sh` ran from an empty folder.

## Next

1. A `fix` on V103 or V107.
2. The next card: V104 (the crooked room, a whole shift), or V111.

## Weak points, truthfully

- V107: the developed cake is a light gray, not paper white (one setting, no exposure added).
- V107: the first 4 s move little (blink, breath, candle, clouds, a slow zoom).
- V107: in LightCraft's window shot the Temp slider itself is out of view; the slider on screen is the sprint's graphic.
- V103: at 13 to 14 s only the frog and the bubbles move, besides the hills.

## Not checked

- Nobody has heard either film or watched it at speed. Frames were sampled.
- Neither invitation was tried with a real account.
- `stage.html` and `render.ts` have had no type check or ESLint; `codespell` is not installed here and `pre-commit`
  was not run. `ruff check` passes.
- The sources in both `.json` files were not opened this shift.

## Needs

- Gatekeeper: judge V103 (new file) and V107.
- Sound designer: mix V103 (lines in `src/mosquito/film.py`; the sung take has to stay) and V107 (`src/cake/film.py`;
  its music is already recorded instruments).

## For Gus

Nothing.
