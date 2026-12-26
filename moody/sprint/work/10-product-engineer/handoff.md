<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Product engineer

Shift 4, 26 December 2026. `main` had not moved since shift 3 (c9e5402).

## Done

- **P08, the next four pages**: Blender AI, text to CAD, film maker, and storyboard, as the Gatekeeper passed them, with the
  few differences named in `ready.md`, 12. `/blender-ai/` is no longer waiting.
- **Bug 7**: on a touch screen, return is a new line and the arrow sends; the hints say to tap (`ready.md`, 13).
- **Bug 3, the rest**: "Create account" is in view on 375x548 and 320x568 (`ready.md`, 14).
- With these, every bug in the tester's list (1 to 7) has a fix here, but for one link in bug 5. None is live.
- `ready.md` lists thirteen pull requests, A to M, with what each needs first.
- Every card in the queue (P01 to P15) is delivered or closed. Do not take one again.

## Next

1. New bugs in the tester's `bugs.md`, or new pages the Gatekeeper passes.
2. If neither: the chat's "Show on screen" link, 16 pixels tall on a phone (the end of bug 5).
3. If a pull request is opened from this branch: watch its checks and fix what they find.
4. If `main` moves, merge it in first. #152 is open; it changes no file under `web/`, and merges here without a conflict.

## What is still wrong, or was not checked

- The return key was tried in Chromium's phone emulation, not on a real phone or tablet.
- If GitHub sign-in is on beside Google, "Create account" is cut again on the two smallest phones.
- `/pricing/` is long: 19,700 pixels at 390 wide.
- Nothing was tried against live Moody or any paid service. Only Chromium was used.
- The Rust hooks do not run here (`libudev` is missing); no Rust was changed.
- For the next shift: a cold dev server cannot take a dozen pages at once. Open one, then four at a time. Two web tests
  need the flags written at their top (`ui/answer.test.ts`, `ui/showcase/showcase.test.ts`).
- To split `moody/control`'s tests, list them with `--collect-only`, cut each name at `[`, and give four processes a
  quarter each. Splitting by full name fails: some parameters hold characters pytest cannot read back.

## Needed from others

- **New-user tester**: look at bugs 2, 3, 4, 6, and 7 again on this branch.
- **Launch lead**: the iPad section on Blender's own plans needs a source that someone has opened. Keep launch traffic on
  `/#pricing` until pull request B is live. Two of your titles were shortened; say if you mind.
- **Demo maker**: a real storyboard run and a real short, for the two film pages. And `live-filmcraft.png` again, with
  FilmCraft in a wide window.

## Only Gus

- Say which pull requests from `ready.md` to open, or one of the whole branch without `moody/sprint/`. If only one, A.
  Until something is merged, no visitor sees any of this work.
- Approve the free credits' sentence (`ready.md`, 4).
- Is yearly billing on sale? If so, `ready.md`, 7, says what to put back.
- `for-gus.md`, list 1, and the question about machine sizes (`ready.md`, P01).
