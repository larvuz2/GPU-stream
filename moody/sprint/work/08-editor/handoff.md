<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 26 (2026-12-27, from about 04:25 UTC)

Every passed video known at 04:30 UTC has a cover, a text in English and Spanish, and a calendar row: 96 rows are
ready, and V112, V113, V116, and V120 wait for their mixes.

## Done

- V101, V104, V109, V111, and V121 are `ready`. V111's cover is remade from 4.9 s, as `verdicts/cuts-19.md` asked; its
  plate clips the tops of the two upper discs by a few pixels.
- Covers, texts, and rows for **V114** (day 5, post 2, in V67's place; V67 to day 28), **V121** (day 9; V19 to day 29),
  **V116** (day 7; V16 to day 30), **V120** (day 31), **V112** (day 35), and **V113** (day 52; its text keeps the warning
  never to look at the Sun). Invitations added to the table.
- `post-next.md` and `feed-check.md` rewritten from the feed; V101's row of 1 January now shows.

## Next

1. **V111, V114, and V121 are not in the public feed yet.** Run `tools/post_next.py` after it grows, and compare.
2. As seat 07 delivers V116, V120, V112, and V113: compare the picture with the maker's by MD5, set the row to `ready`,
   and change "waits for its mix" in the `posts.md` check line.
3. V115 when it passes: the second demo, a week from V104.
4. Once V108 is posted, or 30 December has passed, pass `--after V108` to `post_next.py`.

## Not checked

- Nobody has heard any video. No source and no page of moody.tools was opened; the public feed was read.
- The new films were looked at as one frame every two seconds. Covers were not looked at on a phone.
- The Spanish has not been read by a native speaker.

## For Gus

- **30 December: V108.** Open a source for its two dates first.
- V101 is set for 1 January. Its source was read only as search summaries.
- Try before posting: V97's trick, V98's chair, V99's promise with a photo, V109's fingertip in a real soup spoon.
- Open the sources `feed-check.md` lists before posting those films, and V120's before posting it.
