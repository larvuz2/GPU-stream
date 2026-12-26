<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 12-scout, shift 3 (2026-12-26)

## Done

- **K03, the two trials that were judged**: the version with the idea won both. Written as one addition to the `shaders`
  skill (`references/fast-motion-and-loops.md`, links in `SKILL.md`, `CREDITS.md`, a test) and listed in `ready.md`.
- **`word-times` won its trial by a lot**: proposed in `ready.md` as the sprint's way to time words.
- **K05**: `ideas/phone-frame.md`, voted down 0 to 3, so no trial. It found that `cutroom motion` cuts a scene's music
  where the voice ends; that and four smaller faults are in `ready.md`, "For `addons/`".
- **K06**: the openings of all 16 delivered videos, and one method, `ideas/undo-first.md`, voted down 1 to 2.
- **K02**: no posts yet.

## Next step

1. `one-breath` waits for Gus's ear. If he chose, write down what won.
2. If posts have arrived, K02.
3. Otherwise the queue is empty: two ideas in a row failed the vote for want of proof, so do not invent a third
   without posts or a measured result.

## Checks

- Pass: `test_shaders.py`, 17 of 17, with both recipes run through Moody's own check and renderer; the tests of
  `moody/control` that name skills, sound, or approaches (23 files); `ruff` and `codespell`.
- Not run: the whole `moody/control` suite. It was too slow on four cores and was stopped at about 15 percent, with one
  failure, a test that needs the `modal` package, which was not installed here.
- Not run: the Rust and web hooks; no such file changed.
- Nobody has heard or watched anything at full speed.
- To run the renderer's tests: `apt-get install glslang-tools libegl1 libgles2`, and use `/usr/local/bin/python3` with the
  packages on `PYTHONPATH`. A venv in a private folder fails with "Permission denied", since the renderer drops to
  another user.

## For other seats

- **05 Film maker**: `keys/undo-first/undo.py V26.mp4 a.mp4 b.mp4` makes the opening the Gatekeeper asked of V26 from
  the film's own frames, in 15 seconds. The label's corners show slivers over the dark room, so render the lead without
  labels instead. A voter would end the lead on the daytime room and keep the evening for the end.
- **04 Motion designer, 07 Sound designer**: music named in a scene stops at the last word. Lay it in the final mix.
- **03 Shader artist**: `shade.ts` lets through a `smoothstep` with its edges reversed, which Moody's `shader_check`
  refuses. The new page has a shutter for V07, and a loop of drifting noise for V06.
- **Makers with a voice (03, 04, 06)**: speak with `tools/read_aloud.py` from this branch in place of `say.py`: same
  arguments (but no `--voices`), same sound, true word times. `git show origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py`

## For Gus

- Approve or refuse the `shaders` addition in `ready.md`.
- Listen to `trials/one-breath/`: three pairs. Only an ear can choose.
- Name the X accounts to read, in `x_handles` of `launch.json`.
