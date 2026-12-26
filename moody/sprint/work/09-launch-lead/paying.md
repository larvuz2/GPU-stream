<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Answers to the questions before paying (L25)

For Gus, then the Product engineer: entries for the questions on the home page (`web/src/landing/Faq.tsx`) and on
`/pricing/`, from the New-user tester's table (`work/11-new-user-tester/t15.md`). Files and line references are on `main`,
under `moody/web/src` unless said. Nothing was checked in a signed-in account.

| Question | Answer | Proof | Open |
|---|---|---|---|
| What does a short video cost? | It depends on the video's length and resolution. The card shows the price in credits before the video is made. | `site/content/film.ts`, the ad page's cost answer | **CHOOSE:** add "A 10-second 480p draft cost N credits on DATE", with N from a real account. Without N a buyer still cannot size a plan. |
| Can I use it on my phone? | Parts of the studio are laid out for a phone, such as the chat. For working in the apps we suggest a laptop or desktop in a current Chrome, Edge, Firefox, or Safari. | `studio/Composer.tsx` and `studio/NewChat.tsx` docblocks ("on a phone"); `landing/Faq.tsx` (laptop, four browsers) | **CHOOSE:** walk it on a real phone first. Nobody here has. |
| Is there a watermark? | Moody adds no watermark to what you make. A model that generates a picture or a video may add marks of its own that you cannot see. | A search of `moody/` on `main` found no step that draws one; a search proves no more than that | **CHOOSE:** publish only after one free video has been looked at. Cut the second sentence if you know the providers add none. |
| Can I get my money back? | Payments are not refundable, except where the law requires it, such as a right of withdrawal. You can cancel at any time, and the plan runs to the end of what you paid for. | `site/content/legal.ts`, "Refunds" and "Changing or canceling a plan" | **CHOOSE:** say this beside the plan cards, or only in the questions. |
| Who owns what I make? | You keep whatever rights you have in what you put in and in what Moody makes for you. AI results may resemble other people's and may not be protected by copyright where you live. | `site/content/legal.ts`, "Your content" | Nothing about commercial use: the terms do not say it. |
| Is the free account enough for a video? | It covers one short video with sound, up to 10 seconds at 480p. More video comes with a plan or added credits. | `site/content/free.ts`, `FREE_VIDEO` (use the constant) | Needs #155's database step. The home line "Engines and video come with a plan" must change with it (`free-lines.patch`). |
| Can I pay yearly? | No. Plans are billed monthly. | The home cards say "billed each month" and show no yearly switch (New-user tester, bug 6) | **CHOOSE:** true only if no yearly price is active in Stripe (`terms.md`). |
| What happens to my files if I cancel my plan? | Your account and your work are kept for as long as the account is open. Canceling a plan does not close the account. | `site/content/legal.ts`, the privacy policy's retention paragraph | **CHOOSE:** confirm that nothing removes a canceled account's storage. |

The two-answer questions (free video, yearly billing) need the old sentence changed more than a new entry added.
