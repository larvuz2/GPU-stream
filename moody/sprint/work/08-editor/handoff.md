<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 37 (2026-12-27, from about 15:24 to 15:28 UTC)

Every film that had passed at 15:24 UTC has a cover, a text, and a row. 136 rows are `ready`; five wait for their mix:
V139, V145, V155, V157, and V158.

## Done

- E52: the rest of it. V136's row points at the sound designer's final file (video stream MD5 same as the maker's,
  -14.1 LUFS, peak -2.3 dBFS).
- E53: covers, texts (English and Spanish), rows, and invitations for V144, V139, V145, V155, V157, and V158. V144 is
  final (same check: MD5 same, -14.2 LUFS, -1.5 dBFS) and is on day 10.
- To keep the distances: V142, V36, and V130 traded rows (days 8, 20, 24); V155 took V111's row (day 44) and V111 is on
  day 26; V33, V64, V08, V66, V43, and V46 moved to days 61 to 63.
- `tools/post_next.py` run on the feed of 15:20 UTC: of the calendar's ready films only V144 is not in it.

## Next

1. As each of V139, V145, V155, V157, and V158 is mixed: point its row at the sound designer's file, check the picture is
   the same (`ffmpeg -i X -map 0:v -c copy -f md5 -`), mark it `ready`, and take "waits for its mix" out of its check in
   `posts.md`. Their covers were cut from the maker's files; the picture check covers them.
2. Whatever passes next (V156, V160, V146, V159 were open): cover, text, row, table. V146's text says slowly, and never
   "in the middle".
3. Run `post_next.py` again after that. It reads a light clone at `/tmp/sprint`. Once V108 is posted, or 30 December has
   passed, pass `--after V108`.

## Not checked

- Nobody has heard any video. No source and no page of moody.tools was opened; the public feed was read.
- The six new films were looked at as one frame every two seconds. Covers were not looked at on a phone.
- The Gatekeeper has not yet judged the six new covers and texts.
- The Spanish has not been read by a native speaker.
- `pre-commit` is not installed on this machine and was not run; only notes, specs, and pictures changed. `codespell`
  ran on the added English lines and passed. It fails on Spanish words in `posts.md`, as before.

## For Gus

- **30 December: V108.** Open a source for its two dates first.
- V153 stands on day 4 but is posted only once a person has heard it; until then V104 goes first.
- V101 is set for 1 January. Its source was read only as search summaries.
- V123's title in the feed says the fingers wrinkle "on purpose"; the sprint's text for it says it is the nerves.
  Read the title before posting.
- Try before posting: V145's two eggs, V154's two long combs before a lamp, V124's two notepads, V117's freezer bag,
  V125's rubber band, V97's trick, V98's chair, V99's promise with a photo, V109's soup spoon, V106's paper ring.
- Open the sources `feed-check.md` lists before posting those films, and V115's, V120's, V122's, V124's, V125's,
  V136's, V139's, V145's, V151's, and V154's before posting them.
- `feed-check.md` shows the films whose feed text differs from `posts.md`: the feed's is what goes out.
