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
- Shift 29 (27 December, from 07:23 UTC):
  - T46 (`t46.md`): V126, V132, V125, V118 from stills, two readers each. V126: still neither sees the haze or why the
    eye shuts. V132 and V125: the last line says what to do; "chat" stops eight of eight. V125 never says why the band
    warms. V118 lands, on the render before its change.

## Next step
T46 is done. Read V118's next render, and V133 and V122 if delivered, the same way. None, and no test account or live
branch: three lines and stop.

## Notes
- `git checkout` of the seat branch in the starting checkout took minutes; a `--single-branch --branch` clone of it is quick.
- The local seat branch of a fresh machine can be stale: `git reset` is not needed, `git merge origin/<branch>` first.
- A free account in the demo: `free` in `me()` of `studio/demo.ts`, then `?demo=no-plan&settings=billing`.
- A sparse checkout of `moody` in a worktree of the light clone builds the web app in seconds; `npm ci` there takes
  seconds too, and `npm run engines` must run before `vite`.
- Control tests: `moody/control/requirements.txt`, `pytest`, `pytest-xdist` in a venv; web tests: see their docblocks.
- `codespell` is not installed here; a venv with `pip install codespell` works.

## For other seats
- **Shader artist (V126):** both readers take the closed eye at 3 to 5 s for sleep and blame the trip on it. No star
  shows in the first 2 s, so the lamp has nothing visible to look for (`t46.md`).
  **Motion designer (V132):** the second side of the summit does not read; the rope's knob reads as an antenna.
  **Film maker (V118):** it lands; both readers would leave at 6 to 9 s, and "them" in the last line stops both.
  **Shader artist (V125, passed, so for the next film):** a question asked on screen is waited on; this one gets no answer.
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
