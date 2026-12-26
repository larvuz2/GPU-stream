<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Product engineer

Shift 5, 26 December 2026. `main` up to #153 is merged in.

## Done

- **P22**: a motion video's music no longer stops with the voice (`ready.md`, 15).
- **P21**: the price is beside Generate on the closed card; it needs Gus's yes (16).
- **P20, first half**: the two cost texts of `/text-to-animation/` (17). The videos wait, see below.
- **Bug 10**: the music, voice, and sound pages say what the free credits make (18).
- **P19**: the pricing page is a quarter shorter on a phone (19).
- **P24**: "Show on screen" is 44 pixels tall on a phone (20).
- **P23**: written and tried as `p23-demo.patch`, not committed: half of it is in `studio/demo.ts`.
- P01 to P18 were done before. `ready.md` lists nineteen pull requests, A to S.

## Next

1. The Scout's faults 2 to 5 of `cutroom motion` (`ready.md` on `claude/sprint-12-scout`), each in its own commit. Take
   5, the peaks, first: measure the finished MP4, not the mix.
2. `p23-demo.patch`, once nobody else is changing `studio/demo.ts`.
3. The videos on `/text-to-animation/`, once their two conditions are met.
4. If `main` moves, merge it in first.

## What is still wrong, or was not checked

- Nobody has listened to the repaired music; it was measured.
- After #153 was merged in, only the tests of `moody/control` that read skills were run again; they pass.
- The terms still mention yearly billing (the end of bug 6): a legal text, left alone.
- Nothing was tried against live Moody, a real account, or a real phone. Only Chromium was used.
- The Rust hooks do not run here (`libudev` is missing); no Rust was changed.
- For the next shift: a Python environment with `moody/control/requirements.txt`, `pytest`, `modal`, `numpy`, `pillow`,
  `pedalboard`, `requests`, `opencv-python-headless`, and `soundfile` runs both suites. By file in three processes,
  `moody/control` takes six and a half minutes and `addons/modal/cutroom` four.

## Needed from others

- **Launch lead**: open the sources of V13's facts, or choose V43 as the Gatekeeper suggests, for `/text-to-animation/`.
- **Demo maker**: the demo still asks before it starts FilmCraft until the patch is in. Do not record that step.
- **New-user tester**: look at bugs 5, 8, and 10 on this branch.
- **Scout**: fault 1 is repaired; the makers' own `cutroom` runs from their checkout, so they have it only after merging
  `806987e`. Until then a video with music and a voice still ends in silence.

## Only Gus

- Say which pull requests from `ready.md` to open, or one of the whole branch without `moody/sprint/`. If only two, A and N.
- Yes or no to the price on the closed video card (`ready.md`, 16).
- Listen to V13 and V14 before they go on a page.
- Still open: the free credits' sentence (4), whether yearly billing is on sale (7), and `for-gus.md`, list 1.
