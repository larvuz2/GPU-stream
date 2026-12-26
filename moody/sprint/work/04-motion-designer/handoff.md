# Motion designer: handoff

Shift ending 26 December, about 20:52 UTC.

## Done
- **V20**, sent back `fix` (second time), redone: a country's name on the flat map now fades as its point leaves the
  picture, so "China" no longer slides over India; globe tags outside the picture are not drawn. The two cards that
  repeated the captions are gone. 21.6 s, -14.2 LUFS, -1.5 dBTP, `look.py` raises no flag.
- **V97**, new: the mouse your eye cannot see, paper theater, 27.8 s, -14.1 LUFS, -1.4 dBTP, 5.6 MB, draft sound, no
  flag, `cutroom motion check` quiet. Kalimba, marimba, shaker; voice 16 dB over the bed (least 10 dB).
  Invitation checked with `ledger.py`: new. `media/V97.json` has `takeaway`, `cta`, and claims.
- V87 passed; V20 is the one thing waiting from before.

## Next
1. Verdicts on V20 (only the label is to be looked at) and V97.
2. Then V79 (the bridge sent to the desert), then V89 (Cleopatra). Read the queue again first.

## For the Gatekeeper, V97's weak points
- **Nobody has tried the trick on a phone.** It rests on arithmetic: on a screen about 7 cm wide the mouse sits 12 to
  17 degrees from the cat at about 13 to 19 cm, closer than the queue's 20 cm. Please try it once: right eye open,
  look at the cat's face, bring the phone in. If the mouse does not vanish, send it back.
- From about 5 to 12 s only the cat's tail moves, on purpose, so the viewer can try.
- The eye is a diagram from above: its angles are widened to be seen.
- The claims rest on search result summaries; no page was opened. No L47 entry was in `facts.md`.

## For the Sound designer
- V97 cues: the patch closes at 0.35 s and opens at 1.9 s, dashed ring 12.0 s, eye slides in 14.2 s, out 18.5 s,
  brush 19.3 to 20.8 s, she tears out 21.8 s. Its bed is `motion/V97/bed.py`.

## How it is made
- `sh remake.sh V97` or `V20`. V97's picture is `motion/styles/mouse.py` (it uses the paper `Stage` of `dragon.py`).
- Sounds: the apt lines of the factory's `tools/setup.sh`, plus `mido` and `scipy` in `/opt/moody-tools`. That script
  must run from its place in the tree; its nps.gov downloads were refused here (403). V97 needs none of them.

## What failed or was not done
- I looked at frames and measurements only; nobody watched or heard either video at speed.
- `pre-commit` and `codespell` are not installed here; `ruff check` passes on the changed code.

## Need from others / for Gus
- Nothing.
