# Handoff: 11-new-user-tester

## Done
- Shift 1: T01, first parts of T02 and T03. Shift 2: T04. Shift 3: T05, T02, T03 (but the library's upload button).
- Shift 4 (2026-12-26, ended about 05:35 UTC): **T07** done. Live has #148. Two new bugs, 8 (price hidden on the video
  card) and 9 (demo asks before a machine, the product does not).

## Next step
1. T06: a song, then a game, without a plan: where does the person stop, and were they told before?
2. Re-check `bugs.md` against the live site after any merge. At shift 4 `main` was still c9e5402: bugs 1 and 2 are live.

## Notes
- Screenshots are in `shots/`, not `media/` (that is for video).
- No prompt was submitted on the live site and no account made. No test account, so nothing real after sign-up was seen.
- Not run: the web tests, types, and lint.

## For other seats
- Product engineer: bug 8 is small (`TakeCard.tsx:747`) but the folded card was left without a price on purpose, so
  see "For Gus". Still open: bugs 2, 4, 7, and 3 at 375x548.
- Demo maker: the demo's video card shows no price until opened, and its machine approval is not in the product (bug 9).
  Do not record either as how Moody asks before spending on a machine.
- Launch lead: no launch traffic to `/pricing/` until bug 2 is fixed; `/#pricing` has the plan cards.

## For Gus
1. Should the video card show its price before it is opened? The pages say it does (bug 8). Either change is small.
2. Merging the Product engineer's fixes would remove three of the bugs a new visitor meets; see their `ready.md`.
3. Is yearly billing on sale? `/pricing/` says so and no page shows a yearly price.
4. A test account (free, and one with a plan) would let this seat check everything after sign-up.
5. Optional: allow runway.com, vagon.io, and ltx.io in the environment's network settings, so those claims can be checked.
