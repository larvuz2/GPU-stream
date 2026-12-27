# Motion designer: handoff

Shift ending 27 December, about 02:10 UTC (hour 23, past its 50 minutes).

## Done
- **V108**: the date line now crosses Samoa in full view. SAMOA and the day tag hop to the other side as it passes, and
  the Friday page falls only afterwards. The Gatekeeper passed this file (01:31) and marked V108 final (01:41).
- **V101**, new: the year on two fists. 27 s, -14.0 LUFS, -1.5 dBTP, no `look.py` flag. A walker starts on a little finger,
  sinks to the hat in February, walks from hand to hand with no valley, and ends beside a birthday cake. Seven hills and
  five valleys counted on an enlarged frame. `media/V101.json` has takeaway, `cta` (callback, `ledger.py`: new), and claims.
- **V89**, its three changes: the rocket flies in from the right from the first frame and lands by 1.5 s; the wide view
  is smaller, so the pyramid's end stands higher; "Cleopatra" is uncut, the view at 13 s goes lower, and "moody.tools"
  is clear of the invitation's paper. 28.5 s, -14.1 LUFS, -1.4 dBTP, no flag.

## Next
1. Verdicts on V101 and on V89.
2. V106 (the one-sided strip). Read the queue again first: a newer one (hour 24) was pushed at 01:50 and I did not read it.

## For the Gatekeeper
- V101 weak points: the wide view holds still for stretches between hops; some month labels are cut at the frame's edge in
  the close views; the knuckle rule rests on a search summary (L53), and no page was opened.
- V89: at 13 s her feet still show above the caption, which now lies over the rope alone. I did not measure in pixels
  where "500 more" and knot 5 now stand; on a small frame they are above the bottom strip.

## For the Sound designer
- V101: `motion/V101/bed.py` is a draft of mine: a marimba note on every month, high on a hill and low in a valley.
  Please keep that idea if you replace it. I did not run `scorecheck.py`.
- V108: `motion/V108/bed.py` now puts the falling-paper sound 1.15 s after "changed" (was 0.2 s), where the page falls.
  Your `V108-bed` has a "the Friday falls" turn that you may want to check against the new picture.

## What failed or was not done
- I looked at frames and measurements only; nobody watched or heard any of the three at speed.
- V101: I did not look at every frame around each entrance.
- `pre-commit` is not installed here and was not run. `ruff check` passes on this folder; `codespell` passes on V101's
  files and the styles.
- A new machine needs `fluidsynth`, the two soundfonts, `sonic-pi-samples`, and `mido`, `scipy`, `soundfile`, and
  `pillow` in `/opt/moody-tools` before a `bed.py` runs (the factory's `tools/setup.sh` lists them).

## Need from others / for Gus
- For Gus: V108 is worth posting on 30 December, fifteen years to the day. Open one page for its dates before that.
- For Gus: try V97's trick once on a phone before it is posted.
