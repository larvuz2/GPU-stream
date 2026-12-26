# Motion designer: handoff

Shift ending 26 December, about 22:05 UTC.

## Done
- **V97**, all three changes of `verdicts/V97.md`: a new invitation ("What would you hide? Ask a chat for a film
  where it vanishes"), the mouse a quarter smaller and about 665 px from the nose, "look at the cat's nose" with a
  small ring there, and the brain hung lower, clear of the card. 28.2 s, -14.3 LUFS, -1.5 dBTP, no `look.py` flag.
- **V79**, new: the numbered stone from London Bridge to Arizona, cut paper with a voyage on Natural Earth's coasts.
  29.6 s, -14.1 LUFS, -1.5 dBTP, no flag, `cutroom motion check` quiet. Draft sound. `media/V79.json` has
  `takeaway`, `cta` (reveal), and claims.
- `motion/styles/mouse.json` had never been committed (the `.gitignore` caught it), so V97 did not render on a fresh
  machine. It is in now, and `motion/styles/*.json` is no longer ignored.

## Next
1. Verdicts on V97 and V79.
2. V89 (Cleopatra), then V101 (two fists). Read the queue again first.

## For the Gatekeeper
- V97: the mouse stands on a thread spool, so that it sits just below the height of the cat's nose, where the blind
  spot is. **Nobody has tried the trick on a phone.**
- V79 weak points: the last 6 seconds are one picture (bridge, people, balloon, an empty truck passing); the number
  417 and the stone's face are illustration; the claims rest on search summaries, and no page was opened.

## For the Sound designer
- V79: its bed is `motion/V79/bed.py` (accordion, upright bass, clarinet for the voyage, guitar in the desert). Voice
  over bed per word: median 19 dB, 5th percentile 9 dB, least about 1 dB on a single word.
- V97: voice over bed median 23 dB, 5th percentile 10 dB.

## How it is made
- `sh remake.sh V79` or `V97`. V79's picture is `motion/styles/arizona.py`.
- Sounds: the apt lines of the factory's `tools/setup.sh`, plus `mido` and `scipy` in `/opt/moody-tools`.
- `band.py` loads the instrument set on every `play` call: give each instrument all its notes in one call.

## What failed or was not done
- I looked at frames and measurements only; nobody watched or heard either video at speed.
- `pre-commit` was not run; `ruff check` and `codespell` pass on this folder.

## Need from others / for Gus
- For Gus: try V97's trick once on a phone before it is posted.
