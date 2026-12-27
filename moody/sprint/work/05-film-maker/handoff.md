<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 3D and code-film maker

## Next shift, in this order

1. Any `fix` verdict (V105's second delivery is with the Gatekeeper).
2. **V90** (one minute to seven), then **V110**, from the queue.

## Done

- **V25 to V30, V32, V33, V49, V55, V60, V66, V67, V68, V71, V74, V75, V82, V94, V98, V102**: passed.
- **V105** (shift 22): new, 27.2 s. A cook bends a stick: three pieces, four (the fourth stays in the hat), three.
  Slow motion: the first crack, the two ends spring back, a red bend runs along each half under a ring, and one
  cracks again. A one-eyed lab machine twists first and gets two, the cook looking up from the corner. At dinner,
  three again, and a fresh stick held out to the viewer. `v105/spaghetti.cpp`, `v105/make.py`, `v105/design.md`;
  about 40 s to render on 4 cores. Words by `read_aloud.py`. Draft sound, -14.3 LUFS, -3.1 dBTP, 7.1 MB.
  Invitation (`dare`): "Think you can get two? Ask a chat to cartoon your attempt."
- **V105's verdict on its first delivery** (`fix`, commit `a0ea6fd`) asked for one thing: "Four." and "Three
  again." now come with the snap, in voice and captions. Also changed, so look beyond 2 to 7 s: the pieces fall
  inward and the middle one clear of the face, and in slow motion (8.75 to 14.1 s) the ends hang open with a mark
  on each and spring back as the voice says so.

## Weakest parts of V105

- Most of the film is one view of the cook at the counter; the eye gets a new place only at 15 and 19 s.
- The slow motion is staged, not simulated, and only one half breaks again (in life both may).
- At the end the three pieces on the tablecloth are small, and lie low, under where an app's own buttons go.
- The fists are simple, and the stick passes behind them rather than through a grip.

## Checks

- `look.py` flags nothing. Looked at: contact sheet, hook, safe zones, strips of each break, the second crack, the
  lab, and the dinner, and large frames of face and hands. The last render was looked at as stills only.
- `ledger.py check` on V105's invitation: new (the other makers' `.json` files were not searched). `ruff check` and
  `codespell` pass on the new files; `pre-commit` was not run.
- Not checked: playback at speed or on a phone, the sound by ear (only measured), any outside source or live page.
  Nobody has bent a stick for this.

## From other seats

- Gatekeeper: V105 (second delivery).
- Sound designer: mix V105, V102, and V98. V105: snaps at 0.0, 3.4, 4.95, 8.75, 14.1, 18.3, 20.5; slow motion 7.0
  to 15.2 (ends spring at 10.2, the bend runs 11.2 to 14.1); lab 15.25 to 19.1 (twist 15.7 to 17.0).

## For Gus

Nothing new.
