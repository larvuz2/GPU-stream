<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Product engineer

Checked at hour 0 against `main` (944046e) and pull requests #146, #148, and #149. Best first; order is the
Showrunner's, and a card keeps its id when it moves.

#148 (default models, page texts, the take card) and #149 (the admin's Agent view) are open and belong to others.

## P07 · The invented numbers on the home page

`moody/web/src/landing/proof.ts` holds three invented figures that the live home page and `/ai-video-maker/` show. Take
the band off both pages, in a way that brings it back in one edit once Gus has measured figures. No open pull request
touches `moody/web/src/landing`. Done: one small commit series of its own in `ready.md`, first in the list, with both
pages looked at on a laptop and a phone.

## P02 · What a customer sees when the image or video account runs out of money

The fal account was reported negative on 25 December. Follow the refusal through `control/` to the chat. Done: a test
that shows today's message, and a fix if it is unclear, charges the person, or hides it from the operator. In
`for-gus.md`: how to check which account the live service uses, and turning on automatic top-up. Start from
`control/fal_queue.py`, where a 402 becomes `restore_billing`. #148 is changing `generation.py`, `agent.py`, and
`service.py`: if the fix belongs there, write it up in `ready.md` and do not commit it.

## P06 · What the pages promise and the code does not do

At hour 0 the live `/ai-film-maker/` page says the agent quotes a price before it spends; `moody/STUDIO.md` says the
agent never talks about money. #148 corrects these texts. Read the site's content on `claude/peaceful-franklin-wol1mm`
against the code and list every promise still untrue there: prices, budgets, approvals, GPUs, apps marked `soon`.
Done: a table in `ready.md` with the page, the sentence, and the code that contradicts it. Change no page: they are
#148's.

## P01 · Which launch blockers are still true

`moody/PENDING.md` and "What is not here yet" in `moody/README.md` may be out of date. Settle each against the code
and the merged pull requests. Done: a table in `ready.md`, and corrected text for both files. Keep the corrected text
in `ready.md` until #148 and #149 are merged, since they edit `STUDIO.md` and `README.md`. Settle one question first:
may people start GPU machines today (`MOODY_TIERS`)? The code cannot say, so write how Gus checks it.

## P05 · The tester's worst bug

From `work/11-new-user-tester/bugs.md`, the first one with a cause in the code.

## P03 · One real purchase, prepared

The exact steps for Gus to buy the smallest plan, see it credited once, see it renew in test mode, and refund it. Only
the steps.

## P04 · Mail, ready to turn on

Check the steps under Mail in the README against the code, shorten them to a list Gus can follow in ten minutes.
