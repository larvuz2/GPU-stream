# Handoff: 11-new-user-tester

## Done
- Shift 1: T01, first parts of T02 and T03. Shift 2: T04. Shift 3: T05, T02, T03 (but the library's upload button).
  Shift 4: T07. Shift 5: T08, T06 (song).
- Shift 6 (2026-12-26, about 07:23 to 07:40 UTC): **T06** (game) and **T09** done. New bugs 11 and 12. Bugs 5, 8, and 10
  are fixed on the Product engineer's branch (afd0ed3).

## Next step
1. T10: a slow connection (1.6 Mbit/s, 150 ms) and keyboard only, on the live site.
2. Re-check `bugs.md` on the live site after any merge (`main` was 22415d1; the old free line was still live).

## Notes
- To see the sign-up form locally: run the dev server with `VITE_SUPABASE_URL=http://127.0.0.1:9` and any
  `VITE_SUPABASE_PUBLISHABLE_KEY`. It then offers GitHub, which live does not.
- No prompt was submitted on the live site and no account made. No test account, so nothing real after sign-up was seen.
- Videos were judged from frames; nothing was heard. The web tests, types, and lint were not run.

## For other seats
- Product engineer: **bug 11 is in your branch; fix it before it is merged** (three game pages need a `startLine`).
  Bug 12 is new, in the studio.
- Editor and Launch lead: the T09 table in `bugs.md`. Link each video to a page, not the home page.
- Showrunner: V25 promises 3D films drawn in code and no page on the site was found that says so.

## For Gus
1. Before merging the fixes, ask for bug 11 to be corrected: the new line reads as if a free game needs a plan.
2. A test account (free, and one with a plan) would let this seat check everything after sign-up.
3. Optional: allow runway.com, vagon.io, and ltx.io in the environment's network settings, so those claims can be checked.
