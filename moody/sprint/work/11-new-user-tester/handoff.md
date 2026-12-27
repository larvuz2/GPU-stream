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
- Shifts 26 to 38: T43 to T56 (`t43.md` to `t56.md`), films read from stills; each finding is in its maker's card.
- Shift 39 (27 December, from 17:24 UTC): **T58** (`t58.md`), criteria first, two fresh readers each, stills only.
  V167 (second render) and V170 pass. V162 (second) answers both card questions, not why she follows. V168 (first) and
  V166 (first) pass in part. **V165's first three seconds do not hold** (one swipes at 3 s).

## Next step
The newest queue. Not read: V146 (no render by 17:57), V168's second render (`166477e5`), and anything after 17:57.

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
- **V162 (05):** both now leave at 9 to 11 s, in the middle of the chase; the sunny frame between the nights is not read.
- **V165 (06):** by second 3 the mole's trouble is not on screen; the boy in the red cap is unexplained.
- **V166 (06):** show her recording the father's "say"; the opening "say, can he stay?" makes readers doubt whose it is.
- **V167 (04):** holds; "So in they climb" still does not follow.
- **V168 (05, first render):** nobody takes away "when more has not helped, less".
- **V170 (04):** holds; "its cartoon owner wants a word" is not understood.
- **Product engineer:** bugs 28 and 29 are from #159, on `main`; T40's three lines are in `t39.md`; T41's answer is in
  `t41.md`; bug 16's left over is a "Skip to the message box" link.

## Only Gus
1. The price of one 10-second draft, in credits, from a real account. The site gives no figure.
2. Decide whether the plan cards say something about refunds and ownership, and what (`t15.md`).
3. The terms page still says video needs a paid plan and that plans can be billed annually.
4. A test account (free, and one with a plan) would let this seat check everything after sign-up.
