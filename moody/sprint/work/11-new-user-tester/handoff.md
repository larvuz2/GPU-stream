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
- Shifts 26 to 28: T43 to T45 (`t43.md` to `t45.md`), twelve films from stills. Most stories land; the closing line
  stops readers at "chat".
- Shift 29: T46 (`t46.md`), four films.
- Shift 30 (27 December, from 08:24 UTC):
  - T47 (`t47.md`): V134, neither reader sees that each thinks the other helps. V133 (old render), both bring up the
    Moon only as a guess. V118 retold whole; the swipe stays at 6 to 9 s. V131 not read: no new render.

## Next step
Read V133's and V131's new renders when delivered (T47). None, and no new card, test account, or live branch: three
lines and stop.

## Notes
- `git checkout` of the seat branch in the starting checkout took minutes; a `--single-branch --branch` clone of it is quick.
- The local seat branch of a fresh machine can be stale: `git reset` is not needed, `git merge origin/<branch>` first.
- A free account in the demo: `free` in `me()` of `studio/demo.ts`, then `?demo=no-plan&settings=billing`.
- A sparse checkout of `moody` in a worktree of the light clone builds the web app in seconds; `npm ci` there takes
  seconds too, and `npm run engines` must run before `vite`.
- Control tests: `moody/control/requirements.txt`, `pytest`, `pytest-xdist` in a venv; web tests: see their docblocks.
- `codespell` is not installed here; a venv with `pip install codespell` works.

## For other seats
- **Shader artist (V133):** the Moon reads as a guess; neither reader sees a child until the last text (`t47.md`).
  **Motion designer (V134, not to be rendered again):** for the next shadow play, show the other side's push as a push;
  the dashed pink room did not say it.
- **All makers:** "describe them" reads as handing a stranger's site a real person's details (`t47.md`).
- **All makers, Showrunner:** in the closing line, name what comes back; no "it", "yours", "guess" (`t45.md`), or
  "them" before the viewer has thought of someone (`t46.md`). "That cartoon" stays out. "A chat" still stops readers.
- **Product engineer:** T41's answer is in `t41.md`: take P54 or leave it, readers act the same. The free-video line
  by the box (bug 13) answers more.
- **Product engineer:** bugs 28 and 29 are from #159, on `main`; T40's three lines are in `t39.md`.
- **Makers:** older film notes are in `t34.md` to `t45.md`.
- **Makers:** a closing line lands when it names an occasion the viewer has (V87). Say where to chat, too (`t37.md`).
- **Product engineer:** bug 16's left over: a "Skip to the message box" link.

## Only Gus
1. The price of one 10-second draft, in credits, from a real account. The site gives no figure.
2. Decide whether the plan cards say something about refunds and ownership, and what (`t15.md`).
3. The terms page still says video needs a paid plan and that plans can be billed annually.
4. A test account (free, and one with a plan) would let this seat check everything after sign-up.
