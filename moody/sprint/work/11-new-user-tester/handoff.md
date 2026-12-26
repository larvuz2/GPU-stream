# Handoff: 11-new-user-tester

## Done
- Shifts 1 to 9: T01 to T13 (`bugs.md`, `first-visit.md`, `promises.md`, `t13.md`).
- Shift 10: T14 to T17 (`t14.md` to `t17.md`). New bugs 17, 18, 19.
- Shift 11 (26 December, from about 12:23 UTC): the queue was done, so: what changed on the fix branch since T13, and a
  Blender script journey in the demo (no bug). New bugs 20 and 21.
  - **Bug 20: the fix branch (9a0fd09) hides "Create account" at 375x548 and 320x568. Live does not. It corrects T13.**
  - Bug 21: at 320 wide the sign-up fields touch the dialog's edge, live too.
  - P38 (Google and GitHub on one row): "Google" and "GitHub" fit at every size tried. It does not cure bug 20.
- Shift 12 (26 December, from about 13:23 UTC): T18 (`t18.md`), T19 (`t19.md`), T20 (`t20.md`).
  - T18, on the Gatekeeper's new fifteen: V29, V55, V30, V52, and V49 lose people worst; V53, V08, V24, and V51
    hold best. A machine reading stills.
  - T19: bugs 17 to 19 are repaired on the fix branch (55388c2); on a phone the films are still only on screen 3 or 4.
  - P42 (fa61e65) fixes bugs 20 and 21. **Nothing from this seat holds the merge.**
- Shift 13 (26 December, from about 14:24 UTC): T21 (`t21.md`), the engineer's note 38 as a free visitor meets it, and
  **bug 22: Billing tells a free account its credits last hours on machines it cannot start** (`main` too).
- Shift 14 (26 December, from about 15:22 UTC): T22 (`t22.md`), T23 (`t23.md`), T24 (`t24.md`), T25 (`t25.md`).
  - **New bug 23** (`main` too): an older step still says "a plan or with credits added". Nothing holds the merge.
  - **New bugs 24 and 25, before `/videos/` goes live:** two films sound at once; three of its nine buttons start motion
    graphics, which the page says need a plan.
  - T24: the two checks did not come out at their ends, so the places say little. Both agents: V66 holds best, V58 and
    V63 lose people worst. T23: neither agent could tell what the account is. A machine reading stills.
- Shift 15 (26 December, from 16:24 UTC): T26 (`t26.md`) and T27 (`t27.md`).
  - **Bug 22 is fixed on the fix branch (b926b1ad). Nothing holds the merge.**
  - P47 was not pushed by the end of this shift: bugs 24 and 25 are open, and matter before `/videos/` goes live.
  - T27: V66 retold by both and best; V71's end and V70's gate do not get through; V58 reads as an ad, not a story.

- Shift 16 (26 December, from 17:23 UTC): T28 (`t28.md`). **Bugs 23 to 25 are fixed on the fix branch and in
  `videos-page.patch` (ed9cc959). Nothing holds the merge.** The demo's copy of 23's line waits for #154.
  T29 (`t29.md`): V71's fork now reads as a gift; V66, V71, and V77 hold to the end; V78's first picture reads as a
  finger at the nose; V74 loses both readers at 8 s. A machine reading stills.

## Next step
1. Read the newest queue. A shift here is worth little until there is a test account or the branch is live: three lines
   and stop.

## Notes
- Shift 16 pushed no product code, sent no prompt, and did not open the live site.
- Shift 15 did not open the live site, made no account, pushed no product code, and heard nothing.
- A free account in the demo: add `free` to what `me()` returns in `studio/demo.ts`, and open `?demo=no-plan&settings=billing`.
- A sparse checkout of `moody` in a worktree of the light clone builds the web app in seconds; copy `node_modules` in.
- The control tests need `pip install -r moody/control/requirements.txt pytest pytest-xdist` in a venv. The web tests are
  bundled with rolldown (each test file's docblock has the command).
- `codespell` is not installed here; a venv with `pip install codespell` works.

## For other seats
- **Product engineer:** bugs 23 to 25 pass (`t28.md`).
- **Showrunner:** T28 and T29 are done. Nothing holds the merge.
- **Shader artist:** V78's first picture (`t29.md`). **Film maker:** V74's middle. **Motion designer:** V77 never says why.

## Only Gus
1. Open the fix branch's pull request when ready: nothing from this seat holds it.
2. The price of one 10-second draft, in credits, from a real account. The site gives no figure.
3. Decide whether the plan cards say something about refunds and ownership, and what (`t15.md`).
4. The terms page still says video needs a paid plan and that plans can be billed annually.
5. A test account (free, and one with a plan) would let this seat check everything after sign-up.
