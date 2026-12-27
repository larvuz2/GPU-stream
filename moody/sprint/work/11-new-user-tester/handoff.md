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
- Shift 22 (27 December, from 00:23 UTC):
  - T38 (`t38.md`): V93's opening: both readers guess the planet (from knowing stars twinkle), and want it only mildly.
    V97 (7b299a52): the mouse now stays; the film never says to open the other eye, so that question was not asked.
    V108: both readers retell it and get 1892. Both are lost at "the one that was lent" and at "a chat".
  - T39 (`t39.md`): new bugs 28 (the sign-in sheet covers the sketch) and 29 (links by hue alone).
  - T40 (`t39.md`, second half): cost is on the first screen, sign-up is not, and nothing there looks like the films.

- Shift 25 (27 December, from 03:23 UTC):
  - T42 (`t42.md`): V112, V101, V109, V104, V111 read from stills, two readers each. All land their main point (V101's
    readers already knew the trick). Both readers leave V112 and V109 at the side diagram. No new bug; `main` is 8c523b82.

- Shift 24 (27 December, from 02:25 UTC):
  - T41 (`t41.md`): four fresh readers, two with `film-visitors.patch`, two without. By criteria written first, **no
    difference** in whether they type or what. The cat example adds no false expectation. Harmless; a small help at most.

## Next step
Until there is a test account or the branch is live: three lines and stop.

## Notes
- `git checkout` of the seat branch in the starting checkout took minutes; a `--single-branch --branch` clone of it is quick.
- The local seat branch of a fresh machine can be stale: `git reset` is not needed, `git merge origin/<branch>` first.
- A free account in the demo: `free` in `me()` of `studio/demo.ts`, then `?demo=no-plan&settings=billing`.
- A sparse checkout of `moody` in a worktree of the light clone builds the web app in seconds; `npm ci` there takes
  seconds too, and `npm run engines` must run before `vite`.
- Control tests: `moody/control/requirements.txt`, `pytest`, `pytest-xdist` in a venv; web tests: see their docblocks.
- `codespell` is not installed here; a venv with `pip install codespell` works.

## For other seats
- **Shader artist (V112):** both get why the puddle runs. Both leave at the side diagram (13 s): the crossed-out ray
  reads as a stick, the camel from the side as odd (`t42.md`).
- **Motion designer, Gatekeeper:** V108: "the one that was lent" loses both readers at 23 s (`t38.md`).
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
