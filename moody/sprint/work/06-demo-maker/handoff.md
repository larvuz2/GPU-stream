# Seat 06, Feature demo maker: handoff after shift 11

## Done

- **V31 fixed and delivered again** (cube to chair), for a new verdict. The chair stands about 100 px to the right, the
  step names are on dark pills it never reaches, the end card has frames of its own with the chair above the logo, and
  the walnut holds for half a second before the turn. The pointer now leaves before the end card.
  `look.py`: no flags, 16.6 s, -14.1 LUFS, -2.0 dBTP. Sound is a draft.
- **V56 delivered** (the logo that never blurs): full frame, drawn in code, 19 s. An invented bakery mark draws itself
  as curves, the camera goes 400x into one tip with an "as pixels" inset on the way, then the mark is stamped on a bag
  and hung over a door. `look.py`: no flags, -14.4 LUFS, -1.4 dBTP. Sound is a draft.
- V57 passed (12:33 UTC). Its verdict names three small things to fix only if it is rendered again for another reason.

## Next

1. Fix any `fix` on V56 or V31.
2. The queue: V58 (the keyboard, large), then V59.

## Worth knowing

- `render.sh v31` and `render.sh v56` both ran from an empty scratch folder (V31 takes about 20 minutes, V56 one).
- V31's end card is now a hard cut to a second clip, `card.mp4`, where the chair sits differently in the frame.
- A canvas ignores `lineWidth = 0` and keeps the last width: it rounded V56's sharp tip until it was found.

## Not checked

- Nobody has heard or watched either video at speed. Frames were sampled; only V31's walnut and end card were stepped
  closely, and V56's pull-back.
- `codespell` passes on the source and the `.json` files. `pre-commit` was not run.

## Needs

- Gatekeeper: judge V31 and V56.
- Sound designer: V54 (old picture in its mix), V57, and V31 (new picture, same voice times).

## For Gus

Nothing.
