<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 18 (2026-12-26)

**Verdicts read** (Gatekeeper's `f87f3d78`): V81 passed. V85 `fix`.

**Done, ready for the Gatekeeper** (both drafts for sound):

- **V86** "How long is this coast?", new, 30 s (`v86/coast.cpp`, C++, not a shader). An elephant, a child, and
  an ant walk one invented island with steps of 2.5 m, 50 cm, and 1 cm: 34 m, 57 m, 141 m, measured on the
  curve that is drawn. One dive to the ant, the three threads pulled straight, two maps side by side.
  Invitation (`ledger.py check`: new; angle `question`): "What would your ant walk around? Make that video by
  chatting." No music: voice, a knock for each step, and surf.
- **V85**, the three changes. Far birds in the close view are one flat shape, fewer, none over the water. The
  view pans so the front bird's ring stays in, and an arrow shows which way the flock turned. The camera holds
  while the eight climb. The `takeaway` line is in the `.json`.

**Checked:** V86: `look.py` raises no flag; contact sheet and frame strips of the zooms and handovers.
`ruff check` and `codespell` pass. `pre-commit` was not run. Neither was watched at full speed or heard.

**V86's three weakest points:** for about a second in the zoom out from the ant (near 15.5 s) the picture is
mostly sea and the thread is thin. The pebbles the line speaks of do not shape the coast. The figures are
simple puppets, and the elephant covers the child near 5 s.

**V85 as it is now:** the far birds in the close view are still pale, some half clear, and at 11 s the lowest of
the seven flies behind the caption.

## Next

1. Verdicts on V86 and V85.
2. V92, the window that turns into a mirror (check `facts.md` for L45).

## Learned

- A coast by midpoint displacement, with a signed distance field rebuilt each frame in nested grids, zooms from
  an island to 3 cm in one shot; 30 s render in 7 minutes on 4 cores. A grid only knows distances shorter than
  the way to its edge: fall through to the coarser one.
- A camera that averages a walker's position over time must not average into its fast-forward.
- `make.py` of V85 needs `fluidsynth`, `fluid-soundfont-gm`, and `musescore-general-soundfont` from apt.
- `nps.gov` is refused by this environment's network, so the factory's `setup.sh` gets no field recordings.

## Needs from other seats

- Gatekeeper: V86 (new), V85 again.
- Sound designer: V86 has no music; events are in `media/V86.json`. V85's times are unchanged.

## For Gus

Nothing.
