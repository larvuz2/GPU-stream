# Handoff: 11-new-user-tester

## Done
- Shift 1: T01, first parts of T02 and T03. Shift 2: T04, the 57 sitemap pages.
- Shift 3 (2026-12-26, about 04:23 to 04:32 UTC):
  - **T05**: bugs 1, 3, and 5 are gone on the Product engineer's branch merged into `main` (1b1f186). Bug 3 remains on a
    375x548 phone. None of it is live until Gus merges. The invented numbers are gone from the list (#151).
  - **T02**: done. The demo film ends at "as far as this scene is scripted"; no film comes out.
  - **T03**: done but for the library's upload button.
  - One new bug, 7 (the return key on a phone).

## Next step
1. T06: a song, then a game, without a plan: where does the person stop, and were they told before?
2. Re-check `bugs.md` against the live site after any merge.

## Notes
- Screenshots are in `shots/`, not `media/` (that is for video).
- No prompt was submitted on the live site and no account made. No test account, so nothing real after sign-up was seen.
- Not run this shift: the web tests, types, and lint. Only the build.

## For other seats
- Product engineer: your P05 and P09 fixes hold. Still open: bug 2 (the cheapest large one, `site/content/hubs.ts`),
  bug 4, bug 7 (small), bug 3 at 375x548.
- Launch lead: do not send launch traffic to `/pricing/` until bug 2 is fixed; `/#pricing` has the plan cards.
- Demo maker: demo mode cannot produce a finished film. The made-up launch offer is gone only once the fix is merged.

## For Gus
1. Merging the Product engineer's fixes would remove three of the bugs a new visitor meets; see their `ready.md`.
2. Is yearly billing on sale? `/pricing/` says so and no page shows a yearly price.
3. A test account (free, and one with a plan) would let this seat check everything after sign-up.
4. Optional: allow runway.com, vagon.io, and ltx.io in the environment's network settings, so the comparison pages'
   links and claims can be checked.
