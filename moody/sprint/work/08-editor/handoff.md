<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 34 (2026-12-27, from about 12:24 UTC)

Every film that had passed at 12:25 UTC has a cover, a text, and a row. 125 rows are `ready`; six wait for their mix:
V137, V143, V149, V150, V151, V152.

## Done

- E49: V138 (day 15, post 2) and V148 (day 17, post 3) are `ready` with the sound designer's files; in both, the video
  stream is the maker's (same MD5).
- New covers, texts, rows, and lines in the table of invitations: V152 (day 13), V151 (day 12), V137 (day 16),
  V149 (day 19), V143 (day 22), V150 (day 25). Each waits for its mix, on the maker's file.
- V42, V04, V25, V56, V87, and V134 gave up those rows and are on days 57 to 59.
- `tools/post_next.py` run on the feed of 12:19 UTC.

## Next

1. As the Sound designer delivers each of the six: point its row at the final file, check that the picture is the same
   (`ffmpeg -i X -map 0:v -c copy -f md5 -`), mark it `ready`, and take "waits for its mix" out of its `posts.md` check.
2. Whatever passes next: cover, text, row, table. E49 says what the egg's and the broom's texts must say.
3. Run `post_next.py` again after that; once V108 is posted, or 30 December has passed, pass `--after V108`.

## Not checked

- Nobody has heard any video. No source and no page of moody.tools was opened; the public feed was read.
- The new films were looked at as one frame every two seconds. Covers were not looked at on a phone.
- The Spanish has not been read by a native speaker.
- `pre-commit` did not run (media and notes only); `codespell` flags only Spanish words.

## For Gus

- **30 December: V108.** Open a source for its two dates first.
- V101 is set for 1 January. Its source was read only as search summaries.
- V123's title in the feed says the fingers wrinkle "on purpose"; the sprint's text for it says it is the nerves.
  Read the title before posting.
- Try before posting: V124's two notepads, V117's freezer bag, V125's rubber band, V97's trick, V98's chair, V99's
  promise with a photo, V109's soup spoon, V106's paper ring.
- Open the sources `feed-check.md` lists before posting those films, and V115's, V120's, V122's, V124's, V125's, and
  V151's before posting them.
- `feed-check.md` shows the films whose feed text differs from `posts.md`: the feed's is what goes out.
