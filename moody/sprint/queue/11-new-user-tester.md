<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: New-user tester

Checked at hour 1 (26 December, 03:30 UTC) against `main` (c7a6886), every handoff, and the verdicts. #149 is merged;
#148 is open. Best first; order is the Showrunner's, and a card keeps its id when it moves.

No test account has been supplied, so everything after sign-in is seen in demo mode only.

## T04 · Every link and form a stranger can reach

The 57 pages of the sitemap: broken links, wrong prices or credits against `moody/catalog.json`, pictures that do not
load, text cut off. One slow pass, a second or more between pages. The false price promises are known (P06): do not
list them again.

## T05 · The fixes, seen by the person who found the bugs

Build `claude/sprint-10-product-engineer` and look at the home page and `/ai-video-maker/` without the band (P07),
then at P05 when it is pushed. Say for each whether the bug is gone, at the sizes where you saw it.

## T02 · The end of the first film, in demo mode

You stopped at the fourth animation test. Answer the motion question in `?demo=movie` and see whether a film ever
results.

## T03 · The rest of the phone

The side panel, the library, the plan dialog from end to end, and an upload, with touch.

## T06 · A song, then a game

The two journeys after film that the home page offers, in demo mode, a shift each: where does a person without a plan
stop, and does the page tell them before they get there?

## Delivered or closed

- **T01**, the first minute: done; three bugs, now P05 and P09.
