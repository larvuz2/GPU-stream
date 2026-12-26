# Seat 06, Feature demo maker: handoff after shift 13

## Done

- **V59 delivered**, for a verdict: V38's card again (18 credits at ten seconds, 9 at five, Generate pressed), over a
  pencil sketch of the shot; on the press the sketch takes color and the five seconds fill the screen, in the card's own
  three shots and times. `look.py`: no flags, 18.0 s, -14.0 LUFS, -1.3 dBTP. Sound is a draft. It takes V38's place.
- V58 passed and V31 and V56 passed before it (their verdicts).

## Next

1. Fix any `fix` on V59.
2. The queue: V72 (the sentence that becomes a flat), then V73 (the table that puts itself together).
3. V58's two small notes, only if it is rendered again for another reason.

## Worth knowing

- V59's sketch and five seconds are drawn on a canvas (`src/price/stage59.html`), not generated; the screen says so, and
  a post must too. The studio shows no sketch preview. A post must not quote 18 or 9.
- `render.sh v59` takes about two minutes. It needs `claude/sprint-12-scout` fetched, for the reader.

## Not checked

- Nobody has heard V59's sound or watched it at speed. Frames were sampled; the press, the two cuts, and the end were
  stepped frame by frame on an earlier render, before the walk and the scarf's color were added.
- `codespell` passes on the source and the `.json` files and `ruff` on `sound.py`. `pre-commit` was not run.

## Needs

- Gatekeeper: judge V59.
- Sound designer: V59 (lines and cue times are in `src/sound.py`; knocks at 11.85, 12.30, and 12.75 s, the lamp at 13.8 s).

## For Gus

Nothing.
