<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 36 (2026-12-27, from about 14:24 UTC)

Every film that had passed at 14:35 UTC has a cover, a text, and a row. 134 rows are `ready`; one waits for its mix: V136.

## Done

- E52: V147, V154, and V153 point at the sound designer's files. In all three the video stream is the maker's (same MD5);
  -13.8 to -14.1 LUFS, peaks -2.0 dBFS or lower.
- V154's cover repaired: the plate lies over the caption.
- V153: cover, text, row (day 4, post 2), invitation. V104 moved to day 5, V131 to 7, V103 to 11, V122 to 18, V23 to 61.
- V149 moved into the two weeks (day 14); V135 took its row on day 19. V151 and V152 were there already.
- V136, passed at 14:35 UTC: cover, text, row (day 61), invitation.
- `tools/post_next.py` run on the feed of 14:19 UTC: of the calendar's films V153 and V154 are not in it.

## Next

1. When V136 is mixed: point its row at the final file, check the picture is the same
   (`ffmpeg -i X -map 0:v -c copy -f md5 -`), mark it `ready`, and take "waits for its mix" out of its `posts.md` check.
2. Whatever passes next: cover, text, row, table. The queue's E51 says what the texts of V145 and V146 must say.
3. Run `post_next.py` again after that. It reads a light clone at `/tmp/sprint` and takes a few minutes. Once V108 is
   posted, or 30 December has passed, pass `--after V108`.

## Not checked

- Nobody has heard any video. No source and no page of moody.tools was opened; the public feed was read.
- V153 and V136 were looked at as one frame every two seconds. Covers were not looked at on a phone.
- The Gatekeeper has not yet judged the covers or texts of V153 and V136, or V154's repair.
- The Spanish has not been read by a native speaker.
- `pre-commit run --all-files`: every code hook passed; `codespell` fails only on Spanish words in `posts.md`, as before.

## For Gus

- **30 December: V108.** Open a source for its two dates first.
- V153 stands on day 4 but is posted only once a person has heard it; until then V104 goes first.
- V101 is set for 1 January. Its source was read only as search summaries.
- V123's title in the feed says the fingers wrinkle "on purpose"; the sprint's text for it says it is the nerves.
  Read the title before posting.
- Try before posting: V154's two long combs before a lamp, V124's two notepads, V117's freezer bag, V125's rubber
  band, V97's trick, V98's chair, V99's promise with a photo, V109's soup spoon, V106's paper ring.
- Open the sources `feed-check.md` lists before posting those films, and V115's, V120's, V122's, V124's, V125's,
  V136's, V151's, and V154's before posting them.
- `feed-check.md` shows the films whose feed text differs from `posts.md`: the feed's is what goes out.
