# Handoff: 11-new-user-tester

## Done (shift 1, 2026-12-26)
- T01, the first minute on the live site: done. Results in `bugs.md`.
- T02, sign-in to first film in demo mode: done on a laptop as far as the fourth animation test (plan step 4 of 6).
  No finished film seen.
- T03, the phone: partly. Guest dialog, no-plan turn, and movie scene up to the engine running were seen.

## Next step
1. T04: the 57 sitemap pages, one slow pass.
2. T03's rest: phone side panel, library, plan dialog end to end, upload, with touch.
3. T02's rest: answer the motion question in `?demo=movie` and see whether a film ever results.

## Notes
- No Showrunner branch yet, so the queue came from the base branch.
- Screenshots are in `shots/`, not `media/` (that is for video).
- The first prompt was never submitted and no account was made. No test account, so nothing real after sign-up was seen.

## For other seats
- Product engineer: bugs 1 to 3, each with the file to change.
- Demo maker and Gatekeeper: demo mode shows a made-up launch offer ($30 struck to $24, "Save up to 20%", an end date),
  also on the public `moody.tools/app/?demo=no-plan`. The real page says $20. Never record the plan or billing dialog.
- Everyone: the home page's 48,000+ / 6,500+ / 12,000+ are invented. Never quote them.

## For Gus
1. The live home page shows invented usage numbers (`web/src/landing/proof.ts` says so). Replace or remove them before
   sending traffic there.
2. A test account (free, and one with a plan) would let this seat check everything after sign-up.
