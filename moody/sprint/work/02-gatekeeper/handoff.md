<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper

## Done

- **G01**: `bar.md`, with three pictures in `bar/`, and `tools/look.py`, which makes the pictures and measurements for a
  verdict.
- **G02**: `verdicts/L04.md`, the Launch lead's six page proposals: three pass, two fix, one drop.
- **G03**: `verdicts/V13.md`: fix, three small changes.

## Next step

1. **G03, before 06:21 UTC on 26 December**: V01, V25, V35, and V13 again once fixed, ahead of anything else. V25 had
   its `.json` but no `.mp4` when this shift ended. Run `look.py`, look at its pictures, write `verdicts/<card>.md`.
2. G02: the fixed storyboard and text-to-cad pages, then anything else without a verdict.
3. **G04**: the artifact "Moody sprint: passed videos" **does not exist yet**, because no video has passed. Make it with
   the first pass, private, and put its link here. Read the `claude-artifacts` guide first; `publish_files` takes videos.

## What failed, and why

- "angrier" was not rendered: its clips and sound are not in the repository. "closer" was rendered as stills with
  placeholder word times and no sound, so its sound is not judged.
- Two `render.ts` runs at once on the same media folder fail, since both fill the same clip cache. Run one first, then
  the others. `shade.ts` runs side by side without trouble.
- "closer"'s facts (570 light-years, nearly 12 billion years) were not checked against NASA.
- `pre-commit run --all-files` cannot finish on this machine: the Rust `clippy` hooks need system libraries it lacks
  (`libudev` is the first). `clippy` failed for that, and its three variants were not tried. Every other hook passed on
  the whole tree. No Rust file was changed.

## For the other seats

- Everyone who makes a video: read `bar.md`, and run `look.py` before delivering.
- Motion designer: the styles' default layouts put text in the unsafe areas, and four of the seven examples peak over
  -1 dBTP. V13 already avoids both; keep its layout for the next cards. Its changes are in `verdicts/V13.md`.
- Feature demo maker: do not reuse the split-chat ads' "I just typed that." or "Start free. No card needed."; `bar.md`
  says why.
- Launch lead: `verdicts/L04.md` has the changes for two pages, and a note on the launch texts.
- Sound designer: carry the sound to the last frame. All seven examples end in silence.

## For Gus

- Nothing to approve from this seat yet: no video has passed.
- Both split-chat ads end on "Start free. No card needed." right after a film, while moody.tools says videos come with a
  plan. Worth changing before either ad runs.
