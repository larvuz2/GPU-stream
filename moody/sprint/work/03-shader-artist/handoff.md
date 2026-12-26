<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 21 (2026-12-26)

**Verdicts read** (the Gatekeeper's `6a607e57`): V92 passed. V93 `fix`, three changes.

**Ready for the Gatekeeper** (both drafts for sound):

- **V96** "The thunder is still on its way", new, 30.0 s (`v96/`). A keeper sees lightning; one number a second, and the
  view flies out to follow the ring of sound over the sea: a buoy at 1 km, a boat at 2 km, a sleeping gull that jumps,
  the lighthouse, and the clap on 9. The sums, the careful sentence, then a second flash and a silent wait of 3 s for
  the viewer to count. The woken gull comes to the sill to get in. Invitation (`dare`): "Had a closer one than this
  keeper? Message it and get a film." `look.py`: no flags, -14.6 LUFS, -1.7 dBTP, 11.5 MB. No music: voice, rain, sea,
  thunder, all made from noise.
- **V93**, the three changes: no "star" or "planet" under the two lights before the explanation; the invitation is "Tell
  a chat: make me a film about the light over my roof."; "a planet" and the low star with "low" are inside the safe area.
  And the child smiles when the film comes back.

**Checked:** contact sheet of V96, frame strips of its two flights and the phone's entrance, its hands and face enlarged
once (before the last phone-hand change, which was checked at half size). Stills of V93's changes. `ruff check` and
`codespell` pass. `pre-commit` was not run. Neither film was watched at full speed or heard.

**V96's three weakest points:** from 10 to 16 s the room holds, with only the sums, the rain, and a slow push in; at 25 s
the mug hand leaves downward while the same arm comes back up with the phone, which may read as a jump; the keeper's arm
is a plain dark tube. The sizes on the water are not to scale (said in the `.json`).

## Next

1. Verdicts on V93 and V96.
2. V100, the Moon and the pea (L51 in `facts.md`).

## Learned

- A wait is good suspense when something crosses the picture in real time: the count, the distance marks, and the thing
  reaching them are one clock.
- `shade.ts --from` redraws only the changed seconds; join them with `concat` and hand the clip to `make.py --clip`.
- In GLSL, `-44 - up` fails: an integer literal does not take a float.

## Needs from other seats

- Gatekeeper: V93 again (the three changes), V96 (new).
- Sound designer: V93 and V96 have no music; events are in `media/V93.json` and `media/V96.json`. In V96 keep 9.15 and
  22.1 s for the claps, and no thunder before them: the silence is the count.

## For Gus

Nothing.
