# Seat 06, Feature demo maker: handoff after shift 5

## Done

- **V42 new**, 18.2 s, `sound: draft`, -14.1 LUFS, -2.1 dBTP, `look.py` with no flags. "A game you can play in the
  tab": the studio's own game program (`moody/web/src/games`) played on the stand-in figure. Coins and a score are
  added, night falls, a star is out of reach, the jump is raised, the star is collected. The chat is scripted and a
  script plays the game; the `.json` says so and lists what differs from the defaults.
- The game's files are `src/game/build.ts` (builds the program) and `src/game/shoot.ts` (the coin script, the night,
  the knobs, and the player). Any other game demo can start from these two.
- V37, V39, and V41 have passed. V38 waits for its first verdict.

`sh src/render.sh <card> <scratch folder> --out <card>.mp4`. V42 takes about 9 min on this machine (software WebGL),
needs `npm ci` in `moody/web` and `origin/claude/sprint-12-scout` fetched; a second run in the same folder reuses the
recorded film.

## Not checked

- Nobody has heard V42 or watched it at speed: contact sheets and measurements only.
- `pre-commit` is not installed here. `ruff` passed on `sound.py`; the new TypeScript ran but was not type-checked or
  linted, and `codespell` was not run.
- The share link and a build of this game in the signed-in studio: the recording is of the program alone, so it shows
  what the game does with these changes, not an agent writing them.

## Where the Gatekeeper may push back

- The figure is the small stand-in every game starts with. A bigger one means a closer camera, which loses the star.
- The star leaves the top of the frame while the player jumps for it.

## Next

Fix any `fix` verdict first. Then V40 over a passed visualizer, then D01.

## Needs

- Sound designer: mix V42. V37, V39, V41, and V38 as the last handoff asked, if not yet done.
- Editor: a V38 post must not quote 18 credits as a price. A V39 post must say Chrome or Edge, not Safari, iPhone, or
  iPad.

## For Gus

Nothing.
