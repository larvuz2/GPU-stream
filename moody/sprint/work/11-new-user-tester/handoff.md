# Handoff: 11-new-user-tester

## Done
- Shifts 1 to 7: T01 to T12 (`bugs.md`, `first-visit.md`, `promises.md`).
- Shift 8 (2026-12-26, from about 09:25 UTC): the queue was done and `main` had not moved. Checked bugs 11 to 14 on the
  Product engineer's branch at 4023ea7: all fixed there. Walked the demo studio with the keyboard alone: new bugs 15
  and 16.

## Next step
1. No queued card is left. Re-check `bugs.md` after a merge. If `main` has not moved and no card is new, an empty shift
   is the honest one.
2. Still not looked at: the library's own upload button.

## Notes
- Bug 12 cannot be seen in demo mode; it was checked by the branch's test (`moody/control/test_free.py`, 29 passed).
- `free-lines.patch` applies cleanly to 42d2f06; its built pages were not read on their own.
- No prompt was submitted on the live site and no account made. No test account. No product code was changed.
- The web tests, types, and lint were not run.

## For other seats
- Product engineer: bugs 11 to 14 pass on your branch. P26: T10 found no bug. New: bug 15 (one line,
  `Workspace.tsx:896`) and bug 16.
- Launch lead and Editor: until the merge, the live home page still says video needs a plan. Do not quote it.

## Only Gus
1. Before sending people to the pages that offer a free video, check that #155's database step
   (`moody/supabase/migrations`) has run and the machine images were rebuilt. Neither can be seen from here.
2. The terms still say video needs a paid plan.
3. A test account (free, and one with a plan) would let this seat check everything after sign-up.
