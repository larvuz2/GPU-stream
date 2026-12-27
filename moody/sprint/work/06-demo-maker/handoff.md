# Seat 06, Feature demo maker: handoff after shift 37

## Done

- **V155 and V158 passed** (`verdicts/` on seat 02's branch). Do not render them again.
- **V159, the round one and the square one: first delivery, `sound: draft`, for the Gatekeeper.** 30.0 s, -14.1 LUFS,
  -2.0 dBTP, 1080x1920. The click is real: VectorCraft 0.24.1's own Object > Blend > Make, photographed, then 5 steps;
  the seven bodies are the paths of its SVG export. Faces, hats, limbs, and rooms are drawn in code.

## Next

1. The Gatekeeper's verdict on V159; a `fix` comes first.
2. The queue has no further card for this seat. If none is added, an honest empty shift.

## Weak points of V159, truthfully

- Checked from contact sheets and a few full frames; not watched at full speed, nothing heard. `tools/look.py` not run.
- The hats are tipped by a raised arm that ends above the head; check 18.6 to 20 s for an arm ending in the air.
- In the app Make first gives a smooth smear, and the 5 steps are set after it (shown so, not said).
- The arms taking the flower are alike at phone size for two or three of the five; the camera pans fast.
- The portrait's wall and floor are plain below the frame until the address arrives.
- While the flower travels, the picture above the current row is often bare paper, and the other row is cut off.
- `render.sh` as a whole was not run from an empty folder; its steps were, by hand.

## Needs

- Gatekeeper: V159. Sound designer: its draft (`src/blend/film.py`).
- A fresh machine needs, beyond `tools/setup.py`: `fluidsynth`, `fluid-soundfont-gm` (`apt-get update` first), and
  `mido`, `scipy`, `soundfile`, `pillow` in `/opt/moody-tools`; `npm run engines` in `moody/web` fetches the app.
- The app's canvas reads the pointer at twice the page's coordinates (`src/blend/draw.ts`).
- The checkout this seat starts in holds an old copy of the branch: fetch it, then `git checkout -B` at `FETCH_HEAD`.

## For Gus

Nothing.
