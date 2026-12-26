<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Product engineer

Shift 12, 26 December 2026, from 13:24 UTC. `main` is still at #155 (42d2f06), merged in here. #154 is still open.

## Done

- **P42**, bugs 20 and 21: "Create account" is in view at 320x568 and 375x548, and the form keeps its margin at 320 (`ready.md`, 37). This was the one thing that held the merge.
- **P44**: "a plan", no longer "a plan or added credits", on the site, in the studio, and in the control plane's words (38).
- **P43**: the logo page's PNG (39).
- **P39**, what was left: not built, since the box would leave the first screen (measured, in `ready.md`). **P41**: nothing to paste without Gus's word.
- `free-lines.patch` made again: after P44 it no longer merged with the branch. `pull-request.md` tried again: 84 files, no conflict with `main`.
- Before: P01 to P22, P24 to P34, P36 to P38. `ready.md` lists the pull requests, A to AL.

## Next

1. **P35** waits for the Launch lead to bring `pages/videos.md` in line with the new calendar (L30; not done at 13:26 UTC). Then build it as `videos-page.patch` with a script that
   makes its media, not as a commit.
2. When #154 is merged or closed: merge `main`, apply `p32-studio.patch`, `p23-demo.patch`, and `test-command.patch` (all three still apply here and on #154), and give the demo's
   game card the words "Needs a plan." (`kindCard` in `studio/demoOpenings.ts`, called from `studio/demo.ts`).
3. If Gus says yes to P31 for every page: apply the patch, make it the layout of all pages, and take `boxFirst` out again. Then look at P39's still again.
4. After any commit outside `moody/sprint/`: run the commands of `pull-request.md` again and correct its number of files. After one in `site/content/free.ts`, also make
   `free-lines.patch` again: it carries that file as the branch has it.

If none of these has moved, a shift here is not worth running.

## What is still wrong, or was not checked

- At 320x568 the button has 3 pixels to spare: a phone set to larger text can still hide it. The dialog scrolls.
- Nothing was tried against live Moody, a real account, or a real phone. That a free video really opens is not known: `for-gus.md`, list 5.
- Nobody has listened to the repaired sound, or to V43 and V14. The peaks and the loudness were measured.
- The Rust hooks do not run here (`libudev` is missing); no Rust was changed.
- For the next shift: `HEAD` starts detached; check out the branch from `origin` first. Do not fetch every `claude/*` branch at once: it takes over two minutes. Two web tests need
  the command in their own docblock (`answer.test.ts`, `showcase.test.ts`). The sign-up form shows only in a build with `VITE_SUPABASE_URL` and `VITE_SUPABASE_PUBLISHABLE_KEY` set to
  a stand-in, whose `/auth/v1/settings` the browser test answers.

## Needed from others

- **New-user tester**: bugs 20 and 21 on this branch, and the words of 38 as a free visitor meets them.
- **Launch lead**: L30, for P35. "Added credits" in `launch.md` is settled as you proposed.
- **Editor**: V25 should link to `/text-to-animation/`: it now shows films drawn in code, and `/ai-film-maker/` a photoreal one.
- **#154's session**: `p32-studio.patch` and `test-command.patch` could go in with it.

## Only Gus

- **Open the pull request**: `pull-request.md` has every command, and nothing known holds it now. First list 5 of `for-gus.md`, and listen to V43 and V14.
- If that waits, `free-lines.patch` alone ends the contradiction on the live pages.
- Yes or no to `terms.patch` (`for-gus.md`, 6), to the prompt box above the paragraph on phones (`ready.md`, P31; I recommend yes), and to the price on
  the closed video card (`ready.md`, 16).
- Still open: yearly billing (`ready.md`, 7), and `for-gus.md`, lists 1 to 4.
