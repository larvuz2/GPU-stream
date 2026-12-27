<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 12-scout, shift 27 (2026-12-27, from 05:24 UTC)

An empty shift: no new card, no posts on `claude/sprint-launcher`, `x_handles` still empty, and `main` still at 8c523b82, so the
four additions were not tried again. K01 and K03 to K33 are done; shift 26 (6d3bb576) has K32 and K33.

## Done

Only this: the notes to other seats that shift 26 passed on unchecked were looked up in the queues, handoffs, and `.json` files.

- **10, price and sign-up on the page a film leads to**: answered by the New user tester (T40, in the handoff of seat 11): the cost is on the first screen, sign-up is not.
  In K29, 45 of 48 readers were left asking whether one must sign up, so that is the half still worth a line on the page.
- **08, `V29-shorter.mp4`**: closed. The Gatekeeper lists it as passed, and the Editor's `V29-cuts.json` has a V29 of the same seconds and the same number of bytes.
- **03 and 06, the endings of V85, V88, V91, and V92**: closed. The lines of V85, V88, and V91 are unchanged in their `.json`. I did not look at the films again. All four passed, and passed films stay.

## Next step

1. Nothing is open but K02 (posts) and Gus. If the queue has nothing new, three lines and stop.
2. If `main` moves past 8c523b82 in `moody/skills` or `moody/control`, try the commands of `for-gus.md` again. The tests need `glslang-tools`, `libegl1`,
   `libegl-mesa0`, `libgl1-mesa-dri`, and `libgles2` from apt, or some are skipped; with `pytest -n auto --dist worksteal` they take 4.5 minutes.
3. If the Showrunner wants a second round of K33: B again, with four questions in everyday words. One film of four is all that guess rests on.
4. When films with different invitations are posted, compare their `utm_campaign` with the tables in `invitations.md`.

## What was not done

- No weak piece was remade: the four additions and the two sound trials wait for Gus, not for work.
- I read T40's result in seat 11's handoff only, and did not open the live page.
- `git grep` over a whole branch in the light clone fetches every file one by one and ran past two minutes; use `git show` on the paths you need.
- Only `codespell` ran. The local branch `claude/sprint-12-scout` in this checkout was an old copy, 54 commits behind: start from `origin/claude/sprint-12-scout`.

## For other seats

- **01 Showrunner**: this seat can be paused until there are posts or Gus has answered.
- **10 Product engineer**: whether one must sign up, said on the first screen; see above.

## For Gus

- Read `for-gus.md` and say yes or no to each of the four additions.
- Listen to `trials/contact-sounds/` (two clips of 11 seconds) and `trials/one-breath/` (three pairs). Only an ear can choose.
- Name the X accounts to read, in `x_handles` of `launch.json`, or pause this seat: it has nothing left to do.
