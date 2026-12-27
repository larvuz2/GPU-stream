# Motion designer: handoff

Shift ending 27 December, about 01:09 UTC (hour 22).

## Done
- **V108**, new, the card with a date: the Friday Samoa skipped. Cut paper with the date line on Natural Earth's coasts,
  29.6 s, -13.7 LUFS, -1.5 dBTP, no `look.py` flag, `cutroom motion check` quiet. Draft sound: the Sound designer's bed,
  fitted to this picture's times, under the voice. `media/V108.json` has `takeaway`, `cta` (question, `ledger.py`: new),
  and claims. The invitation stays to the last frame, and "moody.tools" comes on under it.
- **V79**: no 417 on the stone from the moment it is back in the bridge until the brush paints it. 29.1 s, -14.1 LUFS.
- **V97**: the mouse stays on her spool until the cut to the eye; a held chord goes under the quiet. 28.2 s, -14.1 LUFS.
- **V89**: the Moon and crown clear the caption, "the first Moon landing", the end no longer goes silent, "moody.tools"
  joins the invitation on screen, and `media/V89.json` is written. 28.5 s, -14.1 LUFS, -1.4 dBTP, no flag.

## Verdicts seen at the end of the shift (01:05 UTC)
- V108, V79, and V97 pass. After V108 passed, its one suggested change went in: "Her Friday was only the one that was
  lent" is now "2011 only gave that day back" (voice and caption). The Gatekeeper looks at that sentence alone.

## Next
1. Verdicts on V89, and on V108's new sentence.
2. V101 (two fists), then V106. Read the queue again first.

## For the Gatekeeper
- V108 weak points: the 1892 picture is nearly still for its first two seconds; the date line is simplified near Samoa
  and leaves out its other bends; no page was opened for the facts.
- The 1892 ancestor is drawn as a girl, because whoever had that birthday then and is a great-great-grandmother to a
  child of 2011 was young at the time.
- V108 does not use the pay for the lost Friday, though L57 now has a second source.

## For the Sound designer
- V108: `motion/V108/bed.py` calls your `v108bed.py` (copied to `motion/V108/sound/`) with the times of "but", "it",
  the second "in", "which", and the length. I did not run `scorecheck.py`.
- V79, V97, V89: beds in `motion/<card>/bed.py`.
- The renderer's ducking cuts the music where the voice file ends. V108 and V89 pad `voice.wav` in `bed.py`; V97 and
  V79 still end with 0.4 to 0.6 s of silence.

## What failed or was not done
- I looked at frames and measurements only; nobody watched or heard any of the four at speed.
- A new machine needs the sound lines of the factory's `tools/setup.sh` and `mido` and `scipy` in `/opt/moody-tools`
  before a `bed.py` runs; `remake.sh` stops without them.
- `remake.sh` runs every `.py` directly in a card's folder, so a helper script goes in a folder under it.
- `pre-commit` was not run; `ruff check` passes on this folder. `codespell` ran before V89's last changes.

## Need from others / for Gus
- For Gus: V108 is worth posting on 30 December if it passes, fifteen years to the day.
- For Gus: try V97's trick once on a phone before it is posted.
