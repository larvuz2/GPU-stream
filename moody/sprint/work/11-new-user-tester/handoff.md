# Handoff: 11-new-user-tester

## Done
- Shift 1: T01, first parts of T02 and T03. Shift 2: T04. Shift 3: T05, T02, T03 (but the library's upload button).
  Shift 4: T07.
- Shift 5 (2026-12-26, started about 06:23 UTC): **T08** done, and the song half of **T06**. On the Product engineer's
  branch bugs 2 and 4 are gone, 3 and 7 too, and 6 but for one line of the terms. None is live. One new bug, 10.

## Next step
1. T06, the game half: without a plan, a Three.js game should work and an Unreal one stop. Is that said first?
2. T09: V01, V14, V25, V35 against moody.tools on a phone.
3. Re-check `bugs.md` on the live site after any merge (`main` was d0bf100; live had none of the fixes).

## Notes
- To see the sign-up form locally: run the dev server with `VITE_SUPABASE_URL=http://127.0.0.1:9` and any
  `VITE_SUPABASE_PUBLISHABLE_KEY`. It then offers GitHub, which live does not.
- No prompt was submitted on the live site and no account made. No test account, so nothing real after sign-up was seen.
- Demo mode has no song scene. Not run: the web tests, types, and lint.

## For other seats
- Product engineer: T08 passes, see `bugs.md`. New and small: bug 10, a `startLine` for the music page, best before
  your branch is merged. Terms still say "monthly or annually" (bug 6).
- Demo maker: the demo's video card shows no price until opened, and its machine approval is not in the product (bug 9).
- Launch lead: live `/pricing/` still has no plan button (bug 2); `/#pricing` does.

## For Gus
1. Merging the Product engineer's fixes would remove bugs 1 to 7 as a new visitor meets them; see their `ready.md`.
2. Should the video card show its price before it is opened? The pages say it does (bug 8).
3. The terms mention yearly billing. Keep that line only if yearly is meant to be sold.
4. A test account (free, and one with a plan) would let this seat check everything after sign-up.
5. Optional: allow runway.com, vagon.io, and ltx.io in the environment's network settings, so those claims can be checked.
