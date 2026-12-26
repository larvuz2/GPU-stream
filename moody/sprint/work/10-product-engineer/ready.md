<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Ready for Gus to decide

Six commits on `claude/sprint-10-product-engineer`, each its own pull request, best first. None touches a file that #146
or #148 changes. Then write-ups that change no file. Pictures are in `shots/`.

## 1. P07: the invented numbers are off the site

Commit `Moody site: take the invented numbers off the home and video pages`. "48,000+", "6,500+", and "12,000+" were
placeholders. The list in `moody/web/src/landing/proof.ts` is empty now, and neither page draws a band while it is.
**To bring it back:** put measured figures in that one list. The layout is made for four.

1. **Reproduced before?** Yes: the built home page and `/ai-video-maker/` both contain and show "48,000+".
2. **Gone now?** Yes: neither built page contains it. Both were looked at before and after in Chromium at 1440 and 390
   wide: no script error, no sideways scroll, and the sections around the gap keep their spacing.
3. **What else could it affect?** Only those two pages read the list. Ran: the full site build (types, 58 pages
   prerendered) and lint. Not looked at: Firefox and Safari.
4. **Stripped?** The band's component and styles stay, so that it returns in one edit.

Risk: very low. The true "3 leading AI models" went with the band; "Powered by" beside it names the same three.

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
| 375x548 (a small iPhone with its bars) | 659, cut | **619, still cut** | 548 |

1. **Reproduced before?** Yes, measured in Chromium: the table.
2. **Gone now?** At the three sizes the card names. Not on a 375x548 phone, where "Continue with Google" is in view.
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

**A line of its own per page (P11) is not built.** The words would live in `site/content/`, which #148 changes. The new
sentence already stops the contradiction on the Blender pages. After #148: an optional line on a page, shown instead of
`START_FREE` in `SitePage.tsx`, with the Launch lead's "300 free credits, no card. Starting Blender needs a plan."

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

The corrected text is `p01-docs.patch` beside this file, held until #148 and #149 merge. It applies to this branch's base
with `git apply`. "Reported" means a merged pull request says so; nothing live was checked from here.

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

Read on `claude/peaceful-franklin-wol1mm` (#148), under `moody/web/src/`. For #148's author; no page was changed here.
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
