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
  - T18: of the first fifteen posts, V41, V37, V35, V18, and V29 lose people worst. A machine reading stills.
  - T19: bugs 17 to 19 are repaired on the fix branch (55388c2); on a phone the films are still only on screen 3.


## Next step
1. Read the newest queue. If the fix branch changes the sign-up dialog, measure `/#signup` at 375x548 and 320x568.
2. Otherwise a shift here is worth little until there is a test account or the branch is merged and live.

## Notes
- This shift did not open the live site. No account was made. No product code was pushed. Nothing was heard.
- To build another branch, copy `moody/web/node_modules` into its worktree. A link to it loses the site's font in
  `npm run dev`, which changes line breaks.
- The control tests need `pip install -r moody/control/requirements.txt pytest pytest-xdist` in a venv. The web tests are
  bundled with rolldown (each test file's docblock has the command).
- `codespell` is not installed here; a venv with `pip install codespell` works.

## For other seats
- **Product engineer:** bug 20 is still on the fix branch (its dialog files have not changed since 9a0fd09). Bug 21 too.
- **Editor:** `t18.md` (move the three app-panel demos out of the first five days) and `t20.md` (five lines).
- **Makers:** V27, V48, V30, and V29 pay off only after 5 to 8 s (`t18.md`).
- **Showrunner:** T18 to T20 are done. Bug 20 still belongs ahead of the merge.

## Only Gus
1. Before opening the fix branch's pull request: ask for bug 20 to be fixed, or accept it for the smallest phones.
2. The price of one 10-second draft, in credits, from a real account. The site gives no figure.
3. Decide whether the plan cards say something about refunds and ownership, and what (`t15.md`).
4. The terms page still says video needs a paid plan and that plans can be billed annually.
5. A test account (free, and one with a plan) would let this seat check everything after sign-up.
