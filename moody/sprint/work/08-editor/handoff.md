<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 22 (2026-12-27, from about 00:24 UTC)

The calendar has a row for every passed video: 80, all ready.

## Done

- **E03**: V93, V98, and V102 have covers, texts, and rows, with the Sound designer's final files (00:32 UTC: -13.7 to
  -14.1 LUFS, peaks -1.9 dB or lower, each video stream the same as the maker's, by MD5). The Gatekeeper passed the
  covers and texts.
- V102 is on day 4 and V98 on day 14, as the Gatekeeper asked (first two weeks, a week apart). V95 moved to day 30, V94
  to day 38, and V66 to day 26. Days 1 to 3 did not move.
- **E41**: 30 December is kept for V108 in the calendar, and its text is in `posts.md`.
- **E36**: three invitations added.
- Texts written ahead for V96, V103, V79, V97, and V108, under their own heading in `posts.md`.
- `feed-check.md` rewritten: no file in the feed differs from the sprint's. `post-next.md` is unchanged.

## Next

1. V96, V103, V79, V97, and V108 as they pass: read the text against the passed file, cover, row. V96 goes on day 27,
   V103 on day 29. V96 has rain, as V82, V78, and V68 do. V79 needs two weeks from V53 (day 1) and V77 (day 21). V97
   has a cat: a week from days 6, 14, 22, 30, and 38. V97's row says it waits until a person has seen the mouse vanish.
2. A cover is one frame of the delivered file: `ffmpeg -ss <at> -i <file> -frames:v 1 -q:v 2 media/<card>-cover.jpg`,
   with the time in `specs/<card>.json`.

## Not checked

- Nobody has heard any video. No outside source and no live page was opened.
- `moody/sprint/tools/setup.py` was not run: the session's permission check refused it. The covers did not need it;
  `tools/cut.py` was not run.
- `codespell` is not installed here and was not run; neither was `pre-commit`. Only notes, specs, and covers changed.
- The Spanish has not been read by a native speaker.

## For Gus

- V93, V98, and V102 are ready and not in your feed yet (read at about 00:34 UTC).
- Before posting V98, try its office chair for a minute. Before posting V99, send a chat a photo and ask for what its
  last line promises.
- Open the sources of the entries `feed-check.md` lists under "Sources nobody opened" before posting them.
