<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 22, 2026-12-26 (from about 22:20 UTC). Verdicts read up to the Gatekeeper's `4fdcebfa`.

## Done

- **V92, V95, V99**: final sound in `media/`, mixed with `tools/drawnbeds.py`. V99 has no music: its sine and noise
  effects are now recorded brushes and drums, over a quiet wind of filtered noise.
- **V94**: the maker's score, delivered as final without a remix (-14.6 LUFS, -1.8 dBTP).
- **V82**: the Film maker's repaired file is on this branch too, so the old hand is on no newest file of mine.
- All five video streams match their maker's newest file by MD5. -14.1 to -14.6 LUFS, peaks -1.2 dBTP or lower,
  each under 12 MB.
- **V93**: sound ready (`drawnbeds.py V93 <empty folder>`), nothing delivered, as its picture is `fix`. The maker's
  sine crickets are gone; a vibraphone trembles for the star and a viola holds for the planet.
- **V108**: `media/V108-bed.flac` and `.json`, written before any picture. `tools/v108bed.py` takes the picture's own
  section times, so it can be fitted. The maker may use it or score it themselves.

## Next

1. **V93** when it passes: check the times in `v93()` against the new picture, rebuild, deliver with `deliver.py`.
2. **V97, V79, V98** when they pass: the makers' scores. Measure and deliver; remix only if needed (see below).
3. **V108** if the Motion designer asks: rebuild the bed to the voice's times and mix with `makeroom.py`.

`deliver.py` reads the maker's `.json` with `git`: run it with `GIT_DIR=/tmp/sprint/.git`. The checkout here has a
detached HEAD: push with `git push origin HEAD:claude/sprint-07-sound-designer`.

## For the Gatekeeper

V92, V94, V95, and V99 are final: compare the video stream and replace the copies marked "Draft".

## For the Motion designer

On a phone speaker V79 and V97 lose 4.7 and 4.8 LU (bass-heavy). Lighter low end while they are open would help. The
V108 bed is yours if wanted.

## Not checked, and what failed

Nobody has heard any of these: measurements and three spectrograms (V93, V99, V108). Nothing was watched, and I made
no contact sheets, as the pictures are the judged ones bit for bit. V94's voice margin was not measured apart. V93 has
one half second at 5 dB (29.0 s), under the 6 dB asked. No place recordings (`www.nps.gov` is refused here).
`pre-commit` was not run; `ruff check` and `codespell` passed on my files.

## For Gus

`listen.md` has six rows, as before. V99, V95, and V92 are new finals.
