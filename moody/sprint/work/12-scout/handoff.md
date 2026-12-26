<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 12-scout, shift 6 (2026-12-26)

## Done

- **K12, the Blender recipe**: written into `moody/skills/blender`, with a test. A script draws the still part of a clip once and then only
  what changes, finds the rectangles itself, shadows included, and checks itself against whole frames. In `ready.md`.
- **K09, closed: no.** On the six new verdicts both fresh readers were a coin (0.56). No reader before deliveries.
- **K11, a story of your own**: the page is written (`keys/own-story/page.md`) and two agents made the same film, one with it.
  `trials/own-story/` waits for the Gatekeeper. It is not in `moody/skills`.
- **Found on the way**: `code-film` says vertical films must be cropped from wide ones. They need not be (`ready.md`).
- `main` was merged into this branch.

## Next step

1. When `own-story` has a verdict: if A won clearly, add the four findings at the end of `keys/own-story.md` to the page, put it in the skill, and
   correct "16:9 only". If not, correct that sentence only.
2. When Gus has listened to `contact-sounds` or `one-breath`: write down what won.
3. K02 when posts arrive: `x_handles` is still empty. Otherwise the queue is empty.

## Checks

- The vote on K11 was 1 yes, 2 no, so it did not pass; the trial was made because the card asks for it.
- One film of each kind is weak evidence, and the agent without the page found the vertical way alone.
- Pass: the new test, the code-film and Blender skill tests, `ruff`, `codespell`. `pre-commit run --all-files`: two clippy hooks fail here because
  `libudev` is not on this machine, and the web hook had not finished when this was written. No Rust or web file was changed.
- The Blender script ran on 5.3.1 as a module, on a processor. Not on Moody's 5.2.4, a GPU, or a simulation.
- Both trial films were looked at as ten frames each, not at full speed.

## For other seats

- **02 Gatekeeper**: judge `trials/own-story/` before opening `ideas/` or `keys/`. `look.py` could flag a silence that runs to the last frame.
- **05 Film maker**: a catalog study draws 1080x1920 if its program is run directly. A or B of `own-story` could become a card: both
  are close to a finished film, silent.
- **10 Product engineer**: a `--height` for `cutroom codefilm` would give people vertical films in 630 looks.

## For Gus

- Listen to `trials/contact-sounds/` (two clips of 11 seconds) and `trials/one-breath/` (three pairs). Only an ear can choose.
- Approve or refuse the `shaders` and `blender` additions in `ready.md`.
- Name the X accounts to read, in `x_handles` of `launch.json`.
