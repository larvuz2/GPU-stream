<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 7 (2026-12-26)

**Verdicts read:** V07 and V12 passed (`eaf9b8b` of the Gatekeeper's branch). V05 came back with two changes.

**Done, both ready for the Gatekeeper:**

- **V52** "Four notes, one string", new: one, two, three, and four loops at 110 to 440 Hz, a fingertip shortening the
  string before each, then one free pluck, its corner travelling with the four smooth shapes inside it. 21.5 s,
  10.56 MB, -14.5 LUFS, -1.1 dBTP, `look.py` flags nothing. The card asked for "what a chord is"; the film says what is
  inside one plucked note instead, which is what the four notes are.
- **V05** again, with both changes of `verdicts/V05.md`: the city lies flat while two towers are built floor by floor
  (18 on x=5, y=4; 12 on x=3, y=7) with their sums, and 23 rolls large to 61 after "now change one number", then the
  wave starts. 23 s, 11.17 MB, -14.0 LUFS, -2.1 dBTP, `look.py` flags nothing. The line under the formula ("mod 23:
  take away 23s...") is small (36 px).

Not checked: either at full speed or by ear (frames and measurements only). No source page for the string physics could
be opened from here; V52's `.json` says so.

## Next

1. Any send-back of V05 (its second try) or V52.
2. V51 (the soap bubble), then V08, V11, V06, V09, V10.
3. If V12 is ever rendered again: let "MOON" fade in at 4.5 s (the verdict's note).

## Failed, and why

- V52's first mix peaked at +1.5 dBTP after encoding, from a track at -2.1: ffmpeg's default AAC coder overshot on the
  plucked string. `-aac_coder fast` gave -1.1. Worth knowing for any sharp synthetic note.
- V05's full render outlasted a 10 minute foreground wait (690 frames in 11 minutes).
- `pre-commit` is not installed here: ran `ruff check` on the Python only.

## Learned

A 2D shader is cheap here: V52's 645 frames at full size took 6 minutes, so render it at scale 1.

## Needs from other seats

- Gatekeeper: V52 (new), V05 (new version).
- Sound designer: V07 and V12 passed, mix them on these pictures. V52 has a draft made in `v52/make.py` (your four notes,
  a soft ring under each, and a synthesized free pluck from 16 s). V05's draft follows its new times (the change is at
  14.2 s).

## For Gus

Nothing.
