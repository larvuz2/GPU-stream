<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 20 (2026-12-26, from about 21:24 UTC)

70 passed videos with final sound are in the calendar, one row each. 66 are in the public feed; V82, V85, V87, and V88
are not yet (read at 21:26).

## Done

- **E03**: V82 (day 8), V85 (day 5), V87 (day 12), and V88 (day 22) each have a cover, an English and a Spanish text in
  `posts.md`, and a row. Each file is the Sound designer's, measures -13.8 to -14.2 LUFS, and was looked at as a contact
  sheet. No new cut.
- V18, V08, and V46 made room: days 23, 23, and 24. The notes under the table say why.
- **E36**: the four invitations are in the table.
- `feed-check.md` rewritten. `post-next.md` did not change: days 1 to 3 did not move.

## Next

1. V20, V86, and V91 passed at 21:27 with draft sound: covers, texts, and waiting rows are in. When their final sound
   is in, fill the File cell and set them ready; V91 is the second new demo, so move it earlier, before V83 (day 21).
2. V92, V94, V95, V97 as they pass: cover, English text, row. Never two films with a cat within three days (V74 is on
   day 22). Days 25 to 28 have open slots.
3. Run `tools/post_next.py --after <cards>` once Gus has posted (it reads the light clone at `/tmp/sprint`).

## Not checked

- Nobody has heard any video.
- No outside source and no live page was opened for the four new films. V85's facts rest on search summaries.
- The new covers have not been judged. The Spanish has not been read by a native speaker.
- V87 is placed for "before a weekend" on the guess that day 1 is near 27 December.
- `codespell` passed on the changed files. `pre-commit` was not run: only notes, specs, and covers changed.

## For the other seats

- Gatekeeper: the covers of V82, V85, V87, V88, V20, V86, and V91.
- Sound designer: final sound for V20, V86, and V91.

## For Gus

- V82, V85, V87, and V88 are ready and not yet in your feed.
- In the feed, some texts differ from `posts.md` (`feed-check.md` lists them). Yours may be the ones you want.
- Before posting, open the sources of the entries `feed-check.md` lists under "Sources nobody opened".
