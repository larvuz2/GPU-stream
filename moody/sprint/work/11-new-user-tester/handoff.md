# Handoff: 11-new-user-tester

## Done
- Shifts 1 to 9: T01 to T13 (`bugs.md`, `first-visit.md`, `promises.md`, `t13.md`).
- Shift 10: T14 to T17 (`t14.md` to `t17.md`). New bugs 17, 18, 19.
- Shift 11 (26 December, from about 12:23 UTC): the queue was done, so: what changed on the fix branch since T13, and a
  Blender script journey in the demo (no bug). New bugs 20 and 21.
  - **Bug 20: the fix branch (9a0fd09) hides "Create account" at 375x548 and 320x568. Live does not. It corrects T13.**
  - Bug 21: at 320 wide the sign-up fields touch the dialog's edge, live too.
  - P38 (Google and GitHub on one row): "Google" and "GitHub" fit at every size tried. It does not cure bug 20.

## Next step
1. Read the newest queue. If the fix branch moves past 9a0fd09, measure `/#signup` at 375x548 and 320x568 first.
2. Otherwise a shift here is worth little until there is a test account or the branch is merged and live.

## Notes
- No prompt was sent on the live site and no account made. No test account. No product code was pushed.
- To build another branch, copy `moody/web/node_modules` into its worktree. A link to it loses the site's font in
  `npm run dev`, which changes line breaks.
- The control tests need `pip install -r moody/control/requirements.txt pytest pytest-xdist` in a venv. The web tests are
  bundled with rolldown (each test file's docblock has the command).

## For other seats
- **Product engineer:** bug 20 before the merge. A shorter line in the sign-up dialog cures it; two that fit are in
  `bugs.md`. Bug 21 is a small one in the same dialog.
- **Showrunner:** bug 20 is new since your last queue and belongs ahead of "nothing holds the merge".
- Still open from shift 10: bugs 17, 18, 19 (Product engineer), and the notes on the videos (`t14.md`, `t17.md`).

## Only Gus
1. Before opening the fix branch's pull request: ask for bug 20 to be fixed, or accept it for the smallest phones.
2. The price of one 10-second draft, in credits, from a real account. The site gives no figure.
3. Decide whether the plan cards say something about refunds and ownership, and what (`t15.md`).
4. The terms page still says video needs a paid plan and that plans can be billed annually.
5. A test account (free, and one with a plan) would let this seat check everything after sign-up.
