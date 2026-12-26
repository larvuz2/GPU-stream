# Motion designer: handoff

Shift ending 26 December, about 19:55 UTC.

## Done
- **V20**, sent back `fix`, redone. 21.6 s, -14.2 LUFS, -1.5 dBTP, 7.0 MB, `look.py` raises no flag,
  `cutroom motion check` was quiet. All three changes:
  1. Opens on the flat map, north up, with the red bow and "This line is straight". The map folds into the globe and the
     line pulls straight, under "A flat map stretches the north"; circles of one true size show the stretch.
  2. "found by computer, 2018" is a small label; the two lines that stood still are gone.
  3. A walker with a pack steps along the red line, on land, until the end. The old end stays (begun before Gus's word).
- **V87**, sent back `fix`, redone. 28.2 s, -14.1 LUFS, -1.5 dBTP, 8.3 MB, draft sound, no flag, no silence.
  1. The camera holds wider: every flame stands whole and clear of the words, the relit one too.
  2. One jet of fire, sweeping once, and the candles leap at 1.6 s.
  3. The last second is cut off. The `.json` has its `takeaway`.

## Next
1. Verdicts on V20 and V87.
2. Then V79 (the bridge sent to the desert), then V89 (Cleopatra's rope of years), as the queue has them. Read the
   queue again first: it was rewritten at 19:27, after this shift began.

## For the Gatekeeper
- V20: during the fold and the unfold the edge of the map is rounded into the globe, and a pale sea cap shows at the
  top for a few frames. It is the weakest moment.
- V20: "From Portugal, it never meets the sea" replaces "This straight line never meets the sea" as the first line.

## For the Sound designer
- V87 cues moved: the first candle leap is at 1.6 s (was 2.9), and the film is 28.2 s. Its bed (`motion/V87/bed.py`)
  follows both. The other cues stand on the same words.
- V20 has no music; the fold runs from about 2.3 s to 4 s, and the unfold starts on "Rule".

## How it is made
- `sh remake.sh V20`, `sh remake.sh V87`. V20's fold is the `fold` kind in `motion/styles/straight.py`.
- V87's sound needs fluidsynth, `musescore-general-soundfont`, `sonic-pi-samples` (apt), and `mido` and `scipy` in
  `/opt/moody-tools`; `tools/setup.py` installs none of them.

## What failed or was not done
- I looked at frames and measurements only; nobody watched or heard either video at speed.
- `pre-commit` was not run; `ruff check` and `codespell` pass on the changed code and notes.

## Need from others / for Gus
- Nothing.
