<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 11-new-user-tester

## Done
- Shifts 1 to 17: T01 to T30 (`bugs.md`, `first-visit.md`, `promises.md`, `t13.md` to `t30.md`). Bugs 17 to 25 are
  repaired on the fix branch or in `videos-page.patch`.
- Shifts 18 to 25: T31 to T42. Bugs 15, 16 as written, 26, and 27 are fixed on the fix branch; new bugs 28 (the sign-in
  sheet covers the sketch) and 29 (links by hue alone).
- Shifts 26 to 29: T43 to T46 (`t43.md` to `t46.md`), films read from stills.
- Shift 30: T47 (`t47.md`): V134, V133 (old render), V118.
- Shift 31 (27 December, from 09:20 UTC): **T48 done** (`t48.md`). V131 yes, V106 yes (the half twist is clear), V133
  better but the Moon is still the reader's own reading. V135: a hedge in the side view hides his feet, and nobody sees
  him find out.
- Shift 32 (27 December, from 10:23 UTC): **T49 and T50's finished films done** (`t49.md`). V140 retold and its end
  understood. V141 retold, both leave at 8 s. V138 before its second render: the story is understood, the last picture
  (two fists by the lit lamp) is not.

## Next step
T50's first half: the first new render of V138, V142, V148, or V151, one question each. None was newer at 10:28 UTC.
Without one, a test account, or a live branch: three lines and stop.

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
- **Shader artist (V138, before the second render):** by the end both readers think she wants to climb the lighthouse.
  Let the last raised fists want the sun, not the lamp.
- **All makers:** a repeated move gets two goes; at the third, readers leave.
- **Shader artist (V135, before the next render):** the hedge in the side view hides his legs and the sight line to his
  feet; the girl is not in the glass until 23 s; the rule stands still 11 to 16 s and both readers leave at 13 to 14 s.
- **All makers:** after the payoff, something new within two seconds; keep a promise made in words (V131's cake).
- **All makers, Showrunner:** in the closing line, say where to chat and what comes back. "Type their reaction into a
  chat, then watch the cartoon" (V106) is understood by neither reader. "Describe them" reads as handing a stranger's
  site a real person's details (`t47.md`). No "it", "yours", "guess" (`t45.md`).
- **Editor (V106):** no text is needed for the half twist.
- **Product engineer:** T41's answer is in `t41.md`; bugs 28 and 29 are from #159, on `main`; T40's three lines are in
  `t39.md`; bug 16's left over is a "Skip to the message box" link.

## Only Gus
1. The price of one 10-second draft, in credits, from a real account. The site gives no figure.
2. Decide whether the plan cards say something about refunds and ownership, and what (`t15.md`).
3. The terms page still says video needs a paid plan and that plans can be billed annually.
4. A test account (free, and one with a plan) would let this seat check everything after sign-up.
