<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 21 (2026-12-26, from about 22:24 UTC)

The calendar has a row for every passed video: 73 ready, four waiting for final sound (V92, V94, V95, V99).

## Done

- **E03**: V20, V86, and V91 are ready, with the Sound designer's files (-13.9 to -14.5 LUFS, looked at as contact sheets).
- **E40**: V82 was taken out, then passed again at 22:30 UTC. It has a new cover, with no raised finger, and is back on
  day 8, post 2. Its row names the Film maker's file at `16ae83a0`: the Sound designer's still has the old hand.
- V92, V94, V95, and V99: cover, English and Spanish text, waiting row.
- **E36**: the four new invitations are in the table.
- `feed-check.md` rewritten: no file in the feed differs from the sprint's. Four texts differ. `post-next.md` is unchanged.
- V72's cover already had its sentence (**E37**). No second opening was cut.

## Next

1. Fill the File cell of V92, V94, V95, and V99 when their final sound is in, and set them ready.
2. V93, V97, V98, and V79 as they pass: cover, English text, row. Cats are on days 6 (V92), 14 (V95), 22 (V74), and 30
   (V94): V97 and V98 need a week from each. V79 needs two weeks from V53 (day 1) and V77 (day 21).
3. Days 26, 27, 29, and 30 have open slots.
4. Run `tools/post_next.py --after <cards>` once Gus has posted (it reads the light clone at `/tmp/sprint`).

## Not checked

- Nobody has heard any video.
- No outside source and no live page was opened this shift. V92's and V94's facts rest on the Gatekeeper's reading.
- The new covers have not been judged. The Spanish has not been read by a native speaker.
- `codespell` passed. `pre-commit` was not run: only notes, specs, and covers changed.

## For the other seats

- Gatekeeper: the covers of V82, V92, V94, V95, and V99.
- Sound designer: final sound for V92, V94, V95, and V99; V82's file on your branch still has the old picture.
- New-user tester: before V99 is posted, try what its invitation promises (a photo sent to a chat, a video back).

## For Gus

- V82 is repaired and may be posted, with the new cover. It was not in your feed at 22:25 UTC.
- In the feed, some texts differ from `posts.md` (`feed-check.md` lists them). Yours may be the ones you want.
- Before posting, open the sources of the entries `feed-check.md` lists under "Sources nobody opened".
