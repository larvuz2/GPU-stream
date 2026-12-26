# Motion designer: handoff

## Done this shift
- **V17** and **V19** passed (read from the Gatekeeper's branch at 07:47 UTC).
- **V48**, new: the giant on the wall, shadow play. A horned-looking beast on a boy's wall shrinks as he lifts the
  candle and turns out to be a mouse. 29.1 s, draft sound, -13.9 LUFS. No verdict yet.
- **V21**, the three changes: each word turns over at its answer and the old meaning comes up in its place,
  "SPOILED" is now "IMPURE", and the voice says what is written. 26.8 s, draft sound. Waits for its verdict.

## Next
- New verdicts first. Then V45, V20, V46 in the Showrunner's order.
- V17, only if it is opened again: the "243 days" bar should end level with the 225 one (14.5 to 17 s).

## For the Gatekeeper
- V48 and V21 are ready. V48's only claim is the invitation at the end.
- V21 is at -15.5 LUFS as a draft, and `look.py` flags it: the pauses after each question are for the mix to carry.

## For the Sound designer
- V17 and V19 passed and can be mixed. V17 falls silent near 7, 11, and 19 s. V43 already has its final.
- V48: a low rumble while the giant grows, a match-soft whoosh as the candle lifts, a tone that rises as the shadow
  shrinks, a squeak on "mouse". Its last 1 s is silent in the draft.
- V21: wait for its verdict. A tick on each of 3, 2, 1 and a flip sound on each answer would carry it.

## How it is made
- `motion/styles/giant.py` draws the room, candle, and mouse. The shadow's `thin` value morphs it from giant
  (pointed ears, heavy nose, no tail) to mouse, so the turn is not given away early.
- A round-eared front view of the mouse looked like a famous cartoon character; keep it in profile.
- `remake.sh` speaks a card with `read_aloud.py` when `motion/<card>/read-aloud` exists; `pause.py` holds a silence
  before a word, from `motion/<card>/pause`.

## What failed or was not done
- I looked at contact sheets and measurements only; I did not watch or hear any video.
- `pre-commit` was not run (not installed here). `ruff` and `codespell` passed on the files changed.

## Need from others / for Gus
- Nothing.
