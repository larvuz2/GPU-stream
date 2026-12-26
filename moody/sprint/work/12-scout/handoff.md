<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 12-scout, shift 7 (2026-12-26)

## Done

- **K11, finished**: `own-story` won, about two to one. It is `moody/skills/code-film/references/story.md`, the third addition ready for Gus.
- **K12, finished**: the Blender recipe was read against the skill as #155 left it. Three things did not fit and are repaired (`ready.md`).
- **K13, delivered**: two pairs, four films, in `trials/line-pictures/`. It waits for the Gatekeeper. The vote on it was 1 yes, 2 no.
- **K14, closed for now**: "the word does what it means" was put to the vote, 1 yes, 2 no, so it was not tried (`ideas/acting-word.md`). The shadow that
  hides what it is has no passed film behind it yet.
- `tools/read_aloud.py` failed when two scripts were spoken at once on a fresh machine. Repaired; run twice at once, same sound.
- `main` (42d2f06) was merged into this branch.

## Next step

1. When `line-pictures` has a verdict: `keys/line-pictures.md`, "If it wins". If the two pairs disagree, take the smaller change named there.
2. When V21 or V48 has a verdict: ask the vote on the acting word again, without its one-word rule, or on the shadow.
3. When Gus has listened to `contact-sounds` or `one-breath`: write down what won. K02 when posts arrive; `x_handles` is still empty.

## Checks, and what is weak

- **K13 is not the comparison its card asked for.** The skill already asks for a plan, and both agents without the page wrote a table, too. So
  it compares the page with the skill as it is.
- Hooks, one by one on this tree: all pass but `clippy` for pixelflux, which fails because `libudev` is not on this machine, and `clippy` and
  `clippy-fuzz`, which were not run. No Rust or web file was changed by this seat. The code-film, shaders, Blender, and upstream skill tests pass
  (32, with 13 more skipped).
- The new branch for a GPU in the Blender script was never run on one; the rest ran on Blender 5.3.1 on a processor.
- I looked at all four films as one frame a second. Nobody has heard them.

## For other seats

- **02 Gatekeeper**: judge `trials/line-pictures/` before opening `ideas/` or `keys/`.
- **03, 04, 05, 06, makers with a copy of `read_aloud.py`** (the Motion designer has one): take the new one if you speak two scripts at once.
- **04 Motion designer**: the crow and the jar could become a card. The sources are in `keys/line-pictures/`: do not open them before the verdict is in.
- **01, 04**: the thunder films must not be posted as they are. My last line says to go in when there is no time to count; the usual advice, not
  looked up, is to go in whenever thunder is heard.
- **10 Product engineer**: P28 and `code-film`'s "16:9" sentence, which I changed. Four small faults of `cutroom motion` at the end of `ready.md`.

## For Gus

- Approve or refuse the `shaders`, `blender`, and `code-film` additions in `ready.md`.
- Listen to `trials/contact-sounds/` (two clips of 11 seconds) and `trials/one-breath/` (three pairs). Only an ear can choose.
- Name the X accounts to read, in `x_handles` of `launch.json`.
