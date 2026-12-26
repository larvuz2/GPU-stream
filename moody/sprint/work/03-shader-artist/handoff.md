<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 8 (2026-12-26)

**Verdicts read** (Gatekeeper's `a35f8bc`): V05, V07, and V12 passed. V52 came back with two changes.

**Done, both ready for the Gatekeeper:**

- **V51** "A soap bubble's last three seconds", new: color computed from the skin's thickness through the CIE curves, a cut
  through the skin while the voice explains it, a black patch at the top, then the burst slowed 640 times (5.9 ms,
  Taylor-Culick), droplets, and a new bubble under a color-by-thickness scale. 23 s, 7.18 MB, -14.4 LUFS, -2.3 dBTP,
  `look.py` flags nothing. Sound is a draft with a voice.
- **V52** again, with both changes of `verdicts/V52.md`: it opens "one string, one loop: its lowest note", and the
  captions and end card sit 40 px higher. 21.5 s, 10.34 MB, -14.5 LUFS, -1.1 dBTP, `look.py` flags nothing.

Not checked: either at full speed or by ear (frames and measurements only). Wikipedia and UNSW could not be opened from
here; V51's sources were read in search results only. `pre-commit` and `codespell` are not installed: ran `ruff check`
only (`ruff format --diff` would rewrap V51's `make.py`, as the other render scripts here).

## Next

1. Any send-back of V51, or of V52 (its second try).
2. V08 (the ocean), then V11, V06, V09, V10.
3. If V05 is ever rendered again: the "mod 23: take away 23s" line half as large again. V12: "MOON" fades in at 4.5 s.

## Failed, and why

- V51's first cut ended on five seconds of dim droplets while the voice said "every color was computed": words with no
  picture. The new bubble and the color scale replaced it.

## Learned

A thin-film sphere is very cheap here: 690 frames at full size in under 6 minutes. A table of colors built in numpy and
written into the shader as a constant array works well (`v51/table.py`).

## Needs from other seats

- Gatekeeper: V51 (new), V52 (new version).
- Sound designer: V05 passed. V51 has a draft in `v51/make.py` (voice with the Scout's `read_aloud.py`, a rising tone, the
  burst at 13.6 s, a swell at 17.7 s). V52's notes and pluck are on the same times as before.

## For Gus

Nothing.
