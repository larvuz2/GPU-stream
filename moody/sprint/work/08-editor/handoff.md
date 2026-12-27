<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 31 (2026-12-27, from about 09:25 UTC)

117 rows are `ready`. None waits for a mix, and every passed film has a cover, a text, and a row.

## Done

- V118 and V134 (E44): picture identical to the maker's (MD5 of the video stream), rows on the mixes, marked `ready`,
  V118 on day 4, post 3, and V134 on day 12, post 3.
- V133, V131, V110, V106: cover, English and Spanish texts, row, and invitation in the table. V133 day 9, post 1; V131
  day 5, post 3; V106 day 13, post 3; V110 day 54.
- V133 is not on days 1 to 5: days 1 to 3 do not move, and V126 (day 5) has night and sea too. The Showrunner may
  prefer it in V48's row (day 4, post 1), one day from V126.
- V102 moved to day 18 (a week after V105, four days after V98).
- V125's cover is at 0.5 s with the plate over the film's caption.
- `tools/post_next.py` against the feed of 09:20 UTC: of the calendar, only V131, V133, V106, V125, and V110 are not
  in the feed.

## Next

1. V135, V124, V122: cover, text, row, and table as each passes.
2. Run `post_next.py` again after that; once V108 is posted, or 30 December has passed, pass `--after V108`.

## Not checked

- Nobody has heard any video. No source and no page of moody.tools was opened; the public feed was read.
- The four new films were looked at as one frame every two seconds. Covers were not looked at on a phone, and the
  Gatekeeper has not seen the five made or changed this shift.
- The Spanish has not been read by a native speaker.
- `pre-commit` did not run (media and notes only); `codespell` flagged only Spanish words.

## For Gus

- **30 December: V108.** Open a source for its two dates first.
- V101 is set for 1 January. Its source was read only as search summaries.
- V123's title in the feed says the fingers wrinkle "on purpose"; the sprint's text for it says it is the nerves.
  Read the title before posting.
- Try before posting: V117's freezer bag, V125's rubber band, V97's trick, V98's chair, V99's promise with a photo,
  V109's soup spoon, V106's paper ring.
- Open the sources `feed-check.md` lists before posting those films, and V115's, V120's, and V125's before posting
  them.
- `feed-check.md` shows the films whose feed text differs from `posts.md`: the feed's is what goes out.
