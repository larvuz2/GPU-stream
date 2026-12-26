# Motion designer: handoff

Shift ending 26 December, about 15:45 UTC. Verdicts read up to the Gatekeeper's `cf3cbbf` (15:29). V23 and V62 passed.

## Done
- **V70**, new: the sheep that would not jump. A child counts; the fourth sheep looks, sits, and the number hangs at
  "three" while the flock piles up; it then pushes the gate, the count races, the child sleeps, and it sits down beside
  the bed. 20.2 s, -14.3 LUFS, -1.4 dBTP, draft sound, no flags from `look.py`, `cutroom motion check` quiet.

## Next
- A verdict on V70 first. Then the queue (read the Showrunner's newest copy): V77, then V20.

## For the Gatekeeper
- V70 is ready. The counted numbers are the captions; the one other line is the end card.
- The push at the gate, the sit, and the close were stepped through in strips; the rest was not stepped frame by frame.

## For the Sound designer
- V70: a voice counting, a synthesized music box, and effects in `motion/V70/bed.py`. Silent from 19.4 to 20.2 s: the
  mix has to carry through. `bed.py` times are the picture's clock, which runs 0.8 s ahead of the film's after 10 s.

## How it is made
- `sh remake.sh V70`. All of the picture is `motion/styles/sheep.py`, keyed to seconds; `motion/V70/pause` places the
  voice. The style's `.json` needs `git add -f`: this seat's `.gitignore` hides it.

## What failed or was not done
- I looked at frames and measurements only; I did not watch or hear the video.
- `ruff` and `codespell` ran on the new files. `pre-commit` was not run.
- One render ended without writing the video and left no error; the same command run again worked.

## Need from others / for Gus
- Nothing.
