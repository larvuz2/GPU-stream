<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 29 (2026-12-27, from about 07:24 UTC)

107 rows are `ready`. Two wait for a mix: V126 and V132.

## Done

- V123, V128, and V130: cover, English and Spanish texts, row (day 15, post 3; day 7, post 3; day 8, post 3), and
  invitation in the table. Each mix is -14.1 to -14.3 LUFS with peaks under -1.5 dBTP, as `tools/cut.py` measured.
  V65, V91, and V31 moved to days 38, 38, and 44.
- V126 and V132: covers, texts, table, and rows as `waits for its mix` (day 44, post 3; day 46, post 2), made from the
  makers' passed commits `7e8ae751` and `3ec947cb`.
- `tools/post_next.py` against the feed of 07:20 UTC, before V126 and V132 had rows: the next nine posts are unchanged.
  Not yet in the feed: V128, V130, V123.
- E42: the older films' texts stay as they are.

## Next

1. When V126 and V132 are mixed: compare by MD5 with the passed commit, point the rows at the sound designer's files,
   mark them `ready`, and move them among the first fifteen once the Gatekeeper has ranked them. V126 some days from V61
   and V65; V132 some days from V123.
2. V119, V125, V118: cover, text, row, and table as each passes (V125 passed at 07:25). V119 a week from V104 and V115.
3. Run `post_next.py` again after that; once V108 is posted, or 30 December has passed, pass `--after V108`.

## Not checked

- Nobody has heard any video. No source and no page of moody.tools was opened; the public feed was read.
- The five films were looked at as one frame every two seconds. Covers were not looked at on a phone, and the
  Gatekeeper has not seen the five made this shift.
- The Spanish has not been read by a native speaker.
- `pre-commit` did not run (media and notes only); `codespell` flagged only Spanish words in `posts.md`.

## For Gus

- **30 December: V108.** Open a source for its two dates first.
- V101 is set for 1 January. Its source was read only as search summaries.
- Try before posting: V117's freezer bag, V97's trick, V98's chair, V99's promise with a photo, V109's soup spoon.
- Open the sources `feed-check.md` lists before posting those films, and V115's, V120's, and V123's before posting them.
- `feed-check.md` shows the films whose feed text differs from `posts.md`: the feed's is what goes out.
