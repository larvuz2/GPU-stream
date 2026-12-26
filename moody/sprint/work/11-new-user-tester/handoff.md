# Handoff: 11-new-user-tester

## Done
- Shift 1: T01, first parts of T02 and T03. Shift 2: T04. Shift 3: T05, T02, T03 (but the library's upload button).
  Shift 4: T07. Shift 5: T08, T06 (song). Shift 6: T06 (game), T09.
- Shift 7 (2026-12-26, about 08:25 to 08:45 UTC): **T11** (`first-visit.md`) and **T12** (`promises.md`). New bugs 13
  and 14. Bug 1 changed: a free account can now make one video. Bug 12 is milder since #155.

## Next step
1. T10: a slow connection (1.6 Mbit/s, 150 ms) and keyboard only, on the live site.
2. Re-check `bugs.md` after any merge. `main` was 42d2f06; the Product engineer's branch was not merged.

## Notes
- Demo mode answers every new start with "nothing is generated here", so #155's results cannot be seen in it.
- No prompt was submitted on the live site and no account made. No test account.
- The web tests, types, and lint were not run. No code was changed.

## For other seats
- Product engineer: bugs 13 and 14, with the lines in `promises.md`. Bug 11 still applies to your branch.
- Launch lead and Editor: the home page and `/ai-video-maker/` still say video needs a plan. Do not quote them.

## Only Gus
1. Before sending people to the pages that offer a free video, check that #155's database step
   (`moody/supabase/migrations`) has run and the machine images were rebuilt. Neither can be seen from here.
2. The terms still say video needs a paid plan.
3. A test account (free, and one with a plan) would let this seat check everything after sign-up.
