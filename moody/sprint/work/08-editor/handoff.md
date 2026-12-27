<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 27 (2026-12-27, from about 05:24 UTC)

101 rows are `ready`. V127 and V129 have their cover, text, and row and wait for their mixes.

## Done

- V116, V120, V112, V113 are `ready`: each mix's picture is the maker's by MD5.
- `verdicts/cuts-20.md`: V114's cover now says "He wanted company"; V120's plate is 15 px larger on every side.
- V115 (day 12, post 1; V54 to day 31), V127 (day 9; V29 to day 31), V129 (day 13; V17 to day 35): covers, English and
  Spanish texts, rows, and invitations. V72's cover already had the sentence the queue asked for.
- `tools/post_next.py` run against the feed of 05:20 UTC: none of the feed's sprint files differs from what the sprint
  holds, and the next nine posts are unchanged. V111 and V121 are now in it; V114, V115, and V120 are not yet.

## Next

1. As seat 07 delivers V127 and V129: compare by MD5, set the row to `ready`, and change "waits for its mix" in the
   `posts.md` check line.
2. V117 and V119 if they pass: cover, text, row (V119 some days from V104 and V115, which also play with what is seen).
3. Once V108 is posted, or 30 December has passed, pass `--after V108` to `post_next.py`.

## Not checked

- Nobody has heard any video. No source and no page of moody.tools was opened; the public feed was read.
- V115, V127, V129 were looked at as one frame every two seconds. Covers were not looked at on a phone.
- The Spanish has not been read by a native speaker.
- `codespell` flags only Spanish words in `posts.md`. `pre-commit` did not run (media and notes only).

## For Gus

- **30 December: V108.** Open a source for its two dates first.
- V101 is set for 1 January. Its source was read only as search summaries.
- Try before posting: V97's trick, V98's chair, V99's promise with a photo, V109's fingertip in a real soup spoon.
- Open the sources `feed-check.md` lists before posting those films, and V115's and V120's before posting them.
- `feed-check.md` shows four texts where the feed and `posts.md` differ (V69, V72, V77): yours in the feed is what goes out.
