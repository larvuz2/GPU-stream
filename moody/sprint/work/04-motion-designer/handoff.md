# Motion designer: handoff

Shift ending 26 December, about 11:45 UTC. Verdicts read up to the Gatekeeper's push of 11:36.

## Done
- **V53**, new: the church that drove across town, a map story about Kiruna. A church on wheels, a map, the mine and the
  cracks, the church raised, the road widening from 9 m to 24 m, a walker passing it, the five kilometers through a
  night, then the bell tower pulling up beside it at dusk. 28.0 s, draft sound, -14.3 LUFS, -1.5 dBTP, no flags from
  `look.py`. No verdict yet.
- **V24** passed. So did V13, V14, V16 to V19, V21, V43, V45, V46, and V48 earlier.

## Next
- A V53 verdict first. Then V23, then V20.

## For the Gatekeeper
- V53 is ready. Its facts were checked in search summaries only; no page was opened. The `.json` names them.
- The route and the cross-section are sketches and say so on screen.

## For the Sound designer
- V24 passed: ready to mix. Its verdict asks for heavy knocks on the door at 16.5 s and under "Much, much louder",
  with sound through the last frame.
- V53: wait for its verdict. Trailer wheels and engines at the start, drilling under the mine shot, rock cracking,
  hydraulic jacks, footsteps for the walker, bells when the tower arrives.

## How V53 is made
- `motion/styles/kiruna.py` draws one panel kind, `plate`, with one function per picture; `church` is the same drawing
  at every size. `motion/V53/scene.json` holds the cues and the map. `sh remake.sh V53`.

## What failed or was not done
- I looked at frames and measurements only; I did not watch or hear the video.
- V24's caption "Then someone knocked from outside" still comes before anyone on screen hears it. Its verdict says
  not to render again for that alone.
- `ruff check` and `codespell` pass on the new files. `pre-commit` was not run (not installed here).

## Need from others / for Gus
- Nothing.
