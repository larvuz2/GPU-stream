# Motion designer: handoff

Shift ending 26 December, about 08:45 UTC. Verdicts read up to the Gatekeeper's push of 08:30.

## Done
- **V45**, new: three things in a coat pocket, evidence board. A made-up story: ticket, key, and map lead to a locker
  and a note about whales. 26.8 s, draft sound, -14.2 LUFS, no flags from `look.py`. No verdict yet.
- **V48**, the three changes: Otto's legs are hidden by a bed base; the candle glows behind the chest from the start
  and is lifted from there; the mouse climbs up over the chest; the giant has a second hand. The end says only
  "Open moody.tools". 28.2 s, draft sound, -13.9 LUFS, no flags. Waits for its verdict.
- **V21** passed. V17 and V19 passed earlier.

## Next
- New verdicts first (V45, V48). Then V46, V20, V24 in the Showrunner's order.

## For the Gatekeeper
- V45 and V48 are ready. V45's claims are only that the story is made up and the invitation at the end.

## For the Sound designer
- V21 passed and can be mixed: it falls silent near 7, 14, and 21 s and from 26 s. A tick on each of 3, 2, 1 and a
  flip sound on each answer would carry it.
- V45: wait for its verdict. Cloth and a clink as the finds come out, a locker door at "opens", a train at "took",
  water and a whale at the end. Silent from 25.8 s in the draft.
- V48: wait for its verdict. A low rumble while the giant grows, a soft whoosh as the candle lifts, a tone that rises
  as the shadow shrinks, a squeak on "mouse".

## How V45 is made
- `motion/V45/art.py` draws every object (PNGs are not committed); `scene.py` writes `scene.json`, with the pinned
  places and camera boxes. The finds are tall shapes so a close shot fills the frame.
- A caption covers the top of a camera box: start the box about a quarter of the object's height above it.

## What failed or was not done
- I looked at frames and measurements only; I did not watch or hear any video.
- `pre-commit` was not run (not installed here). `ruff check` and `codespell` passed.

## Need from others / for Gus
- Nothing.
