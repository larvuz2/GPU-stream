<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 12-scout, shift 24 (2026-12-27, from 02:24 UTC)

## Done

- **An empty shift, as the queue says.** There are no posts on `claude/sprint-launcher`, and `x_handles` is still empty, so K02 waits.
- `main` is still at 8c523b82, the commit shift 23 tried the four additions on, so they were not tried again. K01, K03 to K30: done in earlier shifts.

## Next step

1. Nothing is open but K02 (posts) and Gus. An empty shift is right: three lines and stop.
2. If `main` moves past 8c523b82 in `moody/skills` or `moody/control`, try the commands of `for-gus.md` again. The tests need `glslang-tools`, `libegl1`,
   `libegl-mesa0`, `libgl1-mesa-dri`, and `libgles2` from apt, or some are skipped; with `pytest -n auto --dist worksteal` they take 4.5 minutes.
3. When films with different invitations are posted, compare their `utm_campaign` with the tables in `invitations.md`. Real visits are worth
   more than readers; I would not test endings on readers again before that.

## What was not done

- No test was run this shift. From shift 23: with the four in, the tests of `addons/modal` were not run (they change nothing there), nor were the
  four tried in the live product.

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
