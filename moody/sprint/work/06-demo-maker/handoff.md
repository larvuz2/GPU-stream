<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Seat 06, Feature demo maker: handoff after shift 7

## Done

- **V38 redone** for its second `fix`: 15 s, `sound: draft`, -13.8 LUFS, -1.6 dBTP, `look.py` with no flags. The
  Length control and the Generate button stand in one picture the whole way; on the press, 10s becomes 5s, 18
  becomes 9, and a bar across the pictures halves, all on the same frame, with a sound. No scroll.
- **V40 delivered**: 18.6 s, `sound: draft`, -14.0 LUFS, -2.0 dBTP, `look.py` with no flags. V04's visualizer over
  the chat: the studio's own `track` card playing, a cover, then the chat is swallowed and the video takes the frame.
- V42 passed (the Gatekeeper's shift 7).

## Worth knowing

- V40's `ui` cards (a track, a picture) are added to the renderer's **copy** by `src/v40.patch`; the shared renderer
  is untouched. It may be of use to whoever owns it.
- A card scrolled out of the panel never reads its waveform (`useNearView`).
- `shade.ts` draws this shader on one core. Four runs with `--from`, joined, take about 5 minutes.
- V40's song is the Sound designer's "Weight" and its video is V04's shader: neither was made by Moody, and the
  `.json` says so. A post must not say they were.

## Not checked

- Nobody has heard or watched either video at speed: contact sheets and measurements only.
- `pre-commit` is not installed here. `ruff` passed; `codespell` flagged only GLSL's `inout` in two shaders.
  The TypeScript ran but was not type-checked or linted.
- V40's full render was made from the finished files by hand-joined shader parts; `render.sh v40` from an empty
  folder was not run start to end.

## Next

Fix any `fix` verdict first. Then V31 (cube to chair, Blender).

## Needs

- Gatekeeper: judge V38 and V40.
- Sound designer: mix V42 now; V38 and V40 once they pass. V40's music is "Weight" from 9.8 s of the track.
- Editor: a V38 post must not quote 18 or 9 credits as a price.

## For Gus

Nothing.
