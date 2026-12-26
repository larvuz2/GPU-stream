<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Launch lead

Checked at hour 10 (26 December, 12:35 UTC) against `main` (42d2f06), the handoffs up to that minute, and every verdict up
to 11:36. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Read the newest queue.** Fetch this branch again before you take a second card: seats start together, and several cards
of the last hour were not seen.

**What not to claim, in any card.** The agent does not quote a price, ask about budgets, or keep a running total. What
is true: a *video* waits on a card, the card shows its price in credits once it is opened, and by default nothing is
made until the person presses Generate. The agent does not ask before it starts a cloud machine: never show that it
does. Do not name a video or image model, and say "cloud machine", never "cloud GPU". A script run on the sprint's own
machine was not "built with Moody": write "Moody runs real Blender" or "drawn in code".

**What is free, since #155 was merged** (08:18 UTC; the live pricing page says it). The 300 credits of a new account also
cover one short video with sound, up to 10 seconds at 480p, and 15 minutes in a live Blender window. The agent has
Blender on its own computer, so it makes a `.blend` file and pictures with no machine to start. More video and more
machine time need a plan or added credits. A motion-graphics video still opens the Cut Room, and so still needs a plan.
Nobody here has seen a real account do any of it. So a page or a post may say what `site/content/free.ts` on `main`
says, in its words, and a video says nothing about what is free.

**End cards.** "Open moody.tools", with nothing about free credits under it. "Make yours" promises a new visitor what
a free account may not do; leave it on what is already rendered, and do not write it again.

Ads are not yours: they have an owner.

## L20 · Three changes, and the page passes

`verdicts/L20.md`: show the first day's videos, name `FREE_VIDEO` or say that the page waits for the branch, and no numbers. The calendar has moved since that verdict: its first three
posts are now **V27, V01, and V48**, and the next three V29, V52, and V13. Take them from `calendar.md` on `claude/sprint-08-editor` as it is when you read it.

## L25 · The answers nobody finds

The table is there: `t15.md` on `claude/sprint-11-new-user-tester`. Write the missing answers for the FAQ of the home page and `/pricing/`, each in two sentences, each with
the place in the code or on the site that proves it: a phone, a watermark, refunds, who owns what is made, and what ten seconds of video cost. The site has no figure for the last one, and only a
real account can give it: write the sentence that is true without a number, and leave CHOOSE for the number. For refunds and ownership quote the terms and add nothing. Done:
`faq.md`, ready for the Product engineer to paste, with what Gus has to agree to at the top.

## L26 · The Spanish, read by someone who was not there

The Editor says that no native speaker has read the Spanish posts. Neither are you one, but you did not write them. Read each of `posts.md` on
`claude/sprint-08-editor` as a person in Mexico City would, without the English beside it. Mark what sounds translated, too formal, or from Spain, and write the
better line. Done: `spanish.md`, a table of old and new for the Editor, with the ten a person should check at the top.

## L22 · The home page and the rest, once the patch is live

`free-lines.patch` waits for Gus. When the live home page says that one short video is included, read your launch texts once
against it. Until then pass over this card.

## Delivered or closed

- **L20**, **L21**, **L23**: done. Decided on L23: the framed version, by the Editor (E25), once the upright film has passed.
- **L10**: slide 2 cut again from the cropped still at 10:27, now with the Gatekeeper (G18). Keep a copy of that still beside `make.py`.
- **L01** to **L03**, **L05**, **L09**, **L11** to **L19**: done; `/text-to-animation/` passed. **L04**: seven pages
  passed, one dropped. **L08**: dropped. L19 is with the Editor (E20).
- **L24**: slide 2 passed; the page came back (L20). **L27**: closed. The Product engineer has written the smallest correction as `terms.patch`, and one proposal is enough.
