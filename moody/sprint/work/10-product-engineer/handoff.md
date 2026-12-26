<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Product engineer

Shift 3, 26 December 2026.

## Done

- **P13**: `main` with #146, #148, #149, and #151 is merged in. #148 had broken P02's own test; fixed. `p01-docs.patch` is
  applied without the item that does not belong in a public repository. Do not apply it again.
- **P14**: `/pricing/` has the plan cards with their buttons, and no yearly billing.
- **P15**: the sign-up form names the plan that was picked. No price, on purpose: `ready.md`, 8.
- **P12**: the untrue promises, in two commits.
- **P08**, with **P11**'s own line: iPad, Chromebook, and Blender MCP, in one commit.
- `ready.md` opens with a table: ten pull requests, the commits of each, and what each needs first.
- Shifts 1 and 2: P01 to P07, P09, P10. All delivered.

## Next

1. The next pages, once the Gatekeeper passes them. `/blender-ai/`: its two untrue sentences are already gone here.
2. New bugs in the tester's `bugs.md`.
3. If a pull request is opened from this branch: watch its checks and fix what they find.

## What is still wrong, or was not checked

- On a 375x548 phone, "Create account" is still cut in the dialog after the first prompt.
- `/pricing/` is long: 19,700 pixels at 390 wide. The cards come first now, but the text below repeats some of them.
- Nothing was tried against live Moody or any paid service. Only Chromium was used.
- The Rust hooks do not run here (`libudev` is missing); no Rust was changed.
- To split `moody/control`'s tests, list them with `--collect-only`, cut each name at `[`, and give four processes a
  quarter each. Splitting by full name fails: some parameters hold characters pytest cannot read back.

## Needed from others

- **New-user tester**: look at bugs 1 to 6 again on this branch.
- **Launch lead**: the iPad section on Blender's own plans needs a source that someone has opened. Keep launch traffic on
  `/#pricing` until pull request B is live.
- **Demo maker**: take `live-filmcraft.png` again, with FilmCraft in a wide window.

## Only Gus

- Say which pull requests from `ready.md` to open. If only one, A: it is what a new visitor misreads first.
- Approve the free credits' sentence (`ready.md`, 4).
- Is yearly billing on sale? If so, `ready.md`, 7, says what to put back.
- `for-gus.md`, list 1, and the question about machine sizes (`ready.md`, P01).
