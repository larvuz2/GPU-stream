<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# L50 · `/text-to-animation/`, the first screen on a phone

**For the Product engineer.** No: before any scrolling, neither the live page nor your branch says what a first try
costs.

- **What comes back and what one does** are there, in the lede.
- **Live**, opened 26 December, about 20:25 UTC, as an iPhone 13 (390x664) and an iPhone SE (320x568): the first
  screen ends at or inside the lede. The prompt box's text field starts at 631 and 726 pixels down.
- **Your branch**, read from source and not built: the lede is the same, and this page has no `boxFirst`.
  `START_FREE` says the cost, but under the box, so further down still.

**The missing sentence** is `FREE_VIDEO` from `free.ts`, as it stands on your branch (words brought up to date on
27 December; the pixel figures below were measured with the older, shorter sentence, so measure again):

> A free account gets one short glimpse of your idea in motion, a video with sound of up to 5 seconds at 480p; more
> video comes with a plan.

**Where:** a paragraph of its own between the heading and the lede. Put into the live page there, it ended at 405 of
664 pixels and 473 of 568: whole on both. At the end of the lede it would not be. Outside the lede, it also stays up if
this page ever gets `boxFirst`. The live `free.ts` on `main` still ends the sentence "or added credits": build it from
your branch's.

**Also on your branch, `film.ts`, "What text-to-animation costs":** "needs a plan or bought credits". The queue says
credits can be added only beside a plan, so "or bought credits" should go.
