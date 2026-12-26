<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Two sentences of the terms (L27)

A proposal for Gus. Nothing is changed. For the video sentence, use the Product engineer's `terms.patch`, not section 1
here; what that patch leaves alone is section 2. It is a legal text, and I am not a lawyer. Both sentences are in
`moody/web/src/site/content/legal.ts` on `main`, under "Plans, credits, and billing", and were live at moody.tools/terms/
(last updated 25 December) at about 12:45 UTC on 26 December.

## 1. Video

**Today:** "Some features, such as cloud apps and video generation, need a paid plan."

This is no longer true if the free video of #155 works: the live pricing page offers one, and more video can also be
paid for with added credits.

**Replacement (the same whether or not yearly billing is sold):** "Some features, such as cloud apps and video
generation, need a paid plan or added credits, beyond what the free credits cover as described on our pricing page."

**Depends on:** #155's database step having run, so that a free account can make the video (`first-hour.md`); and added
credits really buying cloud apps and video without a plan, as `site/content/free.ts` says.

## 2. Yearly billing

**Today:** "Plans are billed monthly or annually in advance through Stripe and renew automatically, at the regular price
of the plan you are on, until you cancel."

**It seems not to be on sale.** The live home cards say "billed each month", with no yearly price and no switch, and the
switch shows only when a yearly price is on sale (New-user tester, bug 6). The live pricing page still says "monthly or
once a year for less"; the fix for that page waits for your merge and leaves the terms as they are.

- **Not on sale (most likely):** "Plans are billed monthly in advance through Stripe and renew automatically, at the
  regular price of the plan you are on, until you cancel."
- **On sale after all:** change nothing in the terms, and do not merge the removal of yearly billing from the pricing page.

**If it is not on sale, one sentence is not enough.** The terms also speak of yearly billing in the line on weekly
credits, in "Changing or canceling a plan", in the refunds paragraph, and in the promotion paragraphs; and they need
the same change.

**Depends on:** whether Stripe holds an active yearly price for each plan. Only Gus can look.

Change the "Last updated" date with either edit.
