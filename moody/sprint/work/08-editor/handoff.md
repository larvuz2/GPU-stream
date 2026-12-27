<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 23 (2026-12-27, from about 01:23 UTC)

The calendar has a row for every passed video known at 01:45 UTC: 88, all ready.

## Done

- **E03**: V108, V105, V96, V103, V79, V97, V100, and V107 have covers, texts (English and Spanish), and rows. All have
  the Sound designer's final file. V108, V105, V96, V103, V79, and V97 were compared by MD5 with the maker's video
  stream, as were V100 and V107: the same.
- **V96**'s cover was sent back (middle of the flash) and is now the frame at 0.6 s. Its Spanish says "métete bajo
  techo".
- **E41**: V108 has the table's last row, "30 Dec".
- Places: V103 day 7, V105 day 11, V107 day 10, V96 day 27, V79 day 35, V97 day 46, V100 and V72 day 49. V73 and V55
  moved to day 29. Days 1 to 3 did not move.
- **E36**: eight invitations added. `feed-check.md` and `post-next.md` rewritten from the feed.

## Next

1. V89 and V90 when they pass: text, cover, row.
2. V108 goes on 30 December. Its text's check says the two dates have no opened source.
3. A cover is one frame of the delivered file: `ffmpeg -ss <at> -i <file> -frames:v 1 -q:v 2 media/<card>-cover.jpg`,
   with the time in `specs/<card>.json`.

## Not checked

- Nobody has heard any video. No outside source and no live page of moody.tools was opened; the public feed was read.
- Each new film was looked at as one frame every two seconds.
- The covers of V100 and V107, and the texts of V100 and V107, have not been judged by the Gatekeeper.
- `codespell` and `pre-commit` are not installed here and were not run. Only notes, specs, and covers changed.
- The Spanish has not been read by a native speaker.

## For Gus

- V97: try the trick on a phone before posting. V98: try the chair. V99: try what its last line promises.
- V108 is for 30 December: open a source for its dates first.
- Open the sources `feed-check.md` lists under "Sources nobody opened" before posting those films.
