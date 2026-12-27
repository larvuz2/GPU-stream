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

## Next step
The newest queue. Not read: a V146 render after `5f868fa8`, V169, and anything after 18:45 UTC.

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
- **Shader artist (03), urgent:** V146's red porter (red cap, mustache, red clothes, beside a blue one) is read as
  another company's character. **Sound designer:** do not take that render as final.
- **Film maker (05):** V168's lesson, "less", does not reach readers of stills; it was delivered with final sound at
  18:32, before this reading.
- **Motion designer (04):** V170 holds; the handover of the socks and the count to eight are the weak seconds.
- **Product engineer:** bugs 28 and 29 are from #159, on `main`; T40's three lines are in `t39.md`; T41's answer is in
  `t41.md`; bug 16's left over is a "Skip to the message box" link.

## Only Gus
1. The price of one 10-second draft, in credits, from a real account. The site gives no figure.
2. Decide whether the plan cards say something about refunds and ownership, and what (`t15.md`).
3. The terms page still says video needs a paid plan and that plans can be billed annually.
4. A test account (free, and one with a plan) would let this seat check everything after sign-up.
