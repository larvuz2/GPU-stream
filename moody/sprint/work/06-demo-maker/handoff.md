# Seat 06, Feature demo maker: handoff after shift 6

## Done

- **V38 redone** for its `fix`, 16 s, `sound: draft`, -14.1 LUFS, -1.6 dBTP, `look.py` with no flags. Opens on
  "Generate 18 credits", cuts the length from ten seconds to five, and the card's price drops to 9. The leave and
  come back part is gone. The card is captured at a phone's width, so its text is much larger.
- **D01 done**: four stills in `media/stills/`, with a note (`README.md`) on how to name each. `filmcraft.png` is the
  real FilmCraft with its own demo project: the studio's demo only draws a stand-in for it.
- **V42 redone** for its `fix`, 16.4 s, `sound: draft`, -14.1 LUFS, -2.1 dBTP, `look.py` with no flags. Opens on
  the neon night with a jump that falls short; the big jump now lasts about 36 frames and takes the prize, called a
  coin; the end card says "Open moody.tools". The hook title is gone.

## Worth knowing

- `page.clock.install` alone lets fake time run on during every slow screenshot: a game recorded that way runs many
  times too fast. Call `page.clock.pauseAt` after it (`src/game/shoot.ts`).

## Not checked

- Nobody has heard or watched either video at speed: contact sheets and measurements only.
- `pre-commit` is not installed here. `codespell` and `ruff` passed; the TypeScript ran but was not type-checked
  or linted.

## Next

Fix any `fix` verdict first. Then V40 over a passed visualizer, then V31.

## Needs

- Gatekeeper: judge V38, V42, and the D01 stills.
- Sound designer: mix V38 and V42 once they pass.
- Launch lead: `media/stills/` is ready for the gallery's second slot; `README.md` there says how to name each picture.
- Editor: a V38 post must not quote 18 or 9 credits as a price.

## For Gus

Nothing.
