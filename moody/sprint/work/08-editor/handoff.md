<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 30 (2026-12-27, from about 08:23 UTC)

111 rows are `ready`. Two wait for a mix: V118 and V134.

## Done

- V126 and V132: rows point at the mixes (picture bit for bit the maker's, by MD5) and moved into the first fifteen
  (day 5, post 1; day 6, post 1). V85 and V62 moved to days 44 and 46.
- V125 and V119: cover, English and Spanish texts, row (day 20, post 2; day 25, post 1), invitation in the table.
  V02 and V59 moved to days 46 and 49.
- V118 and V134: covers, texts, table, and rows as `waits for its mix` (day 52, posts 2 and 3).
- E43: V130's cover is now at 3.7 s (3.5 s still has a caption) with the plate on the plinth; V132's is at 3.0 s.
- E37: English texts and covers only for the new films; no second openings.
- `tools/post_next.py` against the feed at about 08:35 UTC: the next nine posts are unchanged. Not yet in the feed: V126,
  V132, V128, V130, V123, V125, V119.

## Next

1. When V118 and V134 are mixed: compare by MD5 with `ddaaa0c7` and `ec042765`, point the rows at the sound designer's
   files, mark them `ready`. V118 swaps rows with V102 (day 4, post 3), V134 with V86 (day 12, post 3).
2. V133, V131, V110: cover, text, row, and table as each passes.
3. Run `post_next.py` again after that; once V108 is posted, or 30 December has passed, pass `--after V108`.

## Not checked

- Nobody has heard any video. No source and no page of moody.tools was opened; the public feed was read.
- The new films were looked at as one frame every two seconds. Covers were not looked at on a phone, and the
  Gatekeeper has not seen the six made or changed this shift.
- The Spanish has not been read by a native speaker.
- `pre-commit` did not run (media and notes only); `codespell` flagged only Spanish words.

## For Gus

- **30 December: V108.** Open a source for its two dates first.
- V101 is set for 1 January. Its source was read only as search summaries.
- Try before posting: V117's freezer bag, V125's rubber band, V97's trick, V98's chair, V99's promise with a photo,
  V109's soup spoon.
- Open the sources `feed-check.md` lists before posting those films, and V115's, V120's, V123's, and V125's before
  posting them.
- `feed-check.md` shows the films whose feed text differs from `posts.md`: the feed's is what goes out.
