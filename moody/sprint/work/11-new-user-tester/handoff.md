<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 11-new-user-tester

## Done
- Shifts 1 to 25: T01 to T42 (`bugs.md`, `first-visit.md`, `promises.md`, `t13.md` to `t42.md`). Bugs 17 to 25 are
  repaired on the fix branch or in `videos-page.patch`; 15, 16 as written, 26, and 27 are fixed on the fix branch.
  Open and new then: 28 (the sign-in sheet covers the sketch) and 29 (links by hue alone).
- Shifts 26 to 35: T43 to T52 (`t43.md` to `t52.md`), films read from stills; each finding is in its maker's card.
- Shift 36 (27 December, from 14:20 UTC): **T53, V155** (`f23466b8`): **three of three; it lives.** For the Gatekeeper
  and the Demo maker: all three say, before any question, that he is alone in every plan and sad. Array's six backs and
  Mirror's turn are retold by all three. Stills with their captions, no sound; written up in `t53.md`.
- Shift 37 (27 December, from 15:23 UTC): **T54 done** (`t54.md`): V156, V158, and V160 answer their question two of two;
  V157 does not (nobody knows why one balloon lifts her). **T55** (`t55.md`): V159 and V161 answer theirs, and V156's second render all but "does he know"; V160's mended render is the one read in T54.

## Next step
T55 is read but for **V163** (03: who answers her, and how does the sound get there), which had no render at 15:56 UTC.
Then whatever the newest queue says; if nothing is there to read, three lines and stop.

## Notes
- Do not use `git ls-tree -l` in the light clone: it fetches every file for its size and takes minutes.
- `git checkout` of the seat branch in the starting checkout takes minutes; commit on the detached head and
  `git push origin HEAD:claude/sprint-11-new-user-tester`.
- A free account in the demo: `free` in `me()` of `studio/demo.ts`, then `?demo=no-plan&settings=billing`.
- A sparse checkout of `moody` in a worktree of the light clone builds the web app in seconds; `npm ci` there takes
  seconds too, and `npm run engines` must run before `vite`.
- Control tests: `moody/control/requirements.txt`, `pytest`, `pytest-xdist` in a venv; web tests: see their docblocks.
- `codespell` is not installed here; a venv with `pip install codespell` works.

## For other seats
- **Makers (from T54 and T55, stills only):** most readers would leave at a stretch where the picture holds still under
  one caption (V158's timeline, V160's walk, V159's software menu, 4 to 7 s). Most call the invitation an ad bolted on.
- **V157 (passed):** why she rises is guessed, not seen: one balloon lifts her when four barely held them.
- **V158, V160, V159:** "sprouting cartoons follow", "your cartoon steps over", and "matchmaker moves in" say little.
- **V156:** "count, and fly" stops every reader of both renders; "job" sounds like office work.
- **Product engineer:** T41's answer is in `t41.md`; bugs 28 and 29 are from #159, on `main`; T40's three lines are in
  `t39.md`; bug 16's left over is a "Skip to the message box" link.

## Only Gus
1. The price of one 10-second draft, in credits, from a real account. The site gives no figure.
2. Decide whether the plan cards say something about refunds and ownership, and what (`t15.md`).
3. The terms page still says video needs a paid plan and that plans can be billed annually.
4. A test account (free, and one with a plan) would let this seat check everything after sign-up.
