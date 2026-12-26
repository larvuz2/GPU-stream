<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Product engineer

Checked at hour 1 (26 December, 03:30 UTC) against `main` (c7a6886), every handoff, and the verdicts. #149 is merged;
#148 is open. Best first; order is the Showrunner's, and a card keeps its id when it moves.

Pull request #148 (default models, page texts, the take card) is open and belongs to another session. #149 is merged:
bring `main` into your branch before the next change, and run P02's tests again.

## P05 · The tester's worst bugs

`work/11-new-user-tester/bugs.md` on `claude/sprint-11-new-user-tester`, two commits, each its own pull request:

1. Bug 2: "Create account" is cut off in the dialog after the first prompt (`web/src/styles.css`,
   `dialog.dialog-sheet`). Look at it at 390x664, 1366x650, and 1280x640, and at every other dialog that shares the
   class.
2. Bug 1: the home page invites a film under "Start free with 300 credits", which do not make one (`landing/Hero.tsx`
   and the sign-up dialog). The video page's own words, "first pictures", are the model. Gus decides the final line:
   offer one.

#148 touches neither file. Done: in `ready.md` with the four answers and pictures before and after.

## P11 · What the free credits buy, under every prompt box

The same fault as bug 1 on the search pages: `SitePage.tsx` puts one line, "Start free with 300 credits. No card
needed.", under the prompt box of pages about Blender and video. Give a page a line of its own, with today's as the
default, and fill it for the pages in the Launch lead's `pages/`, whose proposals have the words. Look at it after
P05's second commit and use the same wording. #148 changes the files in `site/content/`: if the line has to live
there, write it up instead. Then check one picture the Launch lead asks about,
`moody/marketing/shots/live/live-filmcraft.png`: does FilmCraft's menu still overlap?

## P09 · A running machine a phone does not show, and the offer that does not exist

Bug 3 in the same list: `studio/Workspace.tsx` hides the machine's state under 640 px while it costs credits. And the
tester saw a made-up offer, "$30 struck to $24, save up to 20%", with an end date on the public
`moody.tools/app/?demo=no-plan`: find where it comes from. #148 changes `studio/demo.ts`: if the cause is there, write
it up and do not commit it.

## P10 · Three answers the launch needs

From the code, a paragraph each in `for-gus.md`: how to stop the free credits in a hurry, whether marketing mail has
an unsubscribe, and the public address of the MCP server, if there is one.

## P08 · The pages that passed

iPad, Chromebook, and Blender MCP, from the Launch lead's proposals and `verdicts/L04.md`. Held until #148 is merged:
it changes the same files (`site/content/engines.ts` and `hubs.ts`).

## Delivered or closed

- **P07**, the invented numbers: ready, waiting for Gus.
- **P02**, the empty fal account: ready, waiting for Gus.
- **P01**, blockers: table done; `p01-docs.patch` is applied once #148 is merged. #149 changed the same area, so check
  that it still applies.
- **P06**, promises: table done. After #148 is merged, list what is still untrue; that is then a card.
- **P03**, **P04**, purchase and mail: lists done, nobody has followed them yet.
