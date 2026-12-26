<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Ready for Gus to decide

Sixteen commits on `claude/sprint-10-product-engineer`, best first in the table. `main` with #146, #148, #149, and #151 is
merged in, and nothing here conflicts with it. Then write-ups that change no file. Pictures are in `shots/`.

| Pull request | Commits | Needs first |
| --- | --- | --- |
| A. The free credits' line (4) | `bef3117` | |
| B. The pricing page sells the plans (7) | `d08cd24`, `a96fb21` | A |
| C. Pages say what is true (9) | `22dc078`, `2d09588` | |
| D. The paused-account message (2) | `6fa0d13`, `0085989` | |
| E. The iPad, Chromebook, and MCP pages (10) | `fc6babf` | A |
| F. "Create account" in view (3) | `dc63667` | |
| G. The demo's real prices (6) | `8e7123d` | |
| H. Sign-up names the plan (8) | `e3c3fc1` | A and G |
| I. The running machine in the header (5) | `217d149` | |
| J. The documentation (11) | `5b04b7c` | |
| K. Blender AI, text to CAD, film maker, storyboard (12) | `7100efc` | A, C, and E |
| L. Return on a phone (13) | `c85e6f0` | |
| M. "Create account" on a short phone (14) | `09afcca` | F |

Each was put on `main` by itself, after what it needs, and compiled there. The tests and pictures are of all of them
together. The simplest choice is one pull request of the whole branch without `moody/sprint/`.

## 2. P02: when the fal account is out of money

Commit `Moody: a locked fal account reads as Moody's own, and the operator is told` (`control/fal_queue.py`, its test).

| | Before | Now |
| --- | --- | --- |
| The person reads | "fal denied access to the queue. Restore provider access." | That Moody's own account is paused, that it is not about their credits, that this request was not charged, and to try later |
| The agent is told | A key problem | A billing problem, and that other fal models are paused too |
| The operator's log | Nothing | An ERROR saying whether to check the balance or the key |
| Charged for the picture | No | No |

The cause: a locked account is reported to answer 403, as a bad key does, and only 402 was read as money.

1. **Reproduced before?** Yes: the new tests failed on the old code, showing the message above and an empty log.
2. **Gone now?** In tests, through the chat and the real fal client against a scripted fal: the message is shown, nothing
   is charged for the picture, and the same request runs once the account is paid. Not seen on the live service.
3. **What else could it affect?** Every fal call shares this code. A 403 that does not name a lock is still an access
   problem, now logged as well. Ran: all of `moody/control`, 3,220 passed and 196 skipped. One test first failed because
   `modal` was not installed here, and passed once it was.
4. **Stripped?** Yes.

**Shift 3:** #148 takes the provider's name out of what a person reads, so on the merged tree the message said "the model
service" to them and "fal" to the agent, and this change's own test failed. The second commit names no provider at all.

Risks. The wording it looks for ("User is locked") comes from third-party reports, not fal's documentation, whose pages
could not be opened from here; if fal words it otherwise, the old message shows, but the ERROR is still logged. And the
agent's own turn is still charged when its picture is refused, since the turn did run.

Checks for both: every `pre-commit` hook that reads Python, web, or text files passed on the whole tree. The Rust hooks
were not run in full: this machine lacks `libudev`, which stops them building, and no Rust changed. CI runs them.

## 3. P05, bug 2: "Create account" is in view after the first prompt

Commit `Moody studio: the guest sign-in's Create account button is in view` (`components/AuthDialog.tsx`). Empty space
around the logo and the divider pushed the button past the sheet's end. Pictures: `shots/p05-dialog.jpg`.

| Window | Button's bottom edge, before | Now | The sheet ends at |
| --- | --- | --- | --- |
| 390x664 | 688, cut | 648 | 664 |
| 1366x650 | 628, cut | 588 | 605 |
| 1280x640 | 629, cut | 589 | 595 |
| 375x548 (a small iPhone with its bars) | 659, cut | 619, cut; fixed by 14 | 548 |

1. **Reproduced before?** Yes, measured in Chromium: the table.
2. **Gone now?** At the three sizes the card names. The 375x548 phone is 14.
3. **What else could it affect?** The sheet's own style is untouched, so the other dialog that uses it (how did you find
   us) is as it was. The site's sign-up dialog has 8 pixels less around its divider: its button is in view at 390x664 and
   1366x650, checked with a stand-in for the sign-in service.
4. **Stripped?** Three class names.

Risk: low. If GitHub sign-in is also on, its button is about 58 pixels more and the cut returns at these sizes. The demo
shows Google alone; which are on live was not checked.

## 4. P05, bug 1, and P11: what the free credits do not open

Commit `Moody site: the free credits' line says what they do not open`. The line was written three times; it is now one
sentence in `lib/startFree.ts`, shown on the home page, under the prompt box of 53 more pages, and in the sign-up dialog.
Pictures, before and after: `shots/p05-line.jpg`.

**The words are yours.** To change them everywhere, change that one line:

- In the commit: "Start with 300 free credits for your first pictures, no card needed. Video and engines come with a plan."
- The Showrunner's, shorter: "300 free credits for your first pictures. No card needed." It leaves the plan unsaid.

I recommend the longer one: the box above it invites a film, and the refusal comes only after the person has signed up.

1. **Reproduced before?** Yes: every one of those pages said "Start free with 300 credits. No card needed." The control
   plane refuses video and cloud apps to an account that never paid (`Sessions.paid_needed`).
2. **Gone now?** Yes: no built page has the old line. Looked at on the home page at 320, 390, and 1366 wide.
3. **What else could it affect?** Text only: it wraps to two lines at 390 and three at 320, with no sideways scroll.
4. **Stripped?** Yes.

A line of its own for a page is part of 10.

## 5. P09: a running machine is named in the header

Commit `Moody studio: a running machine is named in the header while the panels are hidden` (`studio/Workspace.tsx`). The
header says "1 machine on"; a press shows the panels, where it can be stopped. Pictures: `shots/p09-machine.jpg`.

1. **Reproduced before?** From the tester's report and the code, which draws machines only in the panels. I took no
   "before" picture of my own.
2. **Gone now?** Yes, in the demo (`?demo=time-limit`) at 320, 390, and 1366 wide, pressed at each. Not seen on a real
   machine.
3. **What else could it affect?** It also shows on a laptop with the panels folded away, on purpose. At 320 wide it leaves
   the project's name only a letter or two. Apps in the person's own tab are not counted: they cost nothing.
4. **Stripped?** Yes.

Not done: the chat's "Show on screen" link, 16 pixels tall on a phone. The branch `claude/zen-edison-fql3b1` also changes
this file, in other places; the two merge without a conflict there.

## 6. P09: the public demo shows real prices

Commit `Moody demo: the public demo shows the catalog's prices, not an invented offer` (`lib/demoOffers.ts`, its test). The
offer came from the demo's stand-in for the server: every scene without a special name got a "Launch offer" and raised
prices. #148 does not touch that file.

1. **Reproduced before?** Yes: the new check fails on the old code.
2. **Gone now?** Yes: `?demo=no-plan` shows $20, $100, and $200, nothing struck, in the plan dialog and on the pricing page.
3. **What else could it affect?** The demo only; the live page reads the server. The invented offer is still there for
   whoever builds it, at `?demo=launch-offer` and the other named scenes, so a person who types one still sees it.
4. **Stripped?** Yes.

The recording rule can stay as it is until this is deployed.

## 7. P14: the pricing page sells the plans

Commits `Moody site: the pricing page has the plan cards and their buttons` and `... says nothing of yearly billing`. The
home page's own section stands under the page's opening, and every "Pricing" and "See pricing" there leads to it. Before
and after: `shots/p14-pricing.jpg`.

1. **Reproduced before?** Yes: no plan button in a page 17,076 pixels tall at 390 wide, and four links to itself.
2. **Gone now?** Yes, on the built page: the first button ends at 1,882 pixels at 390 wide and at 1,338 at 1366. It opens
   the home page's sign-up with the plan in the address.
3. **What else could it affect?** All content pages share one script, so each loads about 8 KB more (124 to 132 KB
   compressed). The home page's buttons go to `/?plan=...#signup`, the same place as before. Live offers were not read here:
   without a server the cards show the build's list prices, as the home page does.
4. **Stripped?** Yes. The three bullets of plans further down stay, for search engines and readers without a script.

**If yearly billing is on sale**, the cards show it by themselves. Then put back, in `hubs.ts`, the `pricing` entry: "a
monthly or annual plan" in `description`, "billed monthly or yearly" in `lede`, and "billed monthly or once a year for
less" in "Moody plans and prices"; or revert `a96fb21`. The terms still describe annual billing; I left them, since they
are a legal text.

## 8. P15: the sign-up form names the plan

Commit `Moody site: the sign-up form names the plan that was picked`. It says "You picked Lite, billed monthly. Create your
account first, then pay in the studio." Pictures: `shots/p15-dialog.jpg`.

**Not as the card put it:** it names no price. A promotion can change the price, the dialog does not read the offers, and
a wrong price at that step is worse than none; the card just pressed and the checkout both show it.

1. **Reproduced before?** From the tester's report and the code, which had one sentence for everyone.
2. **Gone now?** Yes, at 390x664 and 1366x650 with a stand-in sign-in service, with "Create account" in view.
   The choice survives: the confirmation mail is asked to return to `/app/?plan=plus&interval=month`, and the demo studio
   opened at that address shows "Choose a plan". Not tried with a real account or Google.
3. **What else could it affect?** Only that line. Without a plan, or with one that no longer exists, it is as before.
4. **Stripped?** Yes, with three checks added to `offers.test.ts`.

## 9. P12: what the pages promised and the code does not do

Commits `Moody site: take back promises the product does not keep` and `... the rest of the promises ...`. Text only: every
row of the P06 table below. "On a cloud GPU" became "on a cloud machine" wherever a page says that an app runs on one.
It stays where a GPU is really meant: rendering on a GPU size, the Unreal Editor, and the names of those pages.

1. **Reproduced before?** Yes: each sentence was read on `main` after #148, against the code named in the table.
2. **Gone now?** Yes, in the built pages.
3. **What else could it affect?** Search engines read some of these lines, among them one page description and two
   headings. The prompt box's line now ends "and works in it with you", with no place named.
4. **Stripped?** Yes. This was again a search for known phrases, not a reading of all 58 pages.

## 10. P08 and P11: the iPad, Chromebook, and Blender MCP pages

Commit `Moody site: the iPad, Chromebook, and Blender MCP pages say what a machine needs`. One commit, not three: they share
the new line under the prompt box, "300 free credits, no card. Starting Blender needs a plan." Pictures:
`shots/p08-pages.jpg`.

Changed from the proposals:

- **iPad:** "Is there a Blender app for iPad?" is left out whole, not only its link: nobody here could open a source for
  its claims about Blender's plans. The shelf example is left out because the page already has it.
- **Chromebook:** the table is two bullets; the page's template has no tables.
- **MCP:** the `claude mcp add` line is not printed, since it needs the live address; the page says where to copy it. The
  tools listed match `control/api.py`.

1. **Reproduced before?** Yes: the three pages offered free credits beside Blender and did not say it needs a plan first.
2. **Gone now?** Yes: looked at 390 and 1366 wide, no sideways scroll and no script error.
3. **What else could it affect?** Those three pages. Any page can now carry a line of its own under the box.
4. **Stripped?** Yes.

## 11. P01: the documentation

Commit `Moody docs: what is still not checked, brought up to date`. `p01-docs.patch` without its second item in PENDING,
which does not belong in a public repository. The table under P01 below is the reason for each line.

## 12. P08: the four pages that passed since

Commit `Moody site: the Blender AI, text to CAD, film maker, and storyboard pages say what a plan opens`, from the Launch
lead's proposals and the Gatekeeper's second round in `verdicts/L04.md`.

Changed from the proposals:

- **Two titles are shorter**, since a search page cuts long ones: "Text to CAD: A Dimensioned PDF or DXF From Words" and
  "AI Storyboard Generator: Consistent Frames". The proposed ones ran to about 70 characters with the brand.
- **Blender AI:** the opening's sentence about generated images and taking the controls is gone; the body says both. With it
  the opening pushed the prompt box off a phone's first screen.
- **Storyboard:** the names of image models are out, as the Gatekeeper asked. "The detective in panel one is the detective
  in panel forty" now says both are drawn from the same picture. The proposal's answer about sketches is joined to the one
  already there. "How many frames" waits for a real run.

1. **Reproduced before?** Yes: the four pages offered free credits for work that needs a plan, or said it only in an answer
   far down, against `paid_for` in `control/service.py`.
2. **Gone now?** Yes: opened at 390 and 1366 wide, no sideways scroll, no script error; the first screens at 390 looked at.
3. **What else could it affect?** Those four pages, and what a search engine shows for two of them.
4. **Stripped?** Yes.

## 13. Bug 7: return on a phone

Commit `Moody web: on a touch screen, return starts a new line and the button sends` (`lib/enterKey.ts`, its test). The
rule was written four times, in the home page's box, the video page's, the visitor's answer, and the chat; it is now once.
Before and after: `shots/bug7-return.jpg`.

| Pressing return after "one" | Before | Now |
| --- | --- | --- |
| Phone: home page, video page, chat | Sent | A new line; the button sends |
| Laptop: the same three | Sent | Sent |
| The question's hint on a phone | "Press Enter in the empty message box ..." | "Tap an answer, or write your own below." |

1. **Reproduced before?** Yes, in Chromium's phone emulation on the old code beside the new.
2. **Gone now?** Yes, the same way. No real phone's keyboard was used, and the visitor's answer box was not pressed.
3. **What else could it affect?** Every device whose main pointer is a finger. On a tablet with a keyboard, return is also a
   new line now and Ctrl or Command with it sends; this is held by the test, not tried on a tablet. A laptop with a touch
   screen reports its trackpad and is as before.
4. **Stripped?** Yes.

## 14. Bug 3, the rest: "Create account" on a short phone

Commit `Moody studio: the sign-in sheet shows its button on a short phone` (`styles.css`, one value). The sheet stopped at
three quarters of the screen. Before and after: `shots/bug3-short-phone.jpg`.

| Window | Button's bottom edge, before | Now | The sheet ends at |
| --- | --- | --- | --- |
| 375x548 | 619, cut | 518 | 548 |
| 320x568 | 624, cut | 538 | 568 |
| 390x664 | 648 | 634 | 664 |
| 390x844, 1366x650 | in view | unchanged | |

1. **Reproduced before?** Yes: the table. "Before" has pull request F in it; M needs F to reach these numbers.
2. **Gone now?** Yes, in the demo, with Google and email shown. With GitHub's button as well, about 58 pixels more, it
   would be cut again on the two short phones.
3. **What else could it affect?** The other dialog drawn as this sheet may stand up to 101 pixels taller on a short phone.
4. **Stripped?** Yes.

## Checks for 12 to 14, shift 4

All 35 of the web's tests, one of them new, types, lint, and the build of 58 pages passed. `ruff`, `codespell`, and the
vendored-skills hook passed on the whole tree. Left out: the Rust hooks, the two hooks that build with Rust, and
`web-lint`, which does not read Moody's web. `moody/control`'s tests were not run again: no Python and no catalog
changed. K, L, and M were each put on `main` by themselves, after what they need, and compiled. Only Chromium was used.

## Checks on the merged tree, shift 3

All 34 of the web's tests, types, lint, and the build of 58 pages passed. All of `moody/control`: 3,374 passed, 196
skipped. Every `pre-commit` hook for Python, web, and text files passed. The Rust hooks were left to CI: this machine
lacks `libudev`, and no Rust changed. Firefox and Safari were not tried. Commits A to C, F, and H to J reached this branch
before this last run of the hooks.

## Checks for 3 to 6

All 33 of the web tests, types, lint, and the build of 58 pages passed. `main` with #149 is merged in, and all of
`moody/control` was run on it for P02: 3,306 passed, 196 skipped. The Rust hooks were skipped: no Rust changed. Firefox and Safari were not
tried. One slip: commits 3 to 5 were pushed to this branch minutes before `pre-commit` ran; it then passed.

## P11: FilmCraft's menu still overlaps

Yes. The version the site serves, opened at the size of that picture (919 by 473), draws "Discord" and the toolbar over
"Graphics and Titles", "View", and "Window" (`shots/p11-filmcraft.jpg`). At 1400 wide it does not. So do not use
`live-filmcraft.png` in the launch; take it again with FilmCraft in a wide window. FilmCraft is built elsewhere and copied
in, so the fix belongs there.

## P01: which blockers are still true

The corrected text is commit 11. "Reported" means a merged pull request says so; nothing live was checked from here.

| What the files say | Today | From |
| --- | --- | --- |
| Payments ran only against a scripted Stripe | **Still true** as far as the repository shows | No pull request reports a real payment |
| Mail ran only against a scripted Resend | **Still true** | #125: no real mail sent |
| GPU tiers wait for Modal to start GPUs | **Out of date**: T4 machines were started. Whether customers may start one is unknown, see below | #50 |
| No real model has answered; Anthropic never reached | **Out of date** | #102, #118, #120: live turns on the deployed service |
| fal used only for sound | **Out of date** | #78, #143: films and pictures |
| Transcripts, charges, sign-up source, memory only in the tests' database | **Out of date** as a whole; the memory caps under two writes at once are still unproven | #113, #114, #144, and the 654 credits charged for an idle machine |
| Summarizing a very long conversation is unmeasured | **Not settled**: nothing found either way, kept | |
| The GitHub App ran only against stand-ins | **Partly out of date**: two live projects are linked; the agent's GitHub tools there are unchecked | #48 |
| Epic connection only against stand-ins | **Still true**, and matters less: Unreal needs no Epic sign-in | #84 |
| A person's own Anthropic key or ChatGPT plan, never against the real service | **Still true** as far as the repository shows | |
| PENDING: ads, mail, `play.moody.tools`, the Unreal hand-over, clean-up | **Unchanged**: each waits on something outside the code | |
| PENDING had no item for payments or the fal balance | **Added** in the patch | |

**May people start GPU machines today?** The code cannot say. Two ways for Gus to check:

- In Moody, on an account with a plan, open a project's Environment panel. Studio, Pro, and Max are the GPU sizes; if they
  cannot be chosen, GPUs are off.
- `MOODY_TIERS` in the Modal Secret `moody`. Unset means `cpu` alone; GPUs need `t4`, `l4`, or `a10` in it.

## P06: what the pages promise and the code does not do

Read on #148 before it was merged, under `moody/web/src/`. #148 fixed some of it and commit 9 the rest.
The rule most of them break is in `control/agent.py`'s prompt: "Never ask about credits, quote a price, or talk budgets."
A price does appear, on a video's card and on the page's line under a finished step, so the fix is who says it.

| Page text | What the code does |
| --- | --- |
| `video-landing/page.ts:327` "Moody tells you what the voice will cost before it makes it" | Untrue. Only a video waits on a card with its price |
| `site/content/compare.ts:264` The agent "says what will cost credits" | Untrue: the prompt's rule |
| `site/content/engines.ts:1020` "a step that spends them, such as a larger machine, is asked about first" | Untrue: the agent starts a machine when the work needs one and never asks about spending |
| `site/content/hubs.ts:577` "Unreal Engine runs on a GPU tier with your own Epic account" | Untrue twice: it builds on `builder`, without a GPU, and needs no Epic account |
| `site/content/games.ts:359`, `generate.ts:800`, `design.ts:337` The agent runs it "and says what it cost" | The page's line says it, not the agent |
| `site/content/film.ts:271` "asks before it locks the story, the look, each reference ... and every full render" | Too strong: "Asking is rare", and an untouched card goes on with the recommendation after a minute |
| `site/content/film.ts:805` "each is approved before the next is written"; `landing/Product.tsx:73` "It asks before it decides" | Too strong, for the same reason |
| `landing/PromptBox.tsx:57`, `site/content/compare.ts:59, 83, 141, 157, 185, 317`, `hubs.ts:370, 592` apps open "on a cloud GPU" | Depends on `MOODY_TIERS`. Starter and Builder have no GPU, and the agent picks the smallest that does the task. "On a cloud machine" is always true |
| `site/content/film.ts:139, 394` how far the free credits go "depends on what you make" | Misleading: the free credits do not open video or cloud machines (`Sessions.paid_needed`) |

Nothing marked `soon` is named on any page, and Nuke is said to be for Moody's team only. This was a search for the words
of prices, asking, GPUs, and free credits, not a reading of every sentence on 58 pages.
