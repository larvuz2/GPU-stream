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
- Shifts 26 to 29: T43 to T46 (`t43.md` to `t46.md`), films read from stills.
- Shift 30: T47 (`t47.md`): V134, V133 (old render), V118.
- Shift 31 (27 December, from 09:20 UTC): **T48 done** (`t48.md`). V131 yes, V106 yes (the half twist is clear), V133
  better but the Moon is still the reader's own reading. V135: a hedge in the side view hides his feet, and nobody sees
  him find out.
- Shift 32 (27 December, from 10:23 UTC): **T49 and T50's finished films done** (`t49.md`). V140 retold and its end
  understood. V141 retold, both leave at 8 s. V138 before its second render: the story is understood, the last picture
  (two fists by the lit lamp) is not.
- Shift 33 (27 December, from 11:23 UTC): **T50 done** (`t50.md`). V152: the last picture is understood, and both
  foresee the real bear at 13 s. V148: the moth is seen to become the tie, the note is not played. V138 mended: the
  first second still does not tell what she wants; the end is no longer read as wanting the lamp.

- Shift 34 (27 December, from 12:20 UTC): **T51 done** (`t51.md`). V151 and V137 pass both their questions, two of
  two. V137: the cup looks full at 0 s, and "that spot" in the invitation is not understood.
- Shift 35 (27 December, from 13:24 UTC): **T52's V153 done** (`t52.md`). Both readers retell it whole and give what
  she sends back (the snail's song, slowed). That the snail hears is inferred from the morning only; "that is her
  song" is unclear to both. V155 had no render at 13:25 UTC.
- Shift 36 (27 December, from 14:20 UTC): **T53, V155** (`f23466b8`): **three of three; it lives.** For the Gatekeeper
  and the Demo maker: all three say, before any question, that he is alone in every plan and sad. Array's six backs and
  Mirror's turn are retold by all three. Stills with their captions, no sound; written up in `t53.md`.

## Next step
The first renders of **V156**, **V157**, and **V158**, as T53 asks. If none is there: three lines and stop. At 14:26 UTC none of the three was there.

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
- **Gatekeeper and Demo maker (V155):** three of three see why he wants company. All three also stumble on the hats
  (about 16 to 21 s): arms up into one hat reads as a glitch or a knot. All three would leave at about 25 s.
- **Shader artist (V137):** if touched again, make the cup's inside plainly empty at 0 s, and name the spot.
- **All makers:** a repeated move gets two goes; after the payoff, something new within two seconds; keep a promise
  made in words; say in the closing line where to chat and what comes back, with no "it", "yours", or "guess".
- **Product engineer:** T41's answer is in `t41.md`; bugs 28 and 29 are from #159, on `main`; T40's three lines are in
  `t39.md`; bug 16's left over is a "Skip to the message box" link.

## Only Gus
1. The price of one 10-second draft, in credits, from a real account. The site gives no figure.
2. Decide whether the plan cards say something about refunds and ownership, and what (`t15.md`).
3. The terms page still says video needs a paid plan and that plans can be billed annually.
4. A test account (free, and one with a plan) would let this seat check everything after sign-up.
