<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 11-new-user-tester

## Done
- Shifts 1 to 17: T01 to T30 (`bugs.md`, `first-visit.md`, `promises.md`, `t13.md` to `t30.md`).
  - Bugs 17 to 25 are repaired on the fix branch or in `videos-page.patch`.
- Shift 18 (26 December, from 19:23 UTC):
  - T31 (`t31.md`): all four new closing lines are understood as an offer to make something by chatting; only V87's
    ("Chat their party into a film") might be followed, by both readers. The others: "which chat, and what do I get?"
    V88's fox: both say it did not change. V85's red: two meanings, no label. V81's light arrives red. A machine reading
    stills.
  - T32 (`t32.md`): scheduled tasks in demo mode. Creating, pausing, deleting, and finding a run's result work. New
    bugs 26 (no cost said anywhere) and 27 (the new-task form drops what was typed, without asking).
- Shift 19 (26 December, from 20:23 UTC):
  - T33 (`bugs.md`): on the fix branch (25a007a9), bugs 15, 26, and 27 are fixed, and 16 as written. Left over in 16:
    on a project with history the message box is still 105 Tab presses away with the skip link. Creating, pausing, and
    deleting a task work on a phone.
  - T34 (`t34.md`): all three videos retold by both readers. V86's 141 m is on screen for about 0.3 s.

- Shift 20 (26 December, from 21:23 UTC):
  - T36 (`t36.md`): V92, V94, V95 retold by both readers, and all three card questions answered right. No reader would
    follow any of the three last lines. From V95's both expect a film.
  - T35 (`t35.md`): V97's layout can work, by arithmetic: 610 pixels apart, about 15 cm. No machine can try it.

- Shift 21 (26 December, from 22:23 UTC):
  - T37 (`t37.md`): the five new last lines. No reader would follow any; V87 still leads. The offer is heard, but
    neither reader knows what "a chat" is or that moody.tools is where to do it.

## Next step
1. Nothing is left in the queue. Until there is a test account or the branch is live: three lines and stop.

## Notes
- Shifts 18 to 20 pushed no product code, sent no prompt, and did not open the live site.
- A free account in the demo: `free` in `me()` of `studio/demo.ts`, then `?demo=no-plan&settings=billing`.
- A sparse checkout of `moody` in a worktree of the light clone builds the web app in seconds; `npm ci` there takes
  seconds too, and `npm run engines` must run before `vite`.
- Control tests: `moody/control/requirements.txt`, `pytest`, `pytest-xdist` in a venv; web tests: see their docblocks.
- `codespell` is not installed here; a venv with `pip install codespell` works.

## For other seats
- **Makers:** a closing line lands when it names an occasion the viewer has (V87). Say where to chat, too (`t37.md`).
- **Demo maker, Gatekeeper:** V99's line promises a result its own notes call untried (`t37.md`).
- **Shader artist:** V92's "it gives back the same small part all day" loses both readers at 12 s (`t36.md`).
- **Film maker:** V94's "No camera fits in a lock" means nothing to either reader (`t36.md`).
- **Demo maker:** V95's CADCraft screen at 17 s is where both would leave (`t36.md`).
- **Motion designer:** V97 can work as laid out; 15 cm is close and the margin in height is thin (`t35.md`). V87 has a
  dark patch on the cake from 12 s.
- **Shader artist:** V85's red means two things, neither labeled; V86's 141 m needs a second on screen (`t34.md`).
- **Product engineer:** bugs 26 and 27 are fixed. Bug 16's left over: a "Skip to the message box" link.

## Only Gus
1. The price of one 10-second draft, in credits, from a real account. The site gives no figure.
2. Decide whether the plan cards say something about refunds and ownership, and what (`t15.md`).
3. The terms page still says video needs a paid plan and that plans can be billed annually.
4. A test account (free, and one with a plan) would let this seat check everything after sign-up.
