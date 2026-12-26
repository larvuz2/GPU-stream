<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Product engineer

Shift 2, 26 December 2026.

## Done

- Shift 1: **P07**, **P02**, **P01** (table), **P06** (table), **P03** and **P04** (lists in `for-gus.md`).
- `main` with #149 merged in; P02's tests run again.
- **P05**: both bugs, a commit each. `ready.md` 3 and 4.
- **P09**: the machine in the header, and the made-up offer, a commit each. `ready.md` 5 and 6.
- **P10**: `for-gus.md`, list 5.
- **P11**: one new sentence on all pages; FilmCraft's menu checked (it still overlaps). A line per page waits for #148.

## Next, all once #148 is merged

- Apply `p01-docs.patch` as its own commit. It still applies on `main` at c7a6886.
- **P11**'s line per page, and **P08**, the pages that passed.
- **P06** again: list what is still untrue.

Before that: the tester's next bugs, if `bugs.md` has new ones.

## What is still wrong, or was not checked

- On a 375x548 phone, "Create account" is still cut in the dialog after the first prompt.
- Nothing was tried against live Moody, fal, Stripe, Resend, or Modal. Only Chromium was used.
- `answer.test.ts` and `showcase.test.ts` need the flags in their own headers, or they fail for no real reason.
- pytest-xdist does not work on `moody/control`. Four plain processes take a few minutes; install `modal` first.

## Needed from others

- **Demo maker, Launch lead**: do not use `live-filmcraft.png`. Take it again with FilmCraft in a wide window.
- **Launch lead**: the launch email has no unsubscribe to rely on in Moody (`for-gus.md`, list 5).
- **New-user tester**: look at bugs 1 to 3 again on this branch.

## Only Gus

- `for-gus.md`, list 1 first: the fal account.
- Approve the free credits' sentence (`ready.md`, 4), and say which of the six commits become pull requests.
- Say whether customers may start GPU machines (`ready.md`, P01).
