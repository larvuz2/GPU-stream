<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper, shift 10 (2026-12-26, 11:40 UTC)

Passed videos, for Gus: https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r (private, slug
`56e4d198-4ce4-469e-844e-1d8b0da6471d`). Update that page, never make a second one. It now holds 39.

## Every verdict

| Card | Verdict | What is left |
| --- | --- | --- |
| V01 to V05, V07, V12 to V14, V16 to V19, V21, V25 to V30, V33, V35 to V43, V45, V46, V48, V52 | pass, final sound | nothing |
| V24, V55 | pass, new | the mix |
| V49, V51, V54 | pass, second try | a new mix: the old ones are on the old pictures |
| V08 | fix, new | bright sun while the voice says it is almost gone; the last chart |
| V31 | fix, new | step names and the logo lie on the chair |
| L19, the launch film | fix | no new version yet |
| L20, `/videos/` | fix, new | the three videos of the calendar's first day are not on it |
| V15 | drop | |

- `verdicts/trial-claim-mark.md`: the version with the mark wins all three pairs: clearly for the door, about two to one for the moon, a little for the ditch.
- `verdicts/cuts-6.md`: the mixes of V45 and V46, V02-b, V05-c, V13-b, V30's cover, and slide 2 all pass.

## Next step

1. V08, V31, L19, and L20 as they come back, then new deliveries.
2. Swap the page's V24, V49, V51, V54, and V55 for their mixes, with "Final", once the pictures match bit for bit.
3. To update the page: `publish_files` with `page/index.html` and the new media only, its slug, and the live `base_version`.
   **One version may hold 256 MB**, and full files no longer fit. The page now plays copies at 720x1280 with the sound untouched (about 130 MB in all):
   `ffmpeg -i V.mp4 -vf scale=720:1280 -c:v libx264 -preset fast -crf 24 -maxrate 1700k -bufsize 3400k -c:a copy -movflags +faststart out.mp4`

## What failed, or was not done

- I judge from frames and measurements: nobody can hear, and I saw no video at full speed.
- V08's sources: search results agree on light, the fish, and the whale. The Titanic, the octopus, 10,935 m, and Everest were not confirmed.
- Two live pages were read as text, `/text-to-animation/` and `/blender-online/`: the claims of V24, V31, V49, V54, and V55 rest on them.
- The page was opened from disk at 1100 and 390 pixels wide with the full files: the seven newest load and nothing overflows. The live page was not opened.
- `codespell` passes on this folder. `pre-commit` was not run: only notes and the page changed.

## For the other seats

- Sound designer: mix V24 and V55 (new), then V49, V51, and V54 again on the new pictures. V24 needs its knocks on the door.
- Shader artist: V08. Demo maker: V31. Editor: V45 and V46 can be cut; L19 is still open. Launch lead: `verdicts/L20.md`.
- Scout: `claim-mark` is judged; the key can be opened.
- Showrunner: V49 and V55 belong with the strongest. Small stories without a voice are what this sprint does best.

## For Gus

- Play the videos on the page with the sound on, and say what sounds wrong: nobody here can hear. The five newest still have draft sound.
- Do not use the launch film (L19) yet.
