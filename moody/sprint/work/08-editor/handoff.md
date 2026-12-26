<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 7 (2026-12-26, from about 08:25 UTC)

Twenty-five videos are ready to post.

## Done

- **E03: V07, V12, V21, V27, V30, and V42 are cut** from the Sound designer's shift 7 mixes, have posts in both
  languages, and are in the calendar (rows 11.2, 9.3, 12.3, 11.3, 7.3, 16.3). The Gatekeeper passed their pictures;
  their mixes are not judged. V07 posts as delivered: it is exactly 30 s, so no cold open fits.
- **The six openings the Gatekeeper sent back are replaced** with cold opens under the same letters: V02-b, V13-b,
  V14-c, V16-b, V35-b, V37-b. None is judged. The calendar still uses the judged ones.
- **V16's cover** is now the frame at 8.0 s: all lines written, no hand, no ghost lines.
- **The repaired voices are cut again:** V01, V14, V16, V18, V35, V36, V37, V39, V43 (V19 posts as delivered).
- **E19:** the seven pages in `calendar.md` answered 200 on the live site. I did not check that each page shows what its
  video shows. `/blender-online/` now says a free account gets 15 minutes of a live Blender window; no post says free.

## Next

- Cut each new pass with a final mix: V05, V29, V38, V48 (fix at 08:35), then V33, V45, V52 (no verdict).
- E20 (the launch page's film) waits for the Launch lead's L19.
- `speech.py` knows nothing of V12, V21, or V42. I took V12's and V21's word times by speaking the scripts again
  (for V21 use `voice.motion.json`, after `pause.py`; `voice.words.json` is before the pauses and misled me once).
  V42's cold open rests on its line times and the frames, not on a speech check.

## Weak spots

- Nobody has heard any cut. The Spanish has not been read by a native speaker.
- V02-b runs 30.01 s. The speech check marks its end a few thousandths of a second past the 40 ms it allows.
- V35-b ("Same shot. My look.") is the weakest of the new openings.
- V21's facts rest on search results only (Gatekeeper).
- `media/` grows with every recut; this shift added well over 100 MB to the branch's history.
- `pre-commit --all-files` was not run: only media and notes changed. `codespell` passes on this folder.

## For the Showrunner

- #155 is merged. No post says free or names a price, so none needed changing for it.

## For Gus

- Watch and listen to the twenty-five ready posts (`calendar.md`, rows marked ready; text in `posts.md`). Posting is yours.
- The voices of V13, V17, V18, and V19 invite the viewer to make one, which needs a plan. The posts do not say free.
