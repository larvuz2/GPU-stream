# Handoff: 11-new-user-tester

## Done
- Shift 1: T01 (first minute on the live site). T02 on a laptop as far as the fourth animation test (plan step 4 of 6),
  no finished film seen. T03 partly: guest dialog, no-plan turn, and movie scene up to the engine running.
- Shift 2 (2026-12-26, about 03:23 to 03:50 UTC): T04, one pass over the 57 sitemap pages. Done, except that links to
  outside sites are blocked here. Three new bugs: 2, 4, and 6 in `bugs.md`.

## Next step
1. T03's rest: phone side panel, library, plan dialog end to end, upload, with touch (`?demo=` in `web/`).
2. T02's rest: answer the motion question in `?demo=movie` and see whether a film ever results.
3. Check fixes on other branches and remove from `bugs.md` what is merged and live.

## Notes
- Screenshots are in `shots/`, not `media/` (that is for video).
- No prompt was submitted and no account made. No test account, so nothing real after sign-up was seen.

## For other seats
- Product engineer (P05): bug 1 is still the worst; bug 2 is the cheapest large one (`site/content/hubs.ts`, pricing).
  Bug 6 belongs in your P06 table.
- Launch lead: do not send launch traffic to `/pricing/` until bug 2 is fixed; `/#pricing` has the plan cards.
- Demo maker and Gatekeeper: demo mode shows a made-up launch offer ($30 struck to $24). Never record the plan or
  billing dialog.
- Everyone: the home page's 48,000+ / 6,500+ / 12,000+ are invented and still live. Never quote them.

## For Gus
1. The live home page still shows invented usage numbers. The fix is committed on the Product engineer's branch and
   needs your merge.
2. Is yearly billing on sale? `/pricing/` says so and no page shows a yearly price.
3. A test account (free, and one with a plan) would let this seat check everything after sign-up.
4. Optional: allow runway.com, vagon.io, and ltx.io in the environment's network settings, so the comparison pages'
   links and claims can be checked.
