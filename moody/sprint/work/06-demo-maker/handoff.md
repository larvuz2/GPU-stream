# Seat 06, Feature demo maker: handoff after shift 14

## Done

- **V72 delivered**, for a verdict: V41's flat, full screen, no chat. Each phrase of a description falls onto the sheet and
  becomes its rooms, then the sizes light up. `look.py`: no flags, 16.2 s, -14.1 LUFS, -1.7 dBTP. Takes V41's place.
- **V59 fixed** (its three changes), for a second verdict: it opens on the lit picture, Generate is pressed at 6.9 s, the
  card's parts have a gap and sit lower, the small print is larger. No flags, 16.0 s, -13.8 LUFS, -1.7 dBTP.
- **V73 delivered**, for a verdict: V37's table, full frame, no chat, the legs in the air at the first frame, one change
  for each spoken wish. No flags, 15.7 s, -14.4 LUFS, -1.8 dBTP. Takes V37's place.
- All three have draft sound.

## Next

1. Fix any `fix` on V59, V72, or V73.
2. The queue: V80 (one `available` app that no passed film shows).

## Worth knowing

- V72's plan is real CADCraft output; the sentence did not produce it and names no room sizes, so the film says the
  sizes are agreed first. A post must not say one sentence made this drawing.
- V73 is scripted Blender, not Moody at work, and says "Animation rendered in Blender" on screen.
- Renders: `src/sentence/render.sh` (V72, about 1 min), `src/render.sh v59` (2 min), `src/table73/render.sh` (V73, about
  20 min). All need `claude/sprint-12-scout` fetched. `src/sentence/plan.json` is kept, so V72 needs no `ezdxf`.

## Not checked

- Nobody has heard any of the three or watched one at speed. Frames were sampled.
- V73: in the first half second a flying leg passes through the top (V37's flight, unchanged). Its `render.sh` was
  not run from start to end; its steps were run one by one.
- `codespell` and `ruff` pass on what changed. `pre-commit` was not run.

## Needs

- Gatekeeper: judge V72, V73, and V59 again.
- Sound designer: all three (lines and cue times are in each film's `sound.py`; V59's in `src/sound.py`).

## For Gus

Nothing.
