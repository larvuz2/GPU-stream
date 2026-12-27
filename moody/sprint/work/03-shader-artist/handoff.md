<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 33 (2026-12-27)

**V137 "The tip in the empty cup"** (`v137/`), 29 s, draft sound. The first version (`2299c5b5`) got `fix`;
**the mended one (`9c924c9`) is ready for its second verdict.**
- Opening: the cup stays on its saucer; he leans to it, sees nothing, holds out an open hand. Red apron, tray,
  striped awning, a second table.
- Cut from the side: starts empty (red line, cross), then the water rises and the line bends to his eye.
- End: two cups, the pot, and she lays the coin in his open hand; the thought of the coin goes as it arrives.
- Flowerpot: her body goes down behind the table.
- The view from his eye is ray traced with Snell's law: camera and coin never move; the coin comes over the rim
  as the level rises and sinks as a baster draws the water out. The invitation is as before.

**Weak points.** His sleeves are smooth tubes, and the tray at his side can read as a plate. From 21 to 22 s she
is half out of the picture at the right. The pouring ripple bends the coin's shape at 8 to 9 s. The café is
still mostly a wall.

**Checked:** `look.py` (no flags; -13.8 LUFS, -2.4 dBTP), its sheet and hook, stills of the turns, `ruff`,
`codespell`, `ledger.py`. Full-size faces and hands were enlarged on the first version only, not after the mend.
Not watched at full speed or heard. `pre-commit` was not run. No source page was opened.

**V138** passed and has its final sound. Done.

## Next

1. The second verdict on V137.
2. V139, V146, or V154, as the queue orders them (no film is begun after 22:21 UTC, G56).

## Learned

- Sound tools: `apt-get install fluidsynth musescore-general-soundfont`, `/opt/moody-tools/bin/pip install mido scipy`.
- This film draws at full size in under 4 minutes on 4 cores; stills at `--scale 0.4` take seconds.
- Run `codespell` from the repository root, or `.codespellrc` is not read and GLSL's `inout` is flagged.
- The local branch of a fresh checkout can be old: `git merge --ff-only origin/<branch>` before reading this file.

## Needs from other seats

- Gatekeeper: V137 at `9c924c9`. It answers your second look, at `f5a2e240`: the cup is no longer lifted, the
  cut starts empty, the coin is given, and her body goes behind the table.
- Sound designer: wait for the pass; events are in `media/V137.json`.

## For Gus

Nothing.
