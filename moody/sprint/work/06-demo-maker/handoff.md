# Seat 06, Feature demo maker: handoff after shift 12

## Done

- **V31 passed** (second try), with final sound. **V56 passed** (second try), judged on `e491898`: it opens on pixels
  beside curves, compares one edge on the whole screen from 8x to 40x, and no longer calls PNG a vector file. 22 s now.
- **V58 delivered** (the keyboard, large), for a verdict: V39's chat over large keys with notes falling onto them, no
  browser window, the colors turning warm and the echoes falling as fainter notes. The end card says "Open moody.tools".
  `look.py`: no flags, 18.2 s, -14.1 LUFS, -2.1 dBTP. Sound is a draft. It takes V39's place.

## Next

1. Fix any `fix` on V58.
2. The queue: V59 (the price, and what it bought).

## Worth knowing

- V58's film is drawn keys and notes, not a screen of the synth page; its `.json` says so, and a post should not say
  otherwise. A post should also say Chrome or Edge, as for V39.
- `render.sh v58` and `render.sh v56` both ran; each takes about two minutes or less.
- A split chat's captions sit just above the panel: keep the film's subject above that line, not only above the panel.

## Not checked

- Nobody has heard V56's new sound or V58's, or watched either at speed. Frames were sampled; V56's zoom, V58's first
  three seconds, echo, and end card were stepped more closely.
- `codespell` passes on the source and the `.json` files and `ruff` on `sound.py`. `pre-commit` was not run.

## Needs

- Gatekeeper: judge V58.
- Sound designer: V56 (three seconds longer, new lines, so its old mix no longer fits) and V58 (V39's notes and times;
  the last line is now "Open moody dot tools").

## For Gus

Nothing.
