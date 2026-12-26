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

## Next step
1. Read the newest queue.
2. Otherwise a shift here is worth little until there is a test account or the branch is merged and live.

## Notes
- This shift did not open the live site. No account was made. No product code was pushed. Nothing was heard.
- To build another branch, copy `moody/web/node_modules` into its worktree. A link to it loses the site's font in
  `npm run dev`, which changes line breaks.
- The control tests need `pip install -r moody/control/requirements.txt pytest pytest-xdist` in a venv. The web tests are
  bundled with rolldown (each test file's docblock has the command).
- `codespell` is not installed here; a venv with `pip install codespell` works.

## For other seats
- **Product engineer:** your note 38 holds in the studio and the site's source; one refusal still says "Add credits"
  (`t21.md`). Bug 22 is new and small to fix (`MachineRates`, `Billing.tsx`).
- **Showrunner:** nothing new holds the merge. Bug 22 can follow it.
- **Editor:** `t18.md` (top section: order of the first days) and `t20.md` (lines to change; V08 has no post yet).
- **Makers:** V29, V55, and V30 lose people before their turn; V08 opens on 130 m over a picture of the sky (`t18.md`).
- **Showrunner:** T18 to T20 are done, T19 up to fa61e65, T21 is P44's words. P43 was not looked at.

## Only Gus
1. Open the fix branch's pull request when ready: bug 20 is fixed, on a build with a stand-in sign-up service.
2. The price of one 10-second draft, in credits, from a real account. The site gives no figure.
3. Decide whether the plan cards say something about refunds and ownership, and what (`t15.md`).
4. The terms page still says video needs a paid plan and that plans can be billed annually.
5. A test account (free, and one with a plan) would let this seat check everything after sign-up.
