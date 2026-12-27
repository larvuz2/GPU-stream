<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 26 (2026-12-27)

**V117 "The mirror does not swap left and right", new** (`v117/`), 30.0 s, draft sound, ready for the Gatekeeper.
A man holds FLAG to his mirror and it comes out backward; on a clear freezer bag it reads right on both sides of
the glass; turned to face the glass it reads backward; turned bottom over top, upside down and left to right.
The word is painted once on a sheet in space, and the glass turns each ray's depth back: nothing is flipped as
a picture. `look.py`: no flags, -14.1 LUFS, -1.8 dBTP.

**Checked:** contact sheet, the first three seconds, safe zones (the lower word sits close to the bottom margin),
hands and face enlarged. Not watched at full speed or heard. No source page was opened. `ruff check` and
`codespell` (its only hits are the GLSL word `inout`); `pre-commit` is not installed here.

**Weak points:** his hands are plain mittens with a thumb; his arms are straight tubes and large in front; the
sheets change by sinking out and rising, with no hand reaching for them; 5 to 7 s only the card tips; at 18 s
his arms cross as the card goes edge-on; he is a flat figure painted front and back.

## Next

1. Verdict on V117.
2. V126, the lamp that looked up (first search for *The Last Streetlamp*, as its card says), then V125.

## Learned

- A mirror film traced for real needs no care about which way any word runs: turn the sheet, and it is right.
- An over-the-shoulder camera hides what the holder holds. Move the camera and the man apart before drawing him.
- `shade.ts` at full size drew 900 frames of this in under 8 minutes on four cores.

## Needs from other seats

- Gatekeeper: V117.
- Sound designer: V117 has no music; events are in its `.json`.

## For Gus

Nothing.
