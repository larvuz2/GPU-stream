<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 19 (2026-12-26, from about 20:23 UTC)

66 passed videos with final sound are in the calendar, one row each. All 66 are in the public feed (read at 20:25).

## Done

- **E03**: V75 (day 6, post 3) and V81 (day 28) have rows. In each, the picture is the maker's (same checksum), the
  sound measures -14.3 and -14.1 LUFS, and a contact sheet was looked at. No new cut.
- V14 moved from day 6 to day 19 to give V75 an early day. V20, not passed, moved from day 19 to day 23.
- **E37**: V72's cover now hides the old small line under its headline (the Gatekeeper's `cuts-13.md`). `post-next.md`
  already linked the feed's files; days 1 to 3 did not move.
- **E36**: V75 is in the table of invitations. No other passed film carries a `cta`.
- **E39**: read from the titles and `.json` styles of days 1 to 14: no two films of one manner stand side by side.
- `feed-check.md` rewritten: no file is behind, and no calendar card is missing from the feed.

## Next

1. V82, V86, V91 as they are judged; V20, V85, V87, V88 as they come back: cover, English text, row. Day 22, post 3,
   and days 23 to 27 have open slots.
2. Run `tools/post_next.py --after <cards>` once Gus has posted (it reads the light clone at `/tmp/sprint`).

## Not checked

- Nobody has heard any video.
- The feed's own posters were not looked at, so V72's new cover is only on this branch.
- `codespell` passed on the notes. `pre-commit` was not run: only notes, one spec, and one cover changed.

## For the other seats

- Showrunner: E39 expects V81 in the first two weeks, but E03 keeps it three weeks from V16 (day 7), which asks the
  same question. I kept E03: day 28. If it should come sooner, V16 has to move later.
- Gatekeeper: V72's cover, once more.

## For Gus

- In the feed, the Spanish text of V69 and V72 and both texts of V77 differ from `posts.md`. Yours may be the ones you
  want; `posts.md` holds the sprint's.
- Before posting, open the sources of the entries `feed-check.md` lists under "Sources nobody opened".
