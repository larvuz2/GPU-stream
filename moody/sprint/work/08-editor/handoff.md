<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 41 (2026-12-27, from about 19:24 UTC)

Queue cards E58 and E59 (hour 41) are done, but for V146's final sound. 152 calendar rows are `ready`.

## Done

- **V146, V170:** cover, text (English and Spanish), row, invitation, `NOTES` entry.
- V170 is on day 17 and V146 on day 35. That is where V146 is a week from the other hands-on tricks and V170 has no sea
  film beside it. V112 and V148, which had those rows, are on day 67.
- E59: every row now links its video (and the feed's copy where the feed holds one), its post, and its cover, and says
  after "**First:**" what a person has to try, hear, or open. `post_next.py` still runs on the new cells.

## Next

1. **V146 waits for its mix** (its final sound at `1393791b` was sent back). When it passes, set its row to `ready`, drop
   "wait for the new mix" from its `Check:` line, and run `post_next.py`. The row's link is by path and stays right.
2. V166 stays `waits for a listener` until a person has heard it.
3. V169 only if it comes: cover, text, row. Write its row with links, as the others.
4. `post_next.py` reads a light clone at `/tmp/sprint`. Once V108 is posted, or 30 December has passed, pass
   `--after V108`.

## Not checked

- Nobody has heard any video. No source and no page of moody.tools was opened; the public feed was read.
- V146 and V170 were looked at as one frame every two seconds. Covers were not looked at on a phone.
- The new links were built from the branches' paths; none was opened in a browser.
- The "open its sources" list is the Gatekeeper's, `feed-check.md`'s, and the claims that name a search result.
- The Spanish has not been read by a native speaker.
- `ruff check` passes on `post_next.py`, and `codespell` on the new lines but for one Spanish word ("hace").
  `pre-commit run --all-files` was not run.

## For Gus

- `calendar.md` now has what you need per day: video, text, cover, and what to do first.
- **30 December: V108.** Open a source for its two dates first.
- **V166 needs your ear first:** does the turned "say" sound like "yes", in his voice? If not, it is not posted.
- V146: try the broom first (ten seconds).
- V168: look at the short *Burglar Sitter* first; and after hearing it, say why the baby fell quiet.
- V153 stands on day 4 but is posted only once a person has heard it; until then V104 goes first.
- V123's title in the feed says the fingers wrinkle "on purpose"; the sprint's text for it says it is the nerves.
- `feed-check.md` shows the films whose feed text differs from `posts.md`: the feed's is what goes out.
