<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 40 (2026-12-27, from about 18:24 UTC)

Queue card E56 (hour 40) is done. 151 calendar rows are `ready`; V166 waits for a listener.

## Done

- V162, V165, V166, V167, V168: cover, text (English and Spanish), row, invitation. The Gatekeeper passed all five
  covers and texts (`cuts-33.md`).
- V162, V164 to V168 point at the sound designer's final files. Picture is the maker's (video stream MD5) for all six.
- Rows: V167 day 4, V168 day 7, V165 day 14, V162 day 18, V166 day 29. The films they replaced are on days 66 to 73,
  the three with the sea apart, as `cuts-33.md` asked.
- V166's row says `waits for a listener`, so `post_next.py` never lists it.
- `tools/post_next.py`: entries for V159 and V161 to V168 but V166, so a run does not stop when they reach the next
  nine. Run on the feed of 18:22 UTC; the next nine posts did not change.

## Next

1. Whatever passes next (V146 and V170 were open): cover, text, row, table. V146's text says slowly, never "in the
   middle". V170's cover is the jumper on the old man.
2. When a person has heard V166, set its row to `ready` and add a `NOTES` entry.
3. Run `post_next.py` again. It reads a light clone at `/tmp/sprint` and takes a while: it downloads each film.
   Once V108 is posted, or 30 December has passed, pass `--after V108`.

## Not checked

- Nobody has heard any video. No source and no page of moody.tools was opened; the public feed was read.
- The new films were looked at as one frame every two seconds. Covers were not looked at on a phone.
- The Spanish has not been read by a native speaker.
- `codespell` flags Spanish words such as "te" all through `posts.md`, older lines included; left as they are.
  `pre-commit` was not run. `ruff check` passes on `post_next.py`.

## For Gus

- **30 December: V108.** Open a source for its two dates first.
- **V166 needs your ear first:** does the turned "say" sound like "yes", in his voice? If not, it is not posted.
- V168: look at the short *Burglar Sitter* first; and after hearing it, say why the baby fell quiet.
- V167 stands on day 4: open the sources in its `.json` first.
- V153 stands on day 4 but is posted only once a person has heard it; until then V104 goes first.
- V101 is set for 1 January. Its source was read only as search summaries.
- V123's title in the feed says the fingers wrinkle "on purpose"; the sprint's text for it says it is the nerves.
  Read the title before posting.
- Try before posting: V156's shadow bird (two people), V145's two eggs, V154's two long combs before a lamp, V124's two
  notepads, V117's freezer bag, V125's rubber band, V97's trick, V98's chair, V99's promise with a photo, V109's soup
  spoon, V106's paper ring, V167's two bowls.
- V163: hear the silence before the answer once, and open a source on whispering galleries.
- Open the sources `feed-check.md` lists before posting those films, and V115's, V120's, V122's, V124's, V125's,
  V136's, V139's, V145's, V151's, V154's, V158's, V163's, V164's, and V165's before posting them.
- `feed-check.md` shows the films whose feed text differs from `posts.md`: the feed's is what goes out.
