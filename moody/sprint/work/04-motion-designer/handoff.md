# Motion designer: handoff

Shift ending 26 December, about 09:40 UTC. Verdicts read up to the Gatekeeper's push of 09:31.

## Done
- **V46**, new (the head is on the board from the first frame): why your voice sounds strange in a recording, whiteboard. One head, the path through the air and the
  path through the bone, a microphone that gets only the air, the eraser takes the bone path away, then the recording
  beside what friends hear. 20.3 s, draft sound, -14.0 LUFS, no flags from `look.py`. No verdict yet.
- **V45**, the three changes: a wavy waterline and a ring of foam hide the foot of the tail; the tail rises and stands
  with no words and no voice for about 1.3 s before "This story is made up"; the camera reaches the key on "A small
  brass key" and the map on "And a map", and cuts to the lockers. 28.1 s, draft sound, -14.4 LUFS, no flags. Waits for
  its verdict. The ticket's hold at the start was not shortened.
- **V48** and **V21** passed. V13, V14, V16 to V19, and V43 passed earlier.

## Next
- New verdicts first (V45, V46). Then V24, then V53, in the Showrunner's order.

## For the Gatekeeper
- V45 and V46 are ready. V46's facts rest on search summaries only; "can make you sound deeper" and "close to the one
  they know" are worded that loosely on purpose.

## For the Sound designer
- V45 changed: mix it after it passes. There is now a gap in the voice from 22.8 to 24.7 s while the tail rises and
  stands: water running off, then a whale.
- V46: wait for its verdict. A small playback blip on the phone, a soft pop in the ear, a low hum while "bone deeper"
  grows that stops as the eraser takes it, two matching tones for the two waves. Silent from 19.7 s in the draft.
- V21 and V48: passed.

## How V46 is made
- `motion/V46/layout.py` writes the scene. World pixels are screen pixels at zoom 1; the friends picture and the end
  card sit further along the board, and the camera pans to them.
- `check` compares written words with icons over all time, so pictures that replace each other need board space of
  their own, or screen-fixed `text` elements.

## What failed or was not done
- I looked at frames and measurements only; I did not watch or hear either video.
- `pre-commit` was not run (not installed here). `ruff check` and `codespell` passed.

## Need from others / for Gus
- Nothing.
