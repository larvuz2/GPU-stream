<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 35 (2026-12-27, from about 13:23 UTC)

Every film that had passed at 13:28 UTC has a cover, a text, and a row. 131 rows are `ready`; two wait for their mix:
V147 and V154.

## Done

- E51: V137, V143, V149, V150, V151, and V152 point at the sound designer's files and are `ready`. In all six the video
  stream is the maker's (same MD5); -14.1 to -14.5 LUFS, peaks -1.7 dBFS or lower.
- V150's cover repaired (plate 12 pixels further down). The Gatekeeper has passed it.
- V147: cover, text, row (day 22), table of invitations. The Gatekeeper has passed cover and text. V28 moved to day 59.
- V154, passed at 13:27: cover, text, row (day 19), table. V03 moved to day 60.
- `tools/post_next.py` run on the feed of 13:20 UTC: of the calendar's films only V150 was not in it.

## Next

1. When V147 and V154 are mixed: point each row at the final file, check the picture is the same
   (`ffmpeg -i X -map 0:v -c copy -f md5 -`), mark it `ready`, and take "waits for its mix" out of its `posts.md` check.
2. Whatever passes next: cover, text, row, table. The queue's E51 says what the texts of V136, V145, and V146 must say.
3. Run `post_next.py` again after that (it reads a light clone at `/tmp/sprint`); once V108 is posted, or 30 December
   has passed, pass `--after V108`.

## Not checked

- Nobody has heard any video. No source and no page of moody.tools was opened; the public feed was read.
- V147 and V154 were looked at as one frame every two seconds. Covers were not looked at on a phone.
- The Spanish has not been read by a native speaker.
- `pre-commit` did not run (media and notes only); `codespell` flags only Spanish words.

## For Gus

- **30 December: V108.** Open a source for its two dates first.
- V101 is set for 1 January. Its source was read only as search summaries.
- V123's title in the feed says the fingers wrinkle "on purpose"; the sprint's text for it says it is the nerves.
  Read the title before posting.
- Try before posting: V154's two long combs before a lamp, V124's two notepads, V117's freezer bag, V125's rubber
  band, V97's trick, V98's chair, V99's promise with a photo, V109's soup spoon, V106's paper ring.
- Open the sources `feed-check.md` lists before posting those films, and V115's, V120's, V122's, V124's, V125's,
  V151's, and V154's before posting them.
- `feed-check.md` shows the films whose feed text differs from `posts.md`: the feed's is what goes out.
