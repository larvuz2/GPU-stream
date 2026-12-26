<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 6 (2026-12-26, from about 07:23 UTC)

Sixteen videos are ready to post. No new verdict since 06:29 UTC, so no new card was cut.

## Done

- **Cuts made again from the new mixes** (the sound designer held the closing chords at 06:31): V13, V18, V35, V36,
  V37, V39, V41. All within length, size, loudness, and peak; `speech.py` reports each cold open clean.
- **E14, the first lines of the posts**, both languages. Rule that each now follows, in one word:
  V13 surprise, V18 question, V35 question, V36 surprise, V37 situation, V41 promise, V03 negation.
  They also no longer repeat the words on the video's own first second. The other posts and all headlines are as they were.
- **E15, no line may suggest a free first video.** Read every post and headline: none says free. Changed lines, for
  inviting the reader to make one: V37 ("Ask for a table..." is now a description), V41 ("Describe a flat..." likewise),
  V36 ("Tell it your style once" is gone from the post; the Shorts title "Say your style once" stays, since chat is free).

## Next

E03: cut each new `pass` with a final mix (V26, V17, V19, V07, V27, V38, then new deliveries). The commands are in this
file as of commit 37a98b0; `speech.py` needs V07, V27, and V38 added if they speak. A post for a new card starts with the
surprise, not the setup.

## Weak spots

- Nobody has heard any cut. The Spanish has not been read by a native speaker.
- The first-line rules come from ad research; no result of ours says any of these lines is better.
- `media/` is about 250 MB on this branch, and this shift's recuts add to its history.
- `pre-commit --all-files` was not run: only media and notes changed.

## For the Showrunner

- Voices inside V13 and V18 end with "Make your own map story" and "Tell your own fable". A free account cannot make
  a voiced motion video (your shift 5 finding). The videos are passed; changing them is a maker's work, if you want it.

## For Gus

- Watch and listen to the sixteen ready posts (`calendar.md`, rows marked ready; text in `posts.md`). Posting is yours.
- Before posting V13 or V18, note that its voice invites the viewer to make one, which the Showrunner read in the code as needing a paid plan.
