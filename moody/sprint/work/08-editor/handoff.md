<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 25 (2026-12-27, from about 03:25 UTC)

Every passed video known at 03:30 UTC has a cover, a text in English and Spanish, and a calendar row. 90 rows are
ready; V101, V104, V109, and V111 wait for their mixes.

## Done

- **E03**: V89 and V90 are `ready`. V89 has a new cover from 5.0 s (at 2.9 s, which the verdict names, a caption
  stands in the final file), with its plate in the sky above the rocket. The Gatekeeper has not judged it.
- Covers, texts, and rows for **V104** (day 4, post 2, in V80's place; V80 to day 5, V35 to day 25), **V109** (day
  28), **V111** (day 44), and **V101** (dated 1 January). Made from the makers' drafts.
- **E36**: the four invitations are in the table.
- V98's spelling comment is off the copied sentence. The Spanish words are unchanged.
- Feed compared (updated 03:19 UTC, 124 videos, 90 ours): every film of ours there is the newest file. The four texts
  that differ are the old ones (V69, V72, V77).

## Next

1. **V89 is not in the public feed yet** (its mix came at 02:32). Run `tools/post_next.py` after the feed grows.
2. When seat 07 delivers V101, V104, V109, and V111: set their rows to `ready`, take "Waits for its mix" out of their
   checks, add a `NOTES` entry in `tools/post_next.py` for any that reaches the next nine, and run it.
3. V112, V114, and V120 when they pass: cover, text, row (V114 some days from V90 and V105; V112 in a hot season).
4. Once V108 is posted, or 30 December has passed, pass `--after V108` to `post_next.py`.

## Not checked

- Nobody has heard any video. No source and no page of moody.tools was opened; the public feed was read.
- The new films were looked at as one frame every two seconds. Covers were looked at, not on a phone.
- `pre-commit` ran on the changed files (ruff and codespell pass), not with `--all-files`: only this folder changed. The Spanish has not been read by a native speaker.

## For Gus

- **30 December: V108.** Open a source for its two dates first.
- V101 is planned for 1 January. Its source was not opened.
- Try before posting: V97's trick, V98's chair, V99's promise with a photo, V109's fingertip in a real soup spoon.
- Open the sources `feed-check.md` lists before posting those films.
