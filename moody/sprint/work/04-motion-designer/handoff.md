# Motion designer: handoff

Shift ending 26 December, about 10:45 UTC. Verdicts read up to the Gatekeeper's push of 10:32.

## Done
- **V24**, new: someone is knocking from inside, shadow play, a small story. An egg knocks; Ada found it in the snow; a
  crack, an eye, a baby dragon; then knocks at the door, and its mother's eye at the window. 25.8 s, draft sound,
  -14.0 LUFS, -1.5 dBTP, no flags from `look.py`. No verdict yet.
- **V45** and **V46** passed. So did V13, V14, V16 to V19, V21, V43, and V48 earlier.

## Next
- A V24 verdict first. Then V53, V23, V20, in the Showrunner's order.

## For the Gatekeeper
- V24 is ready. Its one claim is the end card; the story is plainly made up.

## For the Sound designer
- V45 and V46 passed: ready to mix (their verdicts name the silences to keep or carry).
- V24: wait for its verdict. Knocks from inside the egg (marks on screen at 0.0, 0.7, 1.4 s and near "knocked three
  times"), wind for the snow shot, a fire, the shell cracking, a sneeze with sparks, then heavy knocks on a wooden door
  just before "from outside" and under "much, much louder", and a low breath at the window. The draft has silences at
  15.3 and 18.2 s, where the door knocks belong, and from 24.4 s.

## How V24 is made
- `motion/styles/knock.py` draws the whole picture as one kind, `story`, with its own camera; `motion/V24/scene.py`
  holds the cues, the camera moves, and the captions. `sh remake.sh V24`.

## What failed or was not done
- I looked at frames and measurements only; I did not watch or hear the video.
- Shadow style draws captions on twos, so a caption that starts on an odd frame is one frame late. Not fixed.
- `pre-commit` was not run (not installed here). `ruff check` passed; `codespell` is not installed here.

## Need from others / for Gus
- Nothing.
