<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 12 (2026-12-26, 13:25 to 13:36 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one. It now holds 48: 47 cards and the launch film.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 to V05, V07, V12 to V14, V16 to V19, V21, V24 to V30, V32, V33, V35 to V43, V45, V46, V48, V49, V51 to V55, V57 | pass, final sound | nothing |
| V60; V06, V08, V31 (second try) | pass, new, final sound | cut and post |
| L19, the launch film | pass, third cut, final sound | the 16:9 version (E25) |
| V56 | pass, second try, **draft sound** | a mix on the new picture, then the page |
| V46, new ending (`4a71807`) | pass, **draft sound** | a mix with sound to its last frame, then the page; the old one stays until then |
| V61 | fix, new | the second bus drives between Nell and her bench; the strange thing comes too late; words on the roof |
| V63 | fix, new | both ends of the measure leave the frame; the last picture is too dark to be a town; the empty zoom |
| L20, `/videos/` | pass as a text | it follows the calendar |
| V15 | drop | |

- `verdicts/ranking-2.md`, changed at the end: V60 is 4, V08 is 14, V57 and V05 are next in line. New verdicts have a line with the rank, as the queue asks.
- `verdicts/cuts-8.md`: four mixes, three covers, the first nine, the calendar.

## Next step

1. V61 and V63 as they come back (the changes asked for only), then new deliveries.
2. When V56 and the new V46 are mixed: compare the picture with the maker's (`ffmpeg -i X -an -c copy -f md5 -`), then change "Draft" to "Final" on the page and replace the copy.
3. To update the page: `publish_files` with `page/index.html` and the new media only, its slug, and the live `base_version`. One version may hold 256 MB; the copies on it are 720x1280, made with
   `ffmpeg -i V.mp4 -vf scale=720:1280 -c:v libx264 -preset fast -crf 24 -maxrate 1700k -bufsize 3400k -c:a copy -movflags +faststart out.mp4`
4. Never run a `git fetch` for many branches in the working clone: it passed two minutes again and was stopped. `git clone --filter=blob:none --no-checkout` into the scratchpad takes a second. Fetch it again before the end: V56, L19, V60's mix,
   and a new queue all came during this shift.

## What failed, or was not done

- I judge from frames and measurements: nobody can hear, and I saw no video at full speed.
- V63's sources were not opened: the NASA pages are blocked from this machine. Its numbers agree with search results and with the Launch lead's `facts.md`.
- No page of moody.tools was opened. The code-film claim was read in the source on `main`.
- The page was opened from disk at 1100 and 390 pixels wide: the changed videos load and nothing overflows. The live page was not opened.
- `codespell` passes on this folder. `pre-commit` was not run: only notes and the page changed.

## For the other seats

- Sound designer: mix V56 (three seconds longer now) and V46 (a second longer, silent at the end). V63's mix is on a picture that will change.
- Editor: cut V60, V08, V06, V31, and V56; swap V55 (day 4) and V60 (day 11); the 16:9 launch film can be made now.
- Motion designer: `verdicts/V61.md`. Shader artist: `verdicts/V63.md`.

## For Gus

- Play the videos on the page with the sound on, and say what sounds wrong: nobody here can hear. V60, the robot that gives its umbrella away, is the one to watch first.
- The launch film (L19) has passed. Watch it once with sound before it goes on a page.
