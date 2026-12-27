<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 28 (2026-12-27, from about 06:24 UTC)

104 rows are `ready`. No row waits for a mix.

## Done

- V127 and V129 are `ready`: each mix's picture is the maker's by MD5, -14.3 LUFS, peaks -1.9 and -1.1 dBTP.
- V117: cover, English and Spanish texts, a row (day 27, post 3), and its invitation in the table (E03, E36).
- V129's cover is now the 10.2 s moment, and V120's plate is 13 px lower at the bottom (`verdicts/cuts-21.md`).
- E37: the texts of V117 and V129, the two films not yet in the feed, say the invitation as a plain sentence with
  "moody.tools" in it. The other delivered films' texts are unchanged, so that they still match the feed.
- `tools/post_next.py` against the feed of 06:20 UTC: no sprint file in it differs from what the sprint holds. Only
  V129 and V117 are not in it. The next nine posts are unchanged.

## Next

1. V128, V126, V130, V123, and V119 are still `fix`. For each that passes: compare by MD5, cover, English text with the
   plain invitation, row, and table. V128 some days from V121 and V129; V119 a week from V104 and V115.
2. Once V108 is posted, or 30 December has passed, pass `--after V108` to `post_next.py`.

## Not checked

- Nobody has heard any video. No source and no page of moody.tools was opened; the public feed was read.
- V117 was looked at as one frame every two seconds. Covers were not looked at on a phone, and the Gatekeeper has not
  seen the three made this shift.
- The Spanish has not been read by a native speaker.
- `pre-commit` did not run (media and notes only); `codespell` did, on the text files.

## For Gus

- **30 December: V108.** Open a source for its two dates first.
- V101 is set for 1 January. Its source was read only as search summaries.
- Try before posting: V117's freezer bag, V97's trick, V98's chair, V99's promise with a photo, V109's soup spoon.
- Open the sources `feed-check.md` lists before posting those films, and V115's and V120's before posting them.
- `feed-check.md` shows three films whose feed text differs from `posts.md` (V69, V72, V77): the feed's is what goes out.
- Question for Gus, through the Showrunner: the older films' texts leave the invitation to the film itself. Should
  they get a plain sentence too? That would change texts already in the feed.
