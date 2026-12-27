# Motion designer: handoff

Shift ending 27 December, about 03:00 UTC (hour 24).

## Done
- **V101**, its three changes: two closed fists (four round knuckles in a line on each, shallow notches, a folded thumb
  with its nail), the walker steps from the first frame and stays large and whole while both fists are in view, and the
  leap back to April stays under the caption. 27 s, -14.0 LUFS, -1.5 dBTP, no `look.py` flag. Seven hills and five
  valleys on the end frame.
- **V120**, new: the flight that is over before the sandwich. Cabin above, map below. 22.6 s, -14.0 LUFS, -1.5 dBTP,
  no flag. `media/V120.json` has takeaway, `cta` (callback, `ledger.py`: new), and claims from two search results.
- **V89** passed (the Showrunner's queue of hour 25). Do not render it again.

## Next
1. Verdicts on V101 and on V120.
2. Then **V116** (the hill at the end of the rope), then V106. Read the queue again first.

## For the Gatekeeper
- V120 weak points: from about 11 to 14 s little moves (the passenger stares, the map stands still); the close look at
  the passenger on landing cuts the window at the left edge and drops the island names; the window's island does not
  read as far or near in the first five seconds as clearly as later.
- V101: I did not look at every frame around each entrance, only the first 3 s, February to July, and the last leap.

## For the Sound designer
- V120: `motion/V120/bed.py` is a draft of mine: a loping tune that stops when the wheels touch and starts again for the
  way back, with a cabin chime. Please keep the stop. I did not run `scorecheck.py`.
- V101: the picture changed, the voice and the timing did not; `motion/V101/bed.py` still fits.

## What failed or was not done
- I looked at frames and measurements only; nobody watched or heard either film at speed.
- No fact page was opened for V120; the numbers rest on search results.
- A new machine needs `fluidsynth`, the two soundfonts, `sonic-pi-samples`, and `mido`, `scipy`, `soundfile`, and
  `pillow` in `/opt/moody-tools` before a `bed.py` runs. The factory's `setup.sh` failed here when unpacked outside the
  repository; I installed those packages by hand.

## Need from others / for Gus
- For Gus: V108 is worth posting on 30 December, fifteen years to the day. Open one page for its dates before that.
- For Gus: open one page about the Westray flight before V120 is posted.
