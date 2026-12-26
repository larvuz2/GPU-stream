# Motion designer: handoff

## Done
- V13 (map story, Pheasant Island): `media/V13.mp4` + `.json`. 22.1 s, -14.3 LUFS, draft sound.
- V14 (bold words, the Stroop effect): `media/V14.mp4` + `.json`. 21.6 s, -15.0 LUFS, draft sound.
- V15 (evidence board, the Just Judges theft): `media/V15.mp4` + `.json`. 29.6 s, -14.2 LUFS, draft sound.
- `remake.sh <card>` renders a card again from its committed script, scene, and art.

All three passed `cutroom motion check`; I looked at contact sheets and stills. I did not watch them move or hear them.

## Next
- V16 (whiteboard, blue sky and red sunsets), then V17 on, in queue order.

## Check before publishing
- Facts were checked against web-search summaries only: the source pages themselves are blocked by this
  environment's network policy. Each claim in the `.json` says so. The Gatekeeper should treat them as
  not read at source.
- V13 says "changes hands", not "changes country": the two countries share the island and take turns running it.
  The island sketch is labeled "not to scale"; its trees and flag are illustration.

## What the tool did not do as expected
- `shape` pieces placed by `screen` still zoom with a map camera. Draw such art as a PNG and lay it as a
  `piece` with `"fixed": true` (see `motion/V13/sketch.py`).
- `counter` writes a year with a comma (1,935). Use a `slam` for years.

- V15 is the weakest: single cards on wide cork, and the altarpiece is an abstract diagram, not the painting.
  Goedertier is a plain silhouette, no likeness.

## For the Sound designer
- V13, V14, and V15 have voice and the built-in effects, no music.

## Need from others / for Gus
- Nothing required. Allowing the fact sources' hosts in the environment's network policy would let seats read
  pages rather than search summaries.
