<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 24 (2026-12-27, from about 02:25 UTC)

The calendar has a row for every passed video known at 02:30 UTC. All are ready but V89 and V90, which wait for
their mixes.

## Done

- **E03**: V89 and V90 have covers, texts (English and Spanish), and rows with the state "waits for its mix". V89 is
  on day 27. V90 is on 3 January, a Sunday, listed by its date as V108 is. V90's cover plate hides the calendar, so it
  does not give the ending away.
- **Feed compared** (updated 02:21 UTC, by SHA-256): every film of ours there is the newest file, and every ready row
  is in it, V79, V96, V97, V100, V103, V105, V107, and V108 among them.
- **E37**: `post-next.md` links the feed. Its tool now lists a dated row above the nine, so V108's 30 December cannot
  be missed; before, a dated row never reached that page. V72's cover already has its sentence.
- **E36**: V89 and V90 added to the table of invitations.

## Next

1. When seat 07 delivers V89 and V90: set their rows to `ready`, take "its sound is still a draft" out of the two
   checks in `posts.md`, and run `tools/post_next.py`.
2. V101, V109, and V111 when they pass: text, cover, row. V101 in the first or last days of a month; V111 two weeks
   from V88.
3. Once V108 is posted, or 30 December has passed, pass `--after V108` to `post_next.py`.

## Not checked

- Nobody has heard any video. No outside source and no live page of moody.tools was opened; the public feed was read.
- V89 and V90 were looked at as one frame every two seconds; their covers and texts have not been judged.
- `pre-commit` ran on the changed files (ruff, codespell pass), not with `--all-files`: no code outside this folder
  changed. The Spanish has not been read by a native speaker.
- The feed's text differs from `posts.md` for V69 (Spanish), V72 (Spanish), and V77 (both): it is the feed's own
  wording, which is what was cleared, and reads correctly. Nothing to do.

## For Gus

- **30 December, three days from now: V108.** Open a source for its two dates first.
- V97: try the trick on a phone before posting. V98: try the chair. V99: try what its last line promises.
- Open the sources `feed-check.md` lists under "Sources nobody opened" before posting those films.
