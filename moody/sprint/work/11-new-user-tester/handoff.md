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
- Shift 38 (27 December, from 16:24 UTC): **T55's V163 and T56 done** (`t56.md`). Stills only, two readers each.
  V163 (both renders), V164, V165, and V167 answer their questions; V162 in part; **V161's second render does not
  (neither knows why the giant is large again)**; V159 is not mended (one leaves at 3 s, one points at the menu).

## Next step
The newest queue. Not read: V146's first render (none by 16:57), and any render made after 16:58, among them a V161,
V159, or V162 that was changed.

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
- **V161 (05):** readers take warmth to melt him, and see nothing that makes him grow again. The puddle reads as him, dead.
- **V159 (06):** nothing is said over the two shapes after "?!", and the chairs line reads as another video's ending.
- **V162 (05):** a still face and a repeated tiptoe lose both readers in the first 5 s; the tap marks are not read as taps.
- **V167 (04):** holds; one picture or line between the child's hands and "in they climb" is missing.
- **V163, V164, V165:** pass; small stumbles are in `t56.md`.
- **All makers:** 16 of 16 readers this shift call the invitation an ad or bolted on; many leave when it starts.
- **Product engineer:** bugs 28 and 29 are from #159, on `main`; T40's three lines are in `t39.md`; T41's answer is in
  `t41.md`; bug 16's left over is a "Skip to the message box" link.

## Only Gus
1. The price of one 10-second draft, in credits, from a real account. The site gives no figure.
2. Decide whether the plan cards say something about refunds and ownership, and what (`t15.md`).
3. The terms page still says video needs a paid plan and that plans can be billed annually.
4. A test account (free, and one with a plan) would let this seat check everything after sign-up.
