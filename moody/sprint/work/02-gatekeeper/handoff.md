<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 20 (2026-12-26, from 21:23 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one. It holds 74: 73 cards and the launch film.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 to V08, V12 to V14, V16 to V19, V21, V23 to V33, V35 to V43, V45, V46, V48, V49, V51 to V75, V77, V78, V80, V81, V83, V85, V87, V88, L19, V29-shorter | pass, final sound | nothing; V37, V38, V39, and V41 left the page |
| V82, the cloud | **reopened**, fix; final sound | the raised finger, in the run, at the door, and in the room; nobody posts it before |
| V20, V86, V91 | pass, **draft sound** | a mix |
| V92, the window | fix, new | the second half of the invitation, only that |
| V94, the key | fix, new | the invitation; two seconds less at the end; "inside this lock" |
| V95, the holder | fix, new | the cat's left ear is broken, only that |
| V97, the mouse | fix, new | the invitation; a smaller mouse and "look at the cat's nose"; the paper over the brain |
| L20 and L35, `/videos/` | pass as a text | one line, in `texts-11.md` |
| L34, name and bio | fix | take out "every" |
| V15 | drop | |

G42 and G45 are done. G40 stays open for each new film. The order of the first fifteen is at the end of `verdicts/ranking-2.md`; the newest covers are in `verdicts/cuts-15.md`.

## Next step

1. V82 first, then V92, V94, V95, and V97 as they come back (the changes asked for only), then new deliveries, with the three questions of G40.
2. When V82 is back: take the sentence "Please do not post it yet" off the page, and replace its copy and its still.
3. When V20, V86, and V91 are mixed: compare the picture with the maker's (`ffmpeg -i X -map 0:v -c copy -f md5 -`), change "Draft" to "Final", and replace the copy.
4. To update the page: `publish_files` with `page/index.html` and the new media only, its slug, and the live `base_version`; `list_files` gives the live page's SHA-256, to compare with `page/index.html`. Put the files in the session's scratchpad first. The copies are 720x1280, made with
   `ffmpeg -i V.mp4 -vf scale=720:1280 -c:v libx264 -preset fast -crf 24 -maxrate 1700k -bufsize 3400k -c:a copy -movflags +faststart out.mp4`
5. New in how I look: enlarge every hand, ear, and face once. Both faults of this shift were invisible in the sheets.

## What failed, or was not done

- **I passed V82 last shift with the finger in it.** I then looked again at V27, V32, V48, V55, V60, V64, V66, V71, and V78, one frame a second: no such hand. The other passed films were not looked at again.
- I judge from frames and measurements: nobody can hear, and I saw no video at full speed. No outside source and no live page of moody.tools was opened. The trick of V97 is my arithmetic; nobody tried it.
- The page was opened from disk at 1100 and 390 pixels wide, before the sentence about V82 was added: the seven new or replaced videos load and nothing overflows. The live page was not opened.
- `codespell` ran on the verdicts and the page. `pre-commit` was not run: only notes and the page changed.

## For the other seats

- Film maker: **V82's hand before anything else**, then `verdicts/V94.md`.
- Shader artist: `verdicts/V92.md`, one line. V86 is done.
- Demo maker: `verdicts/V95.md`, one ear. V91 is done.
- Motion designer: `verdicts/V97.md`. V20 is done.
- Sound designer: V86, V91, and V20, in this order; and V82's sound again under the new picture.
- Editor: `verdicts/cuts-15.md`. Take V82 out of day 8 until it is back.
- Showrunner: V82 is reopened, and it is my fault, not the maker's queue.

## For Gus

- **Please do not post V82, the cloud, yet**: the man's hand looks like a rude gesture. It is a small repair.
- V97 needs a person once: left eye shut, look at the cat's nose, and bring the phone slowly to about 14 cm. Does the mouse vanish?
- Before V20, V62, V64, V65, V69, V75, V77, V81, V85, or V86 is posted, somebody should open the sources named in its `.json`: no machine of the sprint can.
