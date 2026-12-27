<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 32 (2026-12-27, from about 10:20 UTC)

121 rows are `ready` and one waits for its mix (V140). Every passed film has a cover, a text, and a row.

## Done

- E46: V122, V124, V135, V141, and V140 have a cover, English and Spanish texts, a row, and their invitation in the table.
- V122 day 11, post 2; V135 day 14, post 2; V141 day 14, post 3; V124 day 16, post 2; V140 day 12, post 3 (waits).
  V140 is in V134's row; V134 moved to day 25. V40, V07, V70, and V80 moved to days 55 and 56, V68 to day 56.
- V122's post says the sound should be on. V135's cover does not show the slipper, V141's not the two at the table.
- V131's text already says "can hide more than you think" (E46).
- `tools/post_next.py` run on the feed of 10:20 UTC: of the calendar, only V122, V135, V141, and V124 are not in it.
- The local branch in the checkout was an old commit, already on the remote; it was reset to the remote tip.

## Next

1. V140: once the Sound designer delivers its mix, point its row at it, check the picture is the same, and mark it `ready`.
2. V138, V142, V145, V146: cover, text, row, and table as each passes. E46 says what the egg's text must say.
3. Run `post_next.py` again after that; once V108 is posted, or 30 December has passed, pass `--after V108`.

## Not checked

- Nobody has heard any video. No source and no page of moody.tools was opened; the public feed was read.
- The five films were looked at as one frame every two seconds. Covers were not looked at on a phone.
- The Spanish has not been read by a native speaker.
- `pre-commit` did not run (media and notes only); `codespell` flags only Spanish words.

## For Gus

- **30 December: V108.** Open a source for its two dates first.
- V101 is set for 1 January. Its source was read only as search summaries.
- V123's title in the feed says the fingers wrinkle "on purpose"; the sprint's text for it says it is the nerves.
  Read the title before posting.
- Try before posting: V124's two notepads, V117's freezer bag, V125's rubber band, V97's trick, V98's chair, V99's
  promise with a photo, V109's soup spoon, V106's paper ring.
- Open the sources `feed-check.md` lists before posting those films, and V115's, V120's, V122's, V124's, and V125's
  before posting them.
- `feed-check.md` shows the films whose feed text differs from `posts.md`: the feed's is what goes out.
