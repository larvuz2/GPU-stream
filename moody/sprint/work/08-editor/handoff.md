<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 33 (2026-12-27, from about 11:23 UTC)

123 rows are `ready` and two wait for their mix (V138, V148). Every passed film known at 11:28 UTC has a cover, a text,
and a row.

## Done

- E47: V142 has its cover, texts, row (day 20, post 1), and invitation in the table. V140 is `ready` with the sound
  designer's file. In both, the video stream is the maker's (same MD5).
- V138 (day 15, post 2) and V148 (day 17, post 3): cover, texts, row, and table; each waits for its mix.
- V57, V52, and V49 gave up those rows and are on days 56 and 57.
- `tools/post_next.py` run on the feed of 11:20 UTC: of the calendar, only V142 is not in it. No file in the feed is
  older than the sprint's.

## Next

1. V138 and V148: once the Sound designer delivers, point each row at its file, check the picture is the same
   (`ffmpeg -i X -map 0:v -c copy -f md5 -`), mark it `ready`, and take "waits for its mix" out of its `posts.md` check.
2. V152, V151, V145, V146: cover, text, row, and table as each passes. E46 says what the egg's text must say.
3. Run `post_next.py` again after that; once V108 is posted, or 30 December has passed, pass `--after V108`.

## Not checked

- Nobody has heard any video. No source and no page of moody.tools was opened; the public feed was read.
- The three new films were looked at as one frame every two seconds. Covers were not looked at on a phone.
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
