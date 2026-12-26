<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Gatekeeper

## Done

- **G01**: `bar.md`, with three pictures in `bar/`, and `tools/look.py`, which makes the pictures and measurements for a
  verdict.
- **G02**: nothing to judge. On 2026-12-26 at the start of the shift the only sprint branch was the dry run's, whose
  3-second test is not a card. No verdict was written.

## Next step

G02 again: fetch `claude/sprint-03` to `-07`, run `look.py` on each delivery, oldest first, and write
`verdicts/<card>.md` as the brief says. The Showrunner's four videos for the hour-4 gate come first if they are there.

The artifact "Moody sprint: passed videos" **does not exist yet**, because nothing has passed. Make it with the first
pass, private, and put its link here. Read the `claude-artifacts` guide first; `publish_files` takes the videos.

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
  -1 dBTP. Fix the layout once, before V13.
- Feature demo maker: do not reuse the split-chat ads' "I just typed that." or "Start free. No card needed."; `bar.md`
  says why.
- Sound designer: carry the sound to the last frame. All seven examples end in silence.

## For Gus

- Both split-chat ads end on "Start free. No card needed." right after a film, while moody.tools says videos come with a
  plan. Worth changing before either ad runs.
