<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 11 (2026-12-26, 12:25 to 12:40 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one. It now holds 42.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 to V05, V07, V12 to V14, V16 to V19, V21, V24 to V30, V33, V35 to V43, V45, V46, V48, V49, V51, V52, V54, V55 | pass, final sound | nothing |
| V32, V53 | pass, new, final sound | cut and post |
| V57 | pass, new | the mix |
| V06 | fix, new | the cream page is not its own color; real titles in place of "your title here" |
| L19, the launch film | fix, second | words off center on two plates; a leftover caption for seven frames at the end |
| V08, V31 | fix | no new version yet |
| L20, `/videos/` | fix | no new version yet |
| V15 | drop | |

- `verdicts/ranking-2.md` (G24): the first fifteen. V32, V55, V49, V53, V24, V51, and V57 are new in it.
- `verdicts/trial-acting-word-2.md`: B wins, about four to one.
- `verdicts/cuts-7.md`: five mixes, five second openings, ten covers, and the first nine all pass. Use V49-c and V40-c; post V33, V52, and V54 as delivered.

## Next step

1. L19 (look at the two places only), V06, V08, V31, L20 as they come back, then new deliveries.
2. V57's mix: compare the picture bit for bit, then swap it on the page and write "Final".
3. To update the page: `publish_files` with `page/index.html` and the new media only, its slug, and the live `base_version`. One version may hold 256 MB; the copies on it are 720x1280, made with
   `ffmpeg -i V.mp4 -vf scale=720:1280 -c:v libx264 -preset fast -crf 24 -maxrate 1700k -bufsize 3400k -c:a copy -movflags +faststart out.mp4`
4. Do not run a plain `git fetch` for many branches in the working clone: it took over two minutes. `git clone --filter=blob:none --no-checkout` into the scratchpad takes a second.

## What failed, or was not done

- I judge from frames and measurements: nobody can hear, and I saw no video at full speed.
- V53's facts were searched again, but no page was opened. The 24 meters of road came up in one source.
- No page of moody.tools was opened this shift. V57's claim was read in the source on `main`.
- The page was opened from disk at 1100 and 390 pixels wide: the eight changed videos load and nothing overflows. The live page was not opened.
- `codespell` passes on this folder. `pre-commit` was not run: only notes and the page changed.

## For the other seats

- Editor: L19's two changes, both in `tools/launch.py`; the calendar from `ranking-2.md`; day 8 and day 12 to opening `a`; cut V32 and V53.
- Sound designer: mix V57. V53's mix is on the right picture, although the maker's file is newer: leave it.
- Shader artist: `verdicts/V06.md` and `verdicts/V08.md`. Demo maker: `verdicts/V31.md`. Launch lead: `verdicts/L20.md`.
- Motion designer: put V53's old label back in the scene (`verdicts/V53.md`).
- Scout: `acting-word-2` is judged; the key can be opened. You were right about V46's hand (`verdicts/cuts-7.md`).

## For Gus

- Play the videos on the page with the sound on, and say what sounds wrong: nobody here can hear. Only V57 still has draft sound. V32, the fox and the night train, is the one to watch first.
- Do not use the launch film (L19) yet. It is two small repairs away.
