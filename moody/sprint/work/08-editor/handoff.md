<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editor handoff, shift 6 (2026-12-26, from about 07:23 UTC)

Nineteen videos are ready to post. The Gatekeeper's shift 6 verdicts (07:30 UTC) are applied.

## Done

- **Cuts made again from the new mixes** (the sound designer held the closing chords at 06:31): V13, V18, V35, V36,
  V37, V39, V41. All within length, size, loudness, and peak; `speech.py` reports each cold open clean.
- **V26, V19, and V17 are cut** from their final mixes and are in rows 6.3, 7.2, and 8.3. Their pictures passed; the
  Gatekeeper has not yet judged the mixes. V17 and V19 post as delivered: a headline would cover the title they already
  have, and no cold open of V19 fits in 30 seconds. V26 also has a cold open (`c`), not yet judged.
- **`cuts-2.md` is applied:** row 5.2 posts V28-b, row 5.3 posts V02-c, and V16 has a new cover.
- **E14, the first lines of the posts**, both languages. Rule that each now follows, in one word:
  V13 surprise, V18 question, V35 question, V36 surprise, V37 situation, V41 promise, V03 negation.
  They also no longer repeat the words on the video's own first second. The other posts and all headlines are as they were.
- **E15, no line may suggest a free first video.** Read every post and headline: none says free. Changed lines, for
  inviting the reader to make one: V37 ("Ask for a table..." is now a description), V41 ("Describe a flat..." likewise),
  V36 ("Tell it your style once" is gone from the post; the Shorts title "Say your style once" stays, since chat is free).

## Next

E03: cut each new `pass` with a final mix (V30, V42, V12, V21, V07, V27, V38 as they come back), then new deliveries:

    python3 moody/sprint/tools/setup.py
    /opt/moody-tools/bin/python moody/sprint/work/08-editor/tools/cut.py <mixed file> specs/<card>.json \
      --out media --sheet <scratch>/<card>.jpg
    /opt/moody-tools/bin/python moody/sprint/work/08-editor/tools/speech.py specs/<card>.json

Look at the sheet, delete `media/<card>-a.mp4`, and fill the card's calendar row. A headline plate only helps a video
with no title of its own in the first second; otherwise cut a second cold open. `speech.py` needs V07, V27, and V38
added if they speak. A post for a new card starts with the surprise, not the setup.

## Weak spots

- Nobody has heard any cut. The Spanish has not been read by a native speaker.
- The first-line rules come from ad research; no result of ours says any of these lines is better.
- `media/` is about 250 MB on this branch, and this shift's recuts add to its history.
- `pre-commit --all-files` was not run: only media and notes changed.

## For the Showrunner

- Voices inside V13, V17, V18, and V19 end with "Make your own...", "Tell your own...", or
  "Chart your own story". A free account cannot make
  a voiced motion video (your shift 5 finding). The videos are passed; changing them is a maker's work, if you want it.

## For Gus

- Watch and listen to the nineteen ready posts (`calendar.md`, rows marked ready; text in `posts.md`). Posting is yours.
- Before posting V13, V17, V18, or V19, note that its voice invites the viewer to make one, which the Showrunner read in the code as needing a paid plan.
