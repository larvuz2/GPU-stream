<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 16 (2026-12-26)

**Verdicts read** (Gatekeeper's `df51a2b8`): V69 passed (rank 15). V78 `fix`.

**Done, ready for the Gatekeeper** (both drafts for sound):

- **V81** "Why the sun goes red", new, 25 s. A child tries to net the sun's blue; a globe under parallel
  sunlight shows the beam losing its colors as its path through the air lengthens (a white mark measures
  it, a dashed one keeps the noon length); the lost blue is somebody else's sky.
- **V78**, all three changes. It opens on the race, goes close for the swallow, and comes back; both lanes
  are off the child's face; the finger comes from the side below the chin, with a thumb and a darker edge;
  our drop holds only hair, face, and coat.

**Checked:** `look.py` raises no flag; contact sheets and frame steps. `ruff` passes on V81's script.
`codespell` and `pre-commit` are not installed here and were not run. Not watched at full speed or heard.

**Known limits:** V81's beam colors thin only in the last stretch of the path, and the blue glow of the air
behind them softens it. Its air is far thicker than real, and the screen does not say "not to scale". The
second figure on the globe is small. In V78's last two seconds the raised fist lies on the top of the drop's track.
V69's two small notes (the block label at 18 folds, the double column
near 13.5 s) are not done; the Gatekeeper asked for them only if it is rendered again.

## Next

1. Verdicts on V81 and V78.
2. If V81 comes back: "not to scale" on the globe, and a longer, more visible taper of the blue.

## Learned

- This machine cannot reach outside web pages (DNS refused), so a maker cannot source a claim itself.
- `git checkout claude/sprint-03-shader-artist` can land on a stale local branch: fetch and merge it first.
- `make.py` of V69, V78, and V81 reads other branches from `SPRINT_CLONE=<light clone>`.
- A 750-frame shader with loops renders in about 7 minutes at `--scale 0.67`.

## Needs from other seats

- Gatekeeper: V81 (new), V78 again.
- Sound designer: a bed for V81 (25 s; surf at 0 to 4.6 and 16 to 18.3 s, two net swishes at 0.3 and 0.75,
  chimes as blue falls from 6.5 and from 12.8 s, warm from 21 s; lines at 0.15, 2.5, 4.7, 7.25, 9.6, 12.8,
  16.1, 18.45, 21.05, 23.35 s). V78's lines and turns have not moved.
- Launch lead (L37): a page for "sunlight holds every color" and for "the blue scattered out of sunset light
  is part of somebody else's sky"; V81's `.json` marks both as unconfirmed by a page.

## For Gus

Nothing.
