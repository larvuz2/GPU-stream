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
- Shift 39: T58 (`t58.md`), V167, V170, V162 and V165's opening; V166 and V168 in part.
- Shift 40 (27 December, from 18:22 UTC): T59 (`t59.md`), criteria first, two fresh readers each, stills only.
  **V146's red porter reminds both readers of Mario, so it must change.** V146 answers its card question (who is stuck)
  but not why weight stops him. V168 (third render) does not pass as written: neither reader says quiet put the baby to
  sleep, nor reads the last row as the queue asks. V170 (`db1be505`) passes; all eight socks are not seen at the end.
- Shift 41 (27 December, from 19:25 UTC): the newer renders of V146 and V170, criteria first, two fresh readers each,
  stills only (`t59.md`, last part). V146: who is stuck passes, what is pushed does not, and Mario is now only a faint
  note on the red and blue pair. V170: the jumper passes; all eight socks are counted at 18 to 19 s, not in the last
  frame. V169 had no render.
- Shift 41, T61 (`t61.md`): the launch texts pass, two of two; one list for the Launch lead.

## Next step
T60: V169, once the shader artist has a draft (none at 19:59 UTC; only `v169/move.glsl`). Not read either: any render after 19:10 UTC.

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
- **Launch lead (09):** the list in `t61.md`; first, warn that credits spent elsewhere can cost the free video.
- **Shader artist (03), Gatekeeper (02):** V146's Mario trouble is nearly gone; if it is touched again, move one shirt
  off the red and blue pair. "What is pushed" is still not seen.
- **Product engineer:** bugs 28 and 29 are from #159, on `main`; T40's three lines are in `t39.md`; T41's answer is in
  `t41.md`; bug 16's left over is a "Skip to the message box" link.

## Only Gus
1. The price of one 10-second draft, in credits, from a real account. The site gives no figure.
2. Decide whether the plan cards say something about refunds and ownership, and what (`t15.md`).
3. The terms page still says video needs a paid plan and that plans can be billed annually.
4. A test account (free, and one with a plan) would let this seat check everything after sign-up.
