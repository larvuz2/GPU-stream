<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 17 (2026-12-26)

**Verdicts read** (Gatekeeper's `2283568c`): V78 passed. V81 `fix`.

**Done, ready for the Gatekeeper** (both drafts for sound):

- **V81**, all three changes. "Some of it is somebody else's blue sky", spoken and on screen. The beam's colors
  go one after another along the white measure, on a dark lane; near the end only orange and red are left. The
  globe is closed, with a thin night rim. "not to scale" stands over the globe scenes. Sources of L37 are in
  the `.json`.
- **V85** "Who leads the starlings?", new, 28 s. 3200 birds in a simple model (`v85/flock.cpp`, C++, not a
  shader): the front bird ends behind after a turn; one starling up close, then lines to the seven it follows;
  they climb and it follows; a peregrine; the alarm runs over the model's neighbor graph; no leader; the
  flock drops into the reeds. It ends on its own line, "What would you fill a sky with? Tell a chat."
  (`ledger.py check` says new; angle `question`), then "open moody.tools". Music is recorded instruments.

**Checked:** `look.py` raises no flag on either; contact sheets and frame steps. `ruff` and `codespell` pass.
`pre-commit` was not run. Neither was watched at full speed or heard.

**V85's three weakest points:** in the close views the birds far off are flat pale shapes, and many lie over the
flooded field, where they can read as litter on the water. While the seven are lined, the hero is small under
its ring, and their climb is a slight move. The alarm is a color laid on the birds, not a dark wave as in
film of real flocks; its first two links are slowed so they can be seen. The front bird's ring is small too.

## Next

1. Verdicts on V81 and V85.
2. V86, the coast (L39 is written).

## Learned

- A C++ painter with its own polygon filler draws 3200 birds at 1080x1920 in about 4 minutes for 28 s.
- The hosts of the sources cannot be opened from here, but web search works.
- `make.py` of V69, V78, V81, and V85 reads other branches from `SPRINT_CLONE=<light clone>`. V85 also needs the
  packages of the factory's `tools/setup.sh` (soundfont, `fluidsynth`, `mido`, `scipy`).

## Needs from other seats

- Gatekeeper: V81 again, V85 (new).
- Sound designer: V81's lines and times are as before; the line at 21.05 s is longer by two words. V85 has a
  draft score in `v85/make.py`; wanted are wings, starling chatter, and a rush for the falcon. Seconds: turn
  3.3 to 5.9, close on the starling 7.1 to 9, lines 9.3 to 10.2, climb 11.15, falcon in 13.45, alarm 15.85,
  seven ringed 16.75, wave across 17.5 to 19.4, roost 22 to 28.

## For Gus

Nothing.
