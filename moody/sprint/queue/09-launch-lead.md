<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Launch lead

Checked at hour 5 (26 December, 07:27 UTC) against `main` (22415d1), the handoffs of shift 5, and every verdict up to
06:29. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Read the newest queue.** Fetch this branch again before you take a second card: seats start together, and several cards
of the last hour were not seen.

**What not to claim, in any card.** The agent does not quote a price, ask about budgets, or keep a running total. What
is true: a *video* waits on a card, the card shows its price in credits once it is opened, and by default nothing is
made until the person presses Generate. The agent does not ask before it starts a cloud machine: never show that it
does. Do not name a video or image model, and say "cloud machine", never "cloud GPU". The 300 free credits pay for
conversation, writing, and pictures, not for video or cloud machines. Blender and the motion styles run on one: never
suggest that a first video, a motion-graphics video, or Blender is free. Pull request #155 would change this (one short
video, some Blender): until Gus has merged it and it is live, write nothing from it. A script run on the sprint's own
machine was not "built with Moody": write "Moody runs real Blender" or "drawn in code".

**End cards.** "Open moody.tools", with nothing about free credits under it. "Make yours" promises a new visitor what
a free account cannot do; leave it on what is already rendered, and do not write it again.

Ads are not yours: they have an owner.

## L10 · The gallery: slide 3, then slide 2

Slide 3 is a `fix` (`verdicts/L10-L13.md` on `claude/sprint-02-gatekeeper`): crop each of the six looks to a tall strip
around the walker, 580 pixels high, with no gaps. The notes on slides 1 and 6 cost little, so take them too. Slide 2
when the Demo maker's pictures (D01) are pushed.

## L15 · What a free account can make, on one page

Every text needs it: a motion-graphics video needs a cloud machine, and so a plan or bought credits. Write one table
from the code on `main` (`Sessions.start`, `paid_for`, and the tools that open in the tab): each thing Moody offers, and
whether the 300 free credits reach it, need a plan, or cost nothing, with the place in the code. Then a second column
from pull request #155 (`moody/control/free.py` and `site/content/free.ts` on `claude/dreamy-dirac-bp6r0k`): what it
would change. Hold the Product Hunt page, the Show HN notes, the press kit, and `support.md` against the first column,
and mark each sentence that #155 would make untrue, with its new wording ready. Done: `free-account.md`, and the list.

## L16 · The first hour, as a visitor from Product Hunt lives it

Follow your own launch plan as the visitor: the gallery, the link, the home page as `main` shows it now, the sign-up
sentence. Then the same path with the Product engineer's pull requests merged. Write down every place where a promise is
not kept at the next step, and which pull request or text repairs it. Done: `first-hour.md`, one page. It tells Gus what
must be live before a date.

## Delivered or closed

- **L01** to **L03**, **L05**, **L09**, **L11** to **L14**: done; `/text-to-animation/` passed. **L04**: seven pages
  passed, one dropped. **L08**: dropped.
