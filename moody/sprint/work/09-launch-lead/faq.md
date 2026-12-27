<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Answers to the questions before paying (L25)

## What Gus has to agree to

1. **Price:** give the credits a 10-second 480p draft cost, seen on an account with a plan (a free account cannot make
   one), or publish the answer without a figure.
2. **Phone:** try the site on a real phone first. Nobody here has.
3. **Watermark:** look at one free glimpse first.
4. **Refunds and ownership:** whether to say the terms' own words beside the plans.
5. **Yearly billing and files after canceling:** confirm the two facts in the second table.

For the Product engineer to paste into the questions on the home page (`web/src/landing/Faq.tsx`) and on `/pricing/`.
Questions and gaps are from the New-user tester's `t15.md`. Paths are on `main`, under `moody/web/src`. Nothing was
checked in a signed-in account. The "Open" column is not for the page.

## The five the site does not answer

| Question | Answer | Proof | Open |
|---|---|---|---|
| What does ten seconds of video cost? | A video's price depends on its length and resolution. Its card shows the price in credits before the video is made. | `site/content/film.ts`, the ad page's cost answer | **CHOOSE** the figure: "A 10-second 480p draft cost N credits on DATE." |
| Can I use it on my phone? | Parts of the studio, such as the chat, are laid out for a phone. To work in the apps we suggest a laptop or desktop with a current Chrome, Edge, Firefox, or Safari. | `studio/Composer.tsx` and `studio/NewChat.tsx` docblocks ("on a phone"); `landing/Faq.tsx` (laptop, four browsers) | The second sentence is a suggestion, not a limit anyone tested. |
| Is there a watermark? | Moody adds no watermark to what you make. A model that generates a picture or a video may add marks of its own that you cannot see. | A search of `moody/` on `main` found no step that draws one, which proves no more than that | **CHOOSE:** cut the second sentence if you know the providers add none. |
| Can I get my money back? | From our terms: "Except where the law requires it, such as a statutory right of withdrawal, or where we said otherwise when you bought, payments are not refundable". "You can cancel at any time from your account." | `site/content/legal.ts`, "Refunds" and "Changing or canceling a plan" | |
| Who owns what I make? | From our terms: "You keep whatever rights you have in what you put into the service, such as prompts and uploaded files, and in what it makes for you." "AI results may be similar to results others receive, and they are not guaranteed to be unique or to be protected by copyright or other rights where you live." | `site/content/legal.ts`, "Your content" | Nothing about commercial use: the terms do not say it. |

## Three with two answers today, or none near the plans

| Question | Answer | Proof | Open |
|---|---|---|---|
| Is the free account enough for a video? | It covers one short glimpse of your idea in motion, a video with sound of up to 5 seconds at 480p, made from a picture once you say yes. More video comes with a plan. | `site/content/free.ts`, `FREE_VIDEO`; the constant still ends "or added credits", which a free account cannot buy | Needs #155's database step. The home line "Engines and video come with a plan" must change with it (`free-lines.patch`). |
| Can I pay yearly? | No. Plans are billed monthly. | The home cards say "billed each month" and show no yearly switch (New-user tester, bug 6) | **Do not publish yet.** The live pricing page says "billed monthly or once a year for less" (26 December, 13:26 UTC). True only if no yearly price is active in Stripe. |
| What happens to my files if I cancel my plan? | Your account and your work are kept for as long as the account is open. Canceling a plan does not close the account. | `site/content/legal.ts`, the privacy policy's retention paragraph | Confirm that nothing removes a canceled account's storage. |
