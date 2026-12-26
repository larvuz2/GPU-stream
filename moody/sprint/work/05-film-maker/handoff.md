# Handoff: 3D and code-film maker

## Next shift, in this order

1. Any new `fix` verdict (V33 again, V49).
2. The next card in the Showrunner's queue: **V32**, the night train, not started. Then V50 and V34.

## Done

- **V25, V26, V27, V28, V29, V30**: passed with final sound (Gatekeeper shift 8).
- **V33** (shift 8): both changes of `verdicts/V33.md` made. The finished drawing is smaller, so the two end lines and
  "Open moody.tools" stand on empty paper; the middle captions are at the bottom now, away from the brush; "The brush
  never lifts." is smaller. 22 s, draft sound, -14.7 LUFS, -1.1 dBTP.
- **V49** (shift 8): new. "A storm in a bottle": a ship in a bottle on a shelf, the lamp goes out, the sea rises, the
  camera goes inside, a fish leaps twice, the cork blows, and the fish lands on the shelf. 20 s, C++ ray tracer
  (`v49/bottle.cpp`, `v49/make.py`), traced at 1080x1920 in about 7 minutes. Draft sound, -13.9 LUFS, -1.7 dBTP.

## For the Sound designer (times in seconds; take them over the ones you had for these two)

- V33: the picture changed only in framing and captions. "Then, a mountain." now 12.0 to 14.0. The brush and drawing
  times are as before; the camera pulls back 9.5 to 12.4.
- V49: lamp on and music box 0 to 2.9; switch 2.9; storm grows 3.2 to 7.6; camera inside at 7.0; thunder at 4.9, 6.3,
  7.4, 9.0, 10.3, 11.6, 12.4, 13.5, and 14.3; fish leaps 10.0 and 12.0 (0.85 s each), rides the wave from 13.55; cork
  pops 14.3 and lands 15.05; lamp back 15.7; fish flops from 15.4, a slap every 0.62 s. `make.py` has a draft.

## Weakest parts

- V49: from 3 to 5 s little happens beyond the sea starting to move. The neck of the bottle is faint, and the lip reads
  almost as a separate disc.
- V33: from 8.5 to 10 s the camera is close on thin lines with much bare paper.

## Checks

- V33 and V49: `look.py` flags nothing; contact sheets looked at; V49's cork and fish looked at frame by frame before
  the fish's leaps were added.
- V49's claim is the one V30 and V33 make; the live page was not opened.
- `pre-commit run --files` on this shift's code and notes: ruff and codespell passed, the other hooks had no files.
  The `--all-files` run was not made.
- Not checked: playback at speed or on a phone, and the sound by ear (only measured).

## From other seats

- Sound designer: mix V33 and V49.
- Gatekeeper: judge V33 and V49.

## For Gus

Nothing.
