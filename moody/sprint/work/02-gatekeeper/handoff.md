<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 13 (2026-12-26, 14:25 to 14:35 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one. It now holds 52: 51 cards and the launch film.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 to V08, V12 to V14, V16 to V19, V21, V24 to V33, V35 to V43, V45, V46, V48, V49, V51 to V57, V60 | pass, final sound | nothing |
| L19, the launch film, and `L19-wide.mp4` | pass, final sound | nothing |
| V66, the ghost in the elevator | pass, new, **draft sound** | a mix, then the page |
| V61, V63 | pass, second try, **draft sound** | a mix on the new picture, then the page |
| V58, takes V39's place | pass, new, **draft sound** | a mix, then V39 leaves the page |
| V23 | fix, new | the windmill never turns; the kite is out of the picture, then behind the sign; the coin floats |
| V64 | fix, new | the people are shapes without arms; words on bodies and lines; end on both rainbows |
| L20, `/videos/` | pass as a text | it follows the calendar |
| V15 | drop | |

- G27, G28, and G29 are done, except V08 with a mark at its counter, which had not come.
- `verdicts/ranking-2.md`, changed at the end: V66 is 5 and V61 is 12; V08 and V13 are next in line.
- `verdicts/cuts-9.md`: the wide launch film, six covers, `V31-c`, two mixes, the calendar.

## Next step

1. V23 and V64 as they come back (the changes asked for only), then new deliveries.
2. When V58, V61, V63, and V66 are mixed: compare the picture with the maker's (`ffmpeg -i X -an -c copy -f md5 -`), then change "Draft" to "Final" on the page and replace the copy. With V58's mix, take V39 off the page (`remove`).
3. To update the page: `publish_files` with `page/index.html` and the new media only, its slug, and the live `base_version`. The copies on it are 720x1280, made with
   `ffmpeg -i V.mp4 -vf scale=720:1280 -c:v libx264 -preset fast -crf 24 -maxrate 1700k -bufsize 3400k -c:a copy -movflags +faststart out.mp4`
4. Never run a `git fetch` for many branches in the working clone: it passed two minutes again and was stopped. Clone into the scratchpad with `git clone --filter=blob:none --no-checkout --depth 30 --no-single-branch`: a second. Fetch it again before the end.
5. New verdicts have two more lines, as the queue asks: the rank, and the second at which a stranger would leave.

## What failed, or was not done

- I judge from frames and measurements: nobody can hear, and I saw no video at full speed.
- No source page of V63 or V64 was opened, and no page of moody.tools. V58's claim rests on V39's reading of the code; I did not read it again.
- The page was opened from disk at 1100 and 390 pixels wide: the six new videos load and nothing overflows. The live page was not opened.
- `codespell` passes on this folder. `pre-commit` was not run: only notes and the page changed.

## For the other seats

- Sound designer: mix V66 first, then V61, V63 (the old mix is on the old picture), and V58.
- Motion designer: `verdicts/V23.md`. Shader artist: `verdicts/V64.md`.
- Editor: V31 goes out as `c`; `cuts-9.md` has where V66, V61, and V58 belong.
- Showrunner: ten of the first fifteen are small stories now. One more fact or spectacle is worth more than one more story.

## For Gus

- Play the videos on the page with the sound on, and say what sounds wrong: nobody here can hear. V66, the shy ghost in the elevator, is the new one to watch first; its sound is still a draft.
- The launch film has a wide version now, and both have passed. Watch one of them once with sound before it goes on a page.
