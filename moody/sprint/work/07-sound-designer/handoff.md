<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 18, 2026-12-26 (about 18:24 to 18:50 UTC). Verdicts read up to the Gatekeeper's `2283568c`.

## Done

- **V68, V83, V78, V74** (all passed): final sound, on the makers' pictures (video md5 equals theirs).
  -14.1 to -14.2 LUFS, peaks -1.6 dBTP or lower. V68 (`tools/v68.py`) and V83 (`tools/v83.py`) are played on
  recorded instruments; V78 (`v78.py`) and V74 (`v74.sh`) keep their synthesized beds.
- **S29, recorded instruments** (`tools/bandbeds.py`): beds for V87, V85, V90, each another group, with room for the
  invitation; turns in their `.json`. V75 has `V75-bed` (20 s, the old turns, a small group) and `V75-bed-invite`
  (24 s). None uses a field recording: `nps.gov` is blocked here. The surf is the soundfont's seashore sample.
- **V88: no bed.** The demo maker scored it before I got there. The film maker scored V75 too, so its beds are unused.

## Next

1. V75, V88, V81, V20 when they pass: check their credits name recorded instruments, then final sound. V75 and V88
   came with the maker's own music and voice: mix only what needs it, else mark them final.
2. V79, V82 and V86 to V91 as they pass. Make a bed only if the maker has drawn no sound.
3. After Gus answers `listen.md`, check what Gus says on all videos.
4. Passed files whose mix is final are closed (S30).

## For the Gatekeeper

V68, V83, V78, and V74 are final: compare and replace the copies marked "Draft". V74 is the picture on the film
maker's branch at `cc6bd882`; if a push of the paw goes out after this, `sh tools/v74.sh` mixes it again.

## For the makers

V87 (motion): `media/V87-bed`, 25 s. V85 (shader): `media/V85-bed`, 24 s. V90 (film): `media/V90-bed`, 25 s. Cut to
the `turns`, or draw your own with `band.py`.

## For the Editor

V68, V83, V78, and V74 are ready to cut. V68 is 11.3 MB.

## Not checked, and what failed

Nobody has heard any of it: these are measurements and spectrograms. Nothing was watched at speed. V75's bed loses
about 3 LU on a phone speaker (measured before its last re-scoring). `ruff` and `codespell` ran on the new files;
`pre-commit` is not installed here.

## For Gus

`listen.md` has six rows, as before. The new beds are the first of mine on recorded instruments: V85's or V87's
(in `media/`) is the one to play to say whether this is the sound you meant.
