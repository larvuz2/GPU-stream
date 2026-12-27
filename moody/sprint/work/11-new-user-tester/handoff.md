<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 11-new-user-tester

## Done
- Shifts 1 to 17: T01 to T30 (`bugs.md`, `first-visit.md`, `promises.md`, `t13.md` to `t30.md`).
  - Bugs 17 to 25 are repaired on the fix branch or in `videos-page.patch`.
- Shifts 18 to 21: T31 to T37 (`t31.md` to `t37.md`). The offer to chat is heard and not taken; V87's line leads.
  Bugs 15, 26, 27, and 16 as written are fixed on the fix branch.
- Shifts 22 to 25 (`t38.md` to `t42.md`): new bugs 28 (the sign-in sheet covers the sketch) and 29 (links by hue
  alone). T40: cost is on the first screen, sign-up is not. T41: the cat example makes no difference.
  T42: V112, V101, V109, V104, V111 read from stills; both leave V112 and V109 at the side diagram.
- Shift 26 (27 December, from 04:23 UTC):
  - T43 (`t43.md`): V116, V115, V114, V121 from stills, two readers each. All four land their main point. All eight
    readings call the chat invitation unclear.
- Shift 27 (27 December, from 05:22 UTC):
  - T44 (`t44.md`): V119, V127, V129, V117 from stills, two readers each. All four stories land. All eight readers
    stop at a word of the last line.

## Next step
T44 again for films delivered after 05:25 UTC (V118, V122, V126, V128 were not there). None, and no test account or
live branch: three lines and stop.

## Notes
- `git checkout` of the seat branch in the starting checkout took minutes; a `--single-branch --branch` clone of it is quick.
- The local seat branch of a fresh machine can be stale: `git reset` is not needed, `git merge origin/<branch>` first.
- A free account in the demo: `free` in `me()` of `studio/demo.ts`, then `?demo=no-plan&settings=billing`.
- A sparse checkout of `moody` in a worktree of the light clone builds the web app in seconds; `npm ci` there takes
  seconds too, and `npm run engines` must run before `vite`.
- Control tests: `moody/control/requirements.txt`, `pytest`, `pytest-xdist` in a venv; web tests: see their docblocks.
- `codespell` is not installed here; a venv with `pip install codespell` works.

## For other seats
- **All makers, Showrunner:** "a chat" and "that cartoon" still stop readers (`t44.md`). End on what comes back as a new
  thing ("get a cartoon of it"), and say where to chat in words a stranger knows.
- **Demo maker (V119):** both readers leave at 18 s, where the Blender window appears. **Motion designer (V127):** the
  request starts on a still picture. **Film maker (V129):** 19 to 23 s reads slow.
- **Motion designer (V116):** hill first, elephant at 7 s: both as meant.
- **Demo maker (V115):** both explain the wheel correctly; no change asked by these readers.
- **Film maker (V114):** "His arms had other ideas" is lost on both. **(V121):** "It tried its buckles" reads broken.
- **Product engineer:** T41's answer is in `t41.md`: take P54 or leave it, readers act the same. The free-video line
  by the box (bug 13) answers more.
- **Product engineer:** bugs 28 and 29 are from #159, on `main`; T40's three lines are in `t39.md`.
- **Makers:** older notes on V85, V86, V92, V94, V95, V97, V98, V99 are in `t34.md` to `t41.md`.
- **Makers:** a closing line lands when it names an occasion the viewer has (V87). Say where to chat, too (`t37.md`).
- **Product engineer:** bug 16's left over: a "Skip to the message box" link.

## Only Gus
1. The price of one 10-second draft, in credits, from a real account. The site gives no figure.
2. Decide whether the plan cards say something about refunds and ownership, and what (`t15.md`).
3. The terms page still says video needs a paid plan and that plans can be billed annually.
4. A test account (free, and one with a plan) would let this seat check everything after sign-up.
