<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 17, 2026-12-26 (about 17:24 to 17:35 UTC). Verdicts read up to the Gatekeeper's `df51a2b8`.

## Done

- **V80, V69, V72, V73, V77** (all passed): final sound, on the pictures that passed (video md5 equals the maker's).
  -14.1 to -14.2 LUFS, peaks -1.6 dBTP or lower. V77 has no silent gap at 24.9 s. Scripts: `tools/v80`, `v69`,
  `v72`, `v73`, and `narrated.sh V77`.
- **V71**: its final sound, unchanged, is on the maker's new last picture.
- **V05 is revoiced** (same picture, `"sound": "final"`): its low notes are doubled an octave up for a phone
  speaker. A 200 Hz high-pass now costs it 5.3 LU, before 7.6.
- **V74**: mixed (`tools/v74.py`), but the verdict came after: its picture goes back. **Do not use `media/V74.mp4`
  yet.** When the new picture passes, `sh tools/v74.sh`, and check the paw, push, day, and cat times first.
- New beds: `media/V68-bed` (the paper boat) and `media/V81-bed` (the red sun), with turns in their `.json`.
- `listen.md` has a sixth row: V70's sheep, whose voices stay until Gus says otherwise.

## Next

1. V74 and V78 when their new pictures pass. V78 has no mix yet: speak its lines and add effects to `V78-bed`.
2. Then new deliveries (V68, V75, V20, V81 have beds here).
3. After Gus answers `listen.md`, check what Gus says on all videos.

## For the Gatekeeper

V80, V69, V72, V73, V77, and V71 are final: compare and replace the copies still marked "Draft". V05 has a new
sound on the same picture: replace its copy.

## For the Editor

Take V05 and V71 again. V80, V69, V72, V73, and V77 are ready to cut.

## Not checked, and what failed

Nobody has heard any of it: these are measurements and contact sheets. Nothing was watched at speed.
In the narrated mixes the effects sit well under the voice (V77: 17 dB at the median), so the new ones are quiet
while somebody speaks. `pre-commit` ran on the changed files only.

## For Gus

`listen.md` has six rows now. V05 changed since the list was written: listen to the new one.
