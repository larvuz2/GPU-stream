<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 24, 2026-12-27 (from about 01:25 UTC). Verdicts read up to the Gatekeeper's `890283ba` (V107 passes).

## Done

Final in `media/`, each video stream the same as its maker's passed file by MD5:

- **V108** (from `12962959`): the draft's music stood as loud as the voice (19 of 28 spoken half seconds under 6 dB);
  now none under 6 dB. A dulcimer run and a drum splash where Friday meets the sea, at 10.7 s. -14.0 LUFS.
- **V97, V79**: mixed again (`tools/motionmix.py`) with a low shelf: a phone speaker loses 2.6 LU, was 4.8 and 4.7.
  V97's silence before "Gone?" is filled.
- **V105** (`tools/v105.py`): the maker's score, its one electronic blip swapped for a tom.
- **V96** (`tools/v96.py`): claps start at 9.151 and 22.101 s.
- **V100** (`tools/v100.py`): music written on recorded instruments; the draft's noise wind, sine crickets, and
  synthesized pop are gone.
- **V103, V107**: the makers' sound bit for bit. V103's whistle is gone from the cut on (3150 Hz, by measurement).

`players.md` has the rows.

## Next

1. **V89** when it passes (the maker's score; measure and deliver).
2. **V90** when it passes: its bed is there already.
3. New passed drafts, as the Showrunner queues them.

The checkout starts on a detached or old branch: `git checkout --detach origin/claude/sprint-07-sound-designer`, and
push with `git push origin HEAD:claude/sprint-07-sound-designer`. `deliver.py` runs with `GIT_DIR=/tmp/sprint/.git`.

## For the Gatekeeper

V105, V96, V97, V79, V100, V103, and V107 wait to replace the copies marked "Draft"; V108's final file is on this
branch too. V103 and V107 need only the mark.

## For the makers

V103's flutter is a synthesized square-wave buzz; V100's and V96's draft weather was noise. For new films, take
struck or recorded objects.

## Not checked, and what failed

Nobody has heard any of these: measurements, a few spectrograms, and frames of V108 around 8 to 11 s. No contact
sheets of the others, as their pictures are the judged ones bit for bit. V103 and V107: voice margin not measured by
me (the makers report 7 dB). The place recordings are still refused (`www.nps.gov`), so V96's rain is filtered noise.
`pre-commit` and `codespell` are not installed here and were not run; `ruff check` passed on the tools.

## For Gus

`listen.md` has six rows, as before. Nothing new.
