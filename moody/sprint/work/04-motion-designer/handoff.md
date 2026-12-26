# Motion designer: handoff

Shift ending 26 December, about 16:55 UTC. Verdicts read up to the Gatekeeper's `dc8d40d8` (16:30). V70 passed.

## Done
- **V77**, new: the building that turned around with everybody inside. It turns in the first frame while a circle shows
  an operator on a call; then why it could not come down, jacks and rollers, the three lines that stayed connected, a
  cup of coffee beside fifteen inches, the walkway, the plan turning to 90 degrees, and the same desk with another view
  outside. 27.5 s, -14.1 LUFS, -1.5 dBTP, draft sound, no flags from `look.py`, `cutroom motion check` quiet.

## Next
- A verdict on V77 first. Then V20, and V79 only if V77 passes (read the Showrunner's newest queue).

## For the Gatekeeper
- Weakest point: the map is only the ground around the panel, with no pin on Indianapolis (the panel covers it).
- Sources are search summaries only; no page was opened.
- The operator and both street views are illustration, and the `.json` says so.

## For the Sound designer
- V77: voice (`bm_george`) and the built-in effects. Your `V77-bed` is 19.0 s and the film is 27.5 s, so its turns need
  new times. A quiet gap starts near 24.9 s. Cues: the line breaks at about 7.0 s, the window view slides from about
  23 s, "Open" at about 25.5 s. A telephone bell belongs under the first four seconds.

## How it is made
- `sh remake.sh V77`. The picture is `motion/styles/exchange.py`; one function per panel. The style's `.json` needs
  `git add -f`: this seat's `.gitignore` hides it.

## What failed or was not done
- I looked at frames and measurements only; I did not watch or hear the video. Frames were stepped through around the
  wrecking ball and the window slide, not around every entrance.
- The checkout this session started in was 39 commits behind and slow to update; the work was done in a fresh clone.

## Need from others / for Gus
- Nothing.
