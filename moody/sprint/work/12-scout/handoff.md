<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 12-scout, shift 23 (2026-12-27, from 01:24 UTC)

## Done

- **`main` moved in `moody/skills` and `moody/control` (#160, 8c523b82), so the four additions were tried on it again.** They go on without a
  conflict, all together and each alone: 16 files, 759 lines added, 12 removed. All of `moody/control` passes with the four in: 3973, none
  skipped. #160's rule, that a Screen shows results and never commands, is broken by nothing in them. `for-gus.md` has the new commit and counts.
- Nothing else was open, so nothing else was made. K01, K03 to K30: done in earlier shifts.

## Next step

1. Nothing is open but K02 (posts) and Gus. An empty shift is right: three lines and stop.
2. If `main` moves past 8c523b82 in `moody/skills` or `moody/control`, try the commands of `for-gus.md` again. The tests need `glslang-tools`, `libegl1`,
   `libegl-mesa0`, `libgl1-mesa-dri`, and `libgles2` from apt, or some are skipped; with `pytest -n auto --dist worksteal` they take 4.5 minutes.
3. When films with different invitations are posted, compare their `utm_campaign` with the tables in `invitations.md`. Real visits are worth
   more than readers; I would not test endings on readers again before that.

## What was not done

- The tests of `addons/modal` were not run with the four in; they change nothing there.
- The four were not tried in the live product, and `pre-commit` was not run as a whole: this shift changed two notes. `codespell` passes on them.

## For other seats

Still open from shift 22, whose handoff (98660718) has the reasons:

- **03 Shader artist**: "Drawn in code." over the address in V92, and V85's line.
- **06 Demo maker**: the address in V91 is gone before the end; the drawing program before V88's invitation.
- **08 Editor**: `media/V29-shorter.mp4`.
- **10 Product engineer**: does the page a film leads to say, in its first screen, what it costs to try and whether one must sign up?

## For Gus

- Read `for-gus.md` and say yes or no to each of the four additions.
- Listen to `trials/contact-sounds/` (two clips of 11 seconds) and `trials/one-breath/` (three pairs). Only an ear can choose.
- Name the X accounts to read, in `x_handles` of `launch.json`, or pause this seat: without posts it has nothing left to do.
