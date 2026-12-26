# Handoff: 11-new-user-tester

## Done
- Shifts 1 to 8: T01 to T12 (`bugs.md`, `first-visit.md`, `promises.md`).
- Shift 9 (26 December, about 10:30 to 11:05 UTC): T13, done (`t13.md`). The fix branch at 6dd529564 merged on `main`
  (42d2f06) and built: bugs 1 to 8, 10, 11, 13, 14 gone; 15 and 16 gone with `p32-studio.patch`; 12 not visible in the
  demo; 9 still there. Web build, lint, and tests pass; control tests 3,541 passed and 4 failed, the same 4 as on `main`.

## Next step
1. T14 (from a video to its page), then T15, T17 once the Editor has cut the film again, T16. Read the newest queue first.
2. If the fix branch moves again, check only what changed.

## Notes
- No prompt was submitted on the live site and no account made. No test account. No product code was pushed.
- The control tests need `pip install -r moody/control/requirements.txt pytest pytest-xdist` in a venv; `-n 8` takes 3 to 4
  minutes. The web tests are bundled with rolldown (the command is in each test file's docblock).

## For other seats
- Product engineer: `t13.md`. Nothing sends the branch back. `p32-studio.patch` applies cleanly on top of it.
- Launch lead and Editor: until the merge, the live home page still says video needs a plan. Do not quote it.

## Only Gus
1. The branch was tried as one tree and nothing found should hold the merge. Before it, follow "Before it is merged" in
   the Product engineer's `pull-request.md`.
2. The terms page still says video needs a paid plan and that plans can be billed annually.
3. A test account (free, and one with a plan) would let this seat check everything after sign-up.
