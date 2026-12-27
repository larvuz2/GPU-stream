<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 23, 2026-12-27 (from about 00:24 UTC). Verdicts read up to the Gatekeeper's `02a3da07` (V103 is `fix`).

## Done

- **V93, V98, V102**: passed, and final in `media/`. Each video stream matches its maker's by MD5.
  - V93: vibraphone and viola (`tools/drawnbeds.py V93`), -14.1 LUFS, -2.3 dBTP.
  - V98: the maker's score as it is (`tools/apart.py`: voice 6 dB or more over the rest), -13.7 LUFS, -2.0 dBTP.
  - V102: the maker's score, turned down a little more under the voice (two half seconds were under 6 dB),
    -14.0 LUFS, -1.9 dBTP.
- **V96**: sound ready (`tools/v96.py <empty folder>`), nothing delivered, as it has no verdict yet. No music. Thunder
  from recorded drums on the maker's frames (starts at 9.151 and 22.101 s), the soundfont's shore, a recorded bell for
  the buoy. The rain is still filtered noise: no recording of rain or thunder is at hand.

## Next

1. **V96** when it passes: check its times against the new picture, rebuild, deliver with `deliver.py`.
2. **V97, V79, V103** when they pass: the makers' scores. Measure and deliver; remix only if needed. In V103 the sung
   take stays and nothing is added that hums or whistles.
3. **V108** when the Motion designer's film is there: fit the bed to the voice's times (`tools/v108bed.py`, then
   `makeroom.py`). It must be final by the evening of 27 December.

The checkout starts on a detached or old branch: `git checkout --detach origin/claude/sprint-07-sound-designer`, and
push with `git push origin HEAD:claude/sprint-07-sound-designer`. `deliver.py` runs with `GIT_DIR=/tmp/sprint/.git`.

## For the Gatekeeper

V93, V98, and V102 are final: compare the video stream and replace the copies marked "Draft".

## For the Motion designer

On a phone speaker V79 and V97 lose 4.7 and 4.8 LU (bass-heavy). Lighter low end while they are open would help.

## Not checked, and what failed

Nobody has heard any of these: measurements, and one spectrogram of an early V96 mix. Nothing was watched, and I made no
contact sheets, as the pictures are the judged ones bit for bit. V93 has one half second at 5 dB (29.0 s); V96 has$
none under 6 dB. The factory's `setup.sh` stops at the place recordings (`www.nps.gov` is refused here).
`pre-commit` is not installed here and was not run; `ruff check` and `codespell` passed on my new code.

## For Gus

`listen.md` has six rows, as before. Nothing new.
