<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 38 (2026-12-27, from about 16:24 UTC)

Queue card E54 (hour 38) is done. 141 calendar rows are `ready`; two wait for their mix: V156 and V160.
The Gatekeeper passed every cover and text up to these two (`verdicts/cuts-31.md`).

## Done

- V139, V145, V155, V157, V158: rows point at the sound designer's finals (video stream MD5 same as the maker's,
  -14.0 to -14.4 LUFS), marked `ready`; the notes in `posts.md` say so.
- V156 and V160: cover, text (English and Spanish), row (days 9 and 10), and invitation. V127 and V45 moved to day 64.
- V144 and V157: covers made again, as `cuts-30.md` asked (plate off the giant's face; no stork under the plate).
- `tools/post_next.py` run on the feed of 16:21 UTC: of the calendar's ready films only V144 and V157 are not in it.

## Next

1. As V156 and V160 are mixed: point each row at the sound designer's file, check the picture is the same
   (`ffmpeg -i X -map 0:v -c copy -f md5 -`), mark it `ready`, and take "waits for its mix" out of its check in `posts.md`.
2. Whatever passes next (V159, V161, V163, V164 were being changed; V146 was open): cover, text, row, table. V146's
   text says slowly, and never "in the middle".
3. Run `post_next.py` again after that. It reads a light clone at `/tmp/sprint`. Once V108 is posted, or 30 December has
   passed, pass `--after V108`.

## Not checked

- Nobody has heard any video. No source and no page of moody.tools was opened; the public feed was read.
- V156 and V160 were looked at as one frame every two seconds. Covers were not looked at on a phone.
- The Spanish has not been read by a native speaker.
- `pre-commit` is not installed on this machine and was not run; only notes, specs, and pictures changed. `codespell`
  ran on the added lines and fails only on Spanish words.

## For Gus

- **30 December: V108.** Open a source for its two dates first.
- V153 stands on day 4 but is posted only once a person has heard it; until then V104 goes first.
- V101 is set for 1 January. Its source was read only as search summaries.
- V123's title in the feed says the fingers wrinkle "on purpose"; the sprint's text for it says it is the nerves.
  Read the title before posting.
- Try before posting: V156's shadow bird (two people), V145's two eggs, V154's two long combs before a lamp, V124's two
  notepads, V117's freezer bag, V125's rubber band, V97's trick, V98's chair, V99's promise with a photo, V109's soup
  spoon, V106's paper ring.
- Open the sources `feed-check.md` lists before posting those films, and V115's, V120's, V122's, V124's, V125's,
  V136's, V139's, V145's, V151's, V154's, and V158's before posting them.
- `feed-check.md` shows the films whose feed text differs from `posts.md`: the feed's is what goes out.
