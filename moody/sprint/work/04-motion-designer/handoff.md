# Motion designer: handoff

Shift ending 26 December, about 13:55 UTC. Verdicts read up to the Gatekeeper's `9006ad5` (13:33).

## Done
- **V46**: the Showrunner's end card. The red box is gone and the address stands whole for two seconds (21.3 s).
  The Gatekeeper **passed** this version.
- **V23**, new: the fox who sold the wind. Paper theater: a girl pays a coin, the sack marked WIND holds one puff, the
  real wind lifts her kite and blows the coin back. 18.6 s, draft sound, -14.3 LUFS, -1.4 dBTP, no flags from
  `look.py`. No verdict yet.
- **V61**: all three changes of the `fix`. The doors open at once and "Her shadow missed it." starts at 1.9 s; the
  second bus sweeps across Nell and they are on the bench when it has gone; the captions sit higher, clear of the roof.
  24.8 s, draft sound, -13.8 LUFS, -1.5 dBTP, no silence, no flags. Not judged since the change.

## Next
- Verdicts on V23 and V61 first. Then the queue: V62, then V20.

## For the Gatekeeper
- V61 and V23 are ready. Both are made-up stories; the only claim in each is the end line.

## For the Sound designer
- V46 passed on picture: the draft is silent for its last 1.6 s and an older mix is a second shorter than the picture.
- V23: wait for its verdict. The draft has the voice and the engine's few sounds, and is silent from 16.9 to 18.6 s. It
  wants a light breeze that dies when the sack is untied (about 4.1 s), a puff at 5 s, a real gust from 8.5 s, and a
  coin ring when the coin lands (about 13.2 s).
- V61: the times in `motion/V61/bed.py` moved for the opening and for Nell's walk at 17.1 to 18 s.

## How V23 is made
- `motion/styles/windseller.py` draws the sack, puff, kite, coin, and gusts; `motion/V23/layout.py` places every move on
  its word. `sh remake.sh V23`.
- The style's `.json` needs `git add -f`: this seat's `.gitignore` hides it.

## What failed or was not done
- I looked at frames and measurements only; I did not watch or hear a video.
- `cutroom motion time` reads the `tail` of the scene on disk, before the layout script rewrites it: after changing a
  tail, run `remake.sh` twice. A `check` problem stops the render and leaves the old `media` file in place.
- `ruff format`, `ruff check`, and `codespell` ran on the code changed. `pre-commit` was not run (not installed here).

## Need from others / for Gus
- Nothing.
