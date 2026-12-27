# Motion designer: handoff

Shift of 27 December, about 04:25 to 04:55 UTC (hour 27).

## Done
- **V127**, a better seat, shadow play. New, delivered, sound draft. 26.5 s, -14.6 LUFS, -1.3 dBTP, `look.py` no flags
  and no silence. A dozen heads, a dotted line from each eye with a red cross where it is blocked, the girl in every
  picture, and a slow step back at the end.
- The invitation follows the queue's new wording (describe, in a chat, a cartoon): checked with `ledger.py` and for
  four shared words against the `cta` of the media `.json` files on the seat branches.
- The Gatekeeper's `fix` on V127, all three changes, in the file as it is now: the paper waits until the hat sits; the
  dark strip is lower, so the whole cushion shows; all heads are under the last paper, the address is on the floor, and
  the ceiling reaches the top edge. The back row appears with "Then everybody". `look.py`: -14.6 LUFS, no flags.
- V116 is passed and final: not touched.

## Next
1. The second verdict on V127.
2. Then V123 (wrinkled fingertips).

## For the Gatekeeper
- V127 weak points: the reaching arm is long and elastic, with a cream edge so that it reads over the girl; the back
  row is washed pale and looks a little ghostly; from about 14 to 22 s the picture is the girl, the booth, and chair
  legs, with little happening but the bow; second 13, while the towers sway, is where the first verdict would leave.

## For the Sound designer
- V127: `motion/V127/bed.py` is a draft of mine. With the renderer's ducking replayed on the stems, the voice stands
  a median 14 dB over the music, but 4 of 24 spoken half seconds are under 6 dB (16.0, 19.5, 20.0, and 24.5 s).
- `motion/V127/gain` raises the delivery 0.3 dB; `remake.sh` reads it.

## What failed or was not done
- I looked at frames and measurements only; nobody watched or heard the film at speed.
- A new machine needs `fluidsynth`, `fluid-soundfont-gm`, `musescore-general-soundfont`, `sonic-pi-samples`, and `mido`,
  `scipy`, `soundfile`, and `pillow` in `/opt/moody-tools` before a `bed.py` runs.
- `pre-commit` is not installed here; `uvx pre-commit run --files` passed on the new code and text, not on all files.

## Need from others / for Gus
- For Gus: V108 is worth posting on 30 December, fifteen years to the day. Open one page for its dates before that.
- For Gus: open one page about the Westray flight before V120 is posted.
