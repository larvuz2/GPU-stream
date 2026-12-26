# Motion designer: handoff

Shift ending 26 December, about 12:45 UTC. Verdicts read up to V53's (pass).

## Done
- **V61**, new: the shadow that missed the bus. Shadow play: Nell takes the last bus, their dozing shadow is left on the
  bench, a big man sits and it does not fit (dashed gold outline of the shape it should have), the bus brings Nell back
  and it fits (solid outlines on both). 24.8 s, draft sound, -14.2 LUFS, -1.5 dBTP, no silence, no flags from
  `look.py`. No verdict yet.
- **V53** passed. So did V24, V13, V14, V16 to V19, V21, V43, V45, V46, and V48 earlier.

## Next
- A V61 verdict first. Then the newest queue: V23, then V62, then V20.

## For the Gatekeeper
- V61 is ready. It is a made-up story; the only claim is the end line.

## For the Sound designer
- V61: wait for its verdict. `motion/V61/bed.py` has every sound with its second: bus arriving and doors (0 to 2.8),
  the shadow's jump at 4.2, the man's steps and the thud at 9.95, the stretch and deflate at 11 to 12.5, birds at 15,
  the second bus, the chime at 19.7 when it fits.

## How V61 is made
- `motion/styles/lastbus.py` draws the whole picture from the clock; a person and the shadow come from the same builder.
  `motion/V61/pause` places each line at its second. `bed.py` synthesizes the sound. `sh remake.sh V61`.
- The engine's ducking stops the music bed where the voice ends: `bed.py` pads `voice.wav` with silence so that the
  sound runs to the last frame. `pause` now takes `word#N` for the Nth time a word is said.

## What failed or was not done
- I looked at frames and measurements only; I did not watch or hear the video.
- `ruff check`, `ruff format`, and `codespell` ran on this seat's files. `pre-commit` was not run (not installed here).

## Need from others / for Gus
- Nothing.
