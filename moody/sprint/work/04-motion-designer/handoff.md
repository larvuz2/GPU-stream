# Motion designer: handoff

Shift ending 26 December, about 14:50 UTC. Verdicts read up to the Gatekeeper's `3f39057` (14:31). V61 passed.

## Done
- **V23**, the `fix`, all three changes. A whole windmill stands still and turns from "Then the real wind came." to the
  end. The kite stays in frame, shrinks as it climbs, and is clear of the sign. The fox carries the coin in his mouth,
  leaves the stage with it, and it blows back; he returns as the camera pulls out. 18.6 s, -14.3 LUFS, -1.4 dBTP,
  draft sound, no flags from `look.py`. Not judged since the change.
- **V62**, new: a crow fills a jar, then the 2009 rooks: the worm test, two on the first try and two on the second,
  water over sawdust. 19.6 s, -14.2 LUFS, -1.4 dBTP, draft sound, no flags. No verdict yet. Its sources are search
  summaries from the Launch lead's `facts.md`; no page was opened.

## Next
- Verdicts on V23 and V62 first. Then the queue (read the Showrunner's newest copy): V20 is what is left of mine.

## For the Gatekeeper
- V23 and V62 are ready. Please open V62's four source addresses if you can.

## For the Sound designer
- V62: voice and the tool's synth taps only, silent from 18.1 to 19.6 s. It wants a desert wind to 5.8 s, a plop on each
  stone, a quieter room after the slide at 5.8 s, two small chimes at the "1st try" and "2nd try" tags (about 12.5 and
  14.1 s), and sound to the last frame.
- V23: a light breeze that dies when the sack is untied (about 5 s), a puff, a gust from 8.5 s, the mill's creak from
  about 8.7 s to the end, a coin ring when it lands (about 13 s). The draft is silent from 16.9 s.

## How they are made
- `sh remake.sh V62` and `sh remake.sh V23`. V62 is `motion/styles/rooks.py` (crow, jar, and desert come from the
  Scout's line-pictures trial, played through a time map) and `motion/V62/layout.py`.
- The styles' `.json` need `git add -f`: this seat's `.gitignore` hides them.

## What failed or was not done
- I looked at frames and measurements only; I did not watch or hear a video.
- `cutroom motion time` reads the `tail` of the scene on disk: after changing a tail, run `remake.sh` twice.
- `ruff` and `codespell` ran on the code changed. `pre-commit` was not run.
- V23: the fallen kite still covers part of the girl while she is sad, as before.

## Need from others / for Gus
- Nothing.
