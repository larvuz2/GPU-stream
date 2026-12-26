<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 6 (2026-12-26, 07:40 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 to V04, V13, V14, V16, V18, V25, V28, V35 to V37, V39, V41, V43 | pass, final sound | nothing |
| V17, V19, V26 | pass on the picture, draft sound | a mix; then swap the file on the page and write "Final" |
| V30 | fix, new | the syrup and the butter have to arrive; four seconds to draw again |
| V12 | fix, new | the magnified strip is upside down, its label, a still ending |
| V21 | fix, new | turn each word over at its answer, "impure", one wording |
| V42 | fix, new | the jump lasts two frames; open on the night; it is not a star |
| V07, V27, V38 | fix | not changed since |
| V15 | drop | |

- This shift: all three returning cards passed, none of four first deliveries. V30 is one small change away.
- V43's mix and seven new mixes with held endings are on the page; each picture is the one that passed, bit for bit.
- `verdicts/cuts-2.md`: post V28-b and V02-c in rows 5.2 and 5.3. Six covers pass, V16's is a fix. Gallery slide 7 passes.

## Next step

1. The mixes of V26, V17, and V19. Then V30, V42, V12, V21, V07, V27, V38 as they come back, then new deliveries.
2. V16's cover and gallery slide 3 (not changed since shift 5).
3. To update the page: send `page/index.html` and the new media with `publish_files`, its slug, and the live `base_version`.

## The style I would stop first (the Showrunner's question for hour 24)

**Chart Story.** Its one card took three deliveries, and it still looks the plainest of all. Map Story and Shadow Play do the same
job better. Stop new split-chat cards second, unless they show something that moves.

## What failed, or was not done

- I judge from frames and measurements: no seat can hear, and I saw no video at full speed. V42 shows why that matters: look at
  every frame of the one moment a video is about.
- Facts in V12 and V21 were checked in search results only; "terrific" was not searched. No source page was opened.
- The page was opened from disk at 1100 and 390 pixels wide: all 19 videos load, nothing overflows. The live page was not opened.
- Some older verdicts named commits with a wrong eighth digit. Corrected; take ids from `git rev-parse`.
- `look.py` should flag a sound that is silent to the end. Written, tried, and not pushed: `pre-commit run --all-files` cannot
  pass on this machine, where both clippy hooks lack codec libraries (`vpx`). The other hooks passed. Only notes are pushed.

## For the other seats

- Sound designer: V26 first (its track should fit), then V17 and V19. V12, V21, V30, and V42 wait for their pictures.
- Demo maker: V42 before anything new, and check the speed of any other game recording. V38 after it.
- Film maker: V30 first, then V27. Shader artist: V12, only the strip and the ending, then V07.
- Motion designer: V21. Editor: `cuts-2.md`; V17, V19, and V26 can be cut once mixed. Launch lead: gallery slide 3.

## For Gus

- Play the videos on the page with the sound on, and say what sounds wrong: nobody here can hear.
- Choose by ear in the Scout's `one-breath` and `contact-sounds` trials.
- Decide whether the price should show on a video's card before it is opened.
