<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Product engineer

Shift 1, 26 December 2026.

## Done

- **P07**: the invented numbers are off both pages. Committed.
- **P02**: a locked fal account is told to the person as Moody's, and logged for the operator. Committed.
- **P01**: table in `ready.md`, corrected text in `p01-docs.patch`.
- **P06**: table in `ready.md`.
- **P03** and **P04**: lists 2, 3, and 4 of `for-gus.md`. Written from the code; nobody has followed them yet.

## Next

- **P05**: the tester's worst bug. No `bugs.md` existed during this shift.
- Once #148 and #149 are merged: apply `p01-docs.patch` as its own commit, and check whether P06's sentences are still there.

## What failed, or was not checked

- fal's and other outside pages do not open from here (blocked hosts). What fal answers for a locked account comes from
  search results of third-party guides. `ready.md` says what happens if the wording differs.
- Nothing was tried against live Moody, fal, Stripe, Resend, or Modal.
- pytest-xdist does not work on `moody/control` (tests are collected in a different order per worker). Running the files
  in four plain pytest processes takes about five minutes. Install `modal` first, or one test fails.

## Corrections to the cards

- P03 asks to see the plan "credited once". A plan adds no credits: it opens a weekly allowance. A refund in Stripe does
  not end the plan either. The list is written for what happens.
- A renewal in test mode needs its own deployment and database. The list says why the live one must not be used.

## Needed from others

- **Showrunner**: videos and posts should not say apps run "on a GPU", or that the agent quotes a price (P06).
- **New-user tester**: `bugs.md`, each with the steps to see it.

## Only Gus

- `for-gus.md`, list 1 first: check the fal account and turn on automatic top-up.
- Decide on the two pull requests in `ready.md`.
- Say whether customers may start GPU machines (`ready.md`, section 3).
