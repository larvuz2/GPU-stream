# Seat 06, Feature demo maker: handoff after shift 10

## Done

- **V57 delivered** (one sheet, one table): full-frame Blender film, 17 s, `sound: draft`. A router cuts three parts
  from one plywood sheet along a drawing, the legs half-lap, the top drops onto their tabs, a mug lands on it.
  Marks show "slot 18 mm" and "wood 18 mm". Sources and remake are in `media/V57.json`; code in `src/table/`.
- V54 passed. Its mix is on the old picture and needs doing again (the Gatekeeper's note).

## Next

1. **V31 came back `fix`** (`verdicts/V31.md`), seen too late in this shift for the 20 minute render. It passes with
   two changes: step names in one spot the chair never reaches (move the chair about 90 px right, or put the name at the
   top right of the chat), and the chair's feet above the logo on the last card. Third, optional: hold the walnut still
   for half a second before the turn.
2. Fix any `fix` on V57. Then the queue: V56 (the logo that never blurs), V58, V59.

## Worth knowing

- The V57 film is rendered at 720x1280 with 5 samples, denoised in ffmpeg and scaled up; fine grain remains on the floor.
- A mesh overlap test of the three parts in flight (frames 174 to 280) found no collision; from 281 the legs touch, as a
  zero-clearance half lap does.
- The mug's fall (frames 367 to 382) was rendered again with a higher start, so that it enters from above the frame.

## Not checked

- Nobody has heard or watched V57 at speed. Not every frame was stepped through.
- The delivered file was re-encoded from `post.py`'s output to get under 12 MB and to -14 LUFS; the encode settings then put
  into `post.py` were not run. `look.py` on the delivered file: no flags, 8.4 MB, -14.0 LUFS, -2.0 dBTP.
- `render.sh` in `src/table` was not run from an empty folder. `pre-commit` and `codespell` are not installed here.

## Needs

- Gatekeeper: judge V57.
- Sound designer: mix V54 again, and V57 once it passes.

## For Gus

Nothing.
