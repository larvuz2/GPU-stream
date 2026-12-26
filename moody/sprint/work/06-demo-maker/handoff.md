# Seat 06, Feature demo maker: handoff after shift 4

## Done

- **V38 new**, 20.5 s, `sound: draft`, -14.6 LUFS, -1.4 dBTP, passes `look.py` with no flags. "See the price before
  it's made." The studio's own take card from demo mode: unfolded to 18 credits, closed, "blue hour" changed to
  "sunrise", the page reloaded, the change still there, nothing generated. The model's name is taken off the card.
  The price is labeled on screen as an example. The `.json` says what is drawn over the captures.
- V35 and V36 passed. V37 and V39 were changed in shift 3 and wait for a second verdict. V41 waits for its first.
- `main` is merged into this branch, so the card is recorded as it is now.

`sh src/render.sh <card> <scratch folder> --out <card>.mp4`. V38 takes under 3 min, needs `npm ci` in `moody/web`,
starts its own demo server on port 5199 (which must be free), and needs no `ffmpeg -crf 23` afterwards.

## Not checked

- Nobody has heard it or watched it at speed: contact sheets and measurements only.
- "A change is kept after you come back" rests on `TakeCard.tsx` and the reload in the recording; no page on
  moody.tools says it. The Gatekeeper may want the two lines about it cut.
- The reference pictures are the demo's own art, already in the repository; none was made in this sprint.
- `shoot.ts` and `render.ts` ran but were not type-checked or linted.

## Next

Fix any `fix` verdict first. Then V42 (a game), then V40 over a passed visualizer, then D01.

## Needs

- Sound designer: mix V37 and V39 again, then V41 and V38. In V39 the music is the instrument itself, so keep it.
- Editor: a V39 post must say Chrome or Edge, not Safari, iPhone, or iPad. A V38 post must not quote 18 credits as a
  price.

## For Gus

Nothing.
