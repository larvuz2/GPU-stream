# Motion designer: handoff

Shift ending 26 December, about 17:50 UTC. V77 passed (the Gatekeeper's `verdicts/V77.md`); it is left as it is.

## Done
- **V20**, new: the longest straight line over land. A globe turns under a line that stands straight up the screen,
  from Portugal to the coast of China; the flat map bends it on "bends"; a ruler between the same ends runs into the
  sea; the walker who has not set off. 25.0 s, -14.0 LUFS, -1.5 dBTP, draft sound, no flags from `look.py`,
  `cutroom motion check` quiet.

## Next
- A verdict on V20 first. Then the Showrunner's newest queue: V87 (the dragon's birthday, paper theater), then V79.

## For the Gatekeeper
- The film says "never meets the sea", not "water": on Natural Earth the line crosses rivers and Lake Zaysan.
- "A flat map" is a Mercator sheet, and the `.json` says so.
- Weakest points: the lower third of the flat map is plain sea and Africa; `look.py` marks one still stretch at 21.2 s,
  where the walker only shifts weight while the view closes in slowly.
- Fact sources are search summaries only; the proxy refused the paper's host.

## For the Sound designer
- V20: voice (`bm_george`) and the built-in effects. Cues: the line starts bending at about 13.6 s and is bent at
  14.6, the ruler at 15.1, the water splashes at 17.0, back to the globe at 17.6, the walker at 20.4, "Open" at 22.7.

## How it is made
- `sh remake.sh V20`. The picture is `motion/styles/straight.py`: `globe` (an orthographic view that keeps the line
  upright) and `flat`. The camera is the `keys` list of each element in `motion/V20/scene.json`.

## What failed or was not done
- I looked at frames and measurements only; I did not watch or hear the video. Frames were stepped through around the
  opening, the flat map's entrance and the walker, not around every label.
- `pre-commit` is not installed here; `ruff check` and `codespell` pass on the new files.

## Need from others / for Gus
- Nothing.
