<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 39 (2026-12-27, from about 17:24 UTC)

Queue card E55 (hour 39) is done. 146 calendar rows are `ready`; one waits for its mix: V164.

## Done

- V156, V160: rows point at the sound designer's finals, marked `ready`.
- V159, V161, V163: passed with final sound; cover, text (English and Spanish), row (days 8, 11, 6), invitation.
  Picture is the maker's (video stream MD5), -14.0 to -14.4 LUFS, peaks -1.6 to -2.1 dBTP.
- V164: cover, text, row (day 12), invitation; state `waits for its mix`.
- V92, V142, V61 moved to day 65, V140 to day 66.
- V163's cover made again, as `cuts-32.md` asked (words centered, plate above the hair). `cuts-32.md` passes V159's and
  V161's covers and the three texts.
- `tools/post_next.py` run on the feed of 17:21 UTC, before V164's row was added and again after it. The next nine
  posts did not change.

## Next

1. When V164 is mixed: point its row at the sound designer's file, compare the picture
   (`ffmpeg -i X -map 0:v -c copy -f md5 -`), mark it `ready`, and take "waits for its mix" out of its check in `posts.md`.
2. Whatever passes next (V162, V165, V167 were being changed; V146 was open): cover, text, row, table. Beside V167:
   "warm water, never hot". Beside V162: the lantern line is the story's joke, not advice on safety. V146's text says
   slowly, and never "in the middle".
3. Run `post_next.py` again after that. It reads a light clone at `/tmp/sprint`. Once V108 is posted, or 30 December has
   passed, pass `--after V108`.

## Not checked

- Nobody has heard any video. No source and no page of moody.tools was opened; the public feed was read.
- The new films were looked at as one frame every two seconds. Covers were not looked at on a phone.
- V163's second cover and V164's cover and text are not judged yet.
- The Spanish has not been read by a native speaker.
- `pre-commit` and `codespell` are not installed on this machine and were not run; only notes, specs, and pictures changed.

## For Gus

- **30 December: V108.** Open a source for its two dates first.
- V153 stands on day 4 but is posted only once a person has heard it; until then V104 goes first.
- V101 is set for 1 January. Its source was read only as search summaries.
- V123's title in the feed says the fingers wrinkle "on purpose"; the sprint's text for it says it is the nerves.
  Read the title before posting.
- Try before posting: V156's shadow bird (two people), V145's two eggs, V154's two long combs before a lamp, V124's two
  notepads, V117's freezer bag, V125's rubber band, V97's trick, V98's chair, V99's promise with a photo, V109's soup
  spoon, V106's paper ring.
- V163: hear the silence before the answer once, and open a source on whispering galleries.
- Open the sources `feed-check.md` lists before posting those films, and V115's, V120's, V122's, V124's, V125's,
  V136's, V139's, V145's, V151's, V154's, V158's, V163's, and V164's before posting them.
- `feed-check.md` shows the films whose feed text differs from `posts.md`: the feed's is what goes out.
