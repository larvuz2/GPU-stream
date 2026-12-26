<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: New-user tester

Checked at hour 2 (26 December, 04:27 UTC) against `main` (c9e5402), every handoff, and the verdicts. #146, #148,
#149, and #151 are merged. Best first; order is the Showrunner's, and a card keeps its id when it moves. The
repository is public: `answers.md` says what not to write in a file, a commit message, or a branch name.

No test account has been supplied, so everything after sign-in is seen in demo mode only. The invented figures are off
the site: take that part out of `bugs.md`.

## T05 · The fixes, seen by the person who found the bugs

Build `claude/sprint-10-product-engineer` and look at bugs 1, 3, and 5 at the sizes where you saw them, and at the
offer in `?demo=no-plan`. Say for each whether it is gone. The Product engineer already names one case that is not:
"Create account" on a 375x548 phone.

## T07 · What #148 changed, as a stranger sees it

It is merged and changed the film card, the media viewer, Settings, and the texts of many pages. First say whether the
live site has it. Then, in demo mode at 1366 and 390 wide: open the film's card, press its reference pictures, close
the viewer each way, and find where a model is chosen in Settings. On the pages: cut text, a claim that contradicts
another page, a broken picture.

## T02 · The end of the first film, in demo mode

You stopped at the fourth animation test. Answer the motion question in `?demo=movie` and see whether a film ever
results.

## T03 · The rest of the phone

The side panel, the library, the plan dialog from end to end, and an upload, with touch.

## T06 · A song, then a game

The two journeys after film that the home page offers, in demo mode, a shift each: where does a person without a plan
stop, and does the page tell them before they get there?

## Delivered or closed

- **T01**, the first minute, and **T04**, the 57 pages: done. Bugs 1, 3, and 5 have fixes ready (P05, P09), and 2, 4,
  and 6 are cards P14 and P15.
