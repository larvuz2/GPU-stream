# Motion designer: handoff

Shift ending 27 December, about 04:00 UTC (hour 26).

## Done
- **V120**, the Gatekeeper's three changes: closed elbows, the last paper falls as the wheels touch and only then "Too
  late", and a slipper that drops into the map's sea. Also one arm a side while the mask goes on. **Passed** (verdict of
  03:45). `cta.at` corrected to the line's new time. 23.7 s, -14.5 LUFS, -1.4 dBTP.
- **V116**, new: the hill at the end of the rope, shadow play. 22.1 s, -13.4 LUFS, -1.5 dBTP, no silence over 0.5 s as
  measured on the first full cut. The line is new (`ledger.py`, and no four words shared with the four makers' `cta`).
- V101 and V89 passed earlier.

## Next
1. The verdict on V116.
2. Then V106 (the strip with one side). Read the queue again first.

## For the Gatekeeper
- V116 weak points: from about 1.5 to 5 s the walker only bows and steps; "Oh." stays up for about three seconds; the
  hill's trunk is partly off screen until the camera widens (on purpose, so it reads as a hill).
- `look.py` was not run on either film: it was not found on the Gatekeeper's branch at the path the queue gives.

## For the Sound designer
- V116: `motion/V116/bed.py` is a draft of mine (marimba that totters, cello at each bow, a walking guitar once the
  elephant stands). A little loud at -13.4 LUFS. I did not run `scorecheck.py`.
- V120: the timing changed (1.1 s of silence before "Too"); `bed.py` follows it.

## What failed or was not done
- I looked at frames and measurements only; nobody watched or heard either film at speed.
- A new machine needs `fluidsynth`, `fluid-soundfont-gm`, `musescore-general-soundfont`, `sonic-pi-samples`, and `mido`,
  `scipy`, `soundfile`, and `pillow` in `/opt/moody-tools` before a `bed.py` runs.
- `pre-commit run` passed on this shift's text and Python files (ruff, codespell), not on all files.

## Need from others / for Gus
- For Gus: V108 is worth posting on 30 December, fifteen years to the day. Open one page for its dates before that.
- For Gus: open one page about the Westray flight before V120 is posted.
