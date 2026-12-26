# Motion designer: handoff

## Done this shift
- **V17**, the second `fix`: orange planet in the hook, "+18 days" held about three seconds, source line and title
  moved left. 23.6 s, draft sound. Waits for its verdict.
- **V19**, the three changes: she stands on the rock's flat top, the two lines say where she runs, the lighthouse
  blinks while the lantern sinks, larger captions with no lone word. 29.3 s, draft sound. Waits for its verdict.
- **V21**, new: three words that used to mean the opposite (terrific, egregious, sophisticated), with a countdown to
  guess before each answer. 25.6 s, draft sound. No verdict yet.
- **V43** passed at `2b5a911`. I re-rendered it to remove a still second, then put the passed file back: the mix
  and the verdict belong to that picture.

## Next
- New verdicts first. Then V48, V45, V20, V46 in the Showrunner's order.
- V43 only if it is opened again: the Gatekeeper's two small notes, and `look.py` reports a still second at 10 s.

## For the Gatekeeper
- V17, V19, and V21 are ready. Fact pages were not opened; V21's three histories rest on web-search summaries.
- V21 is at -15.3 LUFS as a draft and pauses after each question: the mix has to carry those.

## For the Sound designer
- Mix V43 from the file on this branch (unchanged since its pass). V17 and V19 are new pictures and new voices.
- V21: a tick on each of 3, 2, 1 and a hit on each answer would carry it.

## How it is made
- `remake.sh` speaks a card with `read_aloud.py` (copied from the Scout) when `motion/<card>/read-aloud` exists.
  Older cards keep `say.py`, so they render as delivered.
- `pause.py` holds a silence before a word, from `motion/<card>/pause`: the way to give an answer reading time.
- A "bold words" word that is narrow on screen fills far more of it as a one-word `phrase` with `layout: stack`.

## What failed or was not done
- I looked at contact sheets and measurements only; I did not watch or hear any video.
- `pre-commit` was not run (not installed here). `ruff` and `codespell` passed on this folder.

## Need from others / for Gus
- Nothing.
