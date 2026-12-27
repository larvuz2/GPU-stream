<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Ready for Gus to decide

**The one pull request is written out in `pull-request.md`**: the commands, tried in a fresh clone, the text, and what comes before and after.
Not `moody/sprint/` alone has to stay out, as this page said before; that page names all three.

**Take this first: `free-lines.patch`.** Since #155 the live pages disagree: some offer a free account one short video, while the
home page, its answers, the video page, and the guest sign-in say that video needs a plan. The patch corrects only those lines, on
`main` alone (24). Then the whole branch.

The branch has `main` up to f6434bf in it, merges with the patch (made again on #159, 27 December) cleanly, and every text now agrees with #155. Pull requests that
change pages (A, B, C, E, H, K, P, Q, and R) can no longer be opened one by one: W corrects all of them together. **The simplest choice is
the one in `pull-request.md`.** What can still go alone: D, F, G, I, J, L, M, N, O, S, T, U, V, Y, Z, AA, AB, AC, and AE.
Below them are write-ups that change no file. Pictures are in `shots/`.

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
| N. The music goes on after the voice (15) | `806987e` | |
| O. The price beside Generate (16) | `894ba06` | your yes |
| P. What text to animation costs (17) | `b15ee60` | |
| Q. The music, voice, and sound pages' free line (18) | `77390ef` | A and E |
| R. A shorter pricing page (19) | `13d41d8` | A, B, and E |
| S. "Show on screen" for a thumb (20) | `1b7fb79` | |
| T. A motion video's peaks (21) | `5743902` | N |
| U. A word stays in its box (22) | `61de3f3` | |
| V. A year without a comma (23) | `0c9b307` | |
| W. What the free credits cover (24) | `a928a5d`, `4597110`, `4d91561` | A, B, C, E, H, K, P, Q, and R |
| X. Machines and games say what needs a plan (25) | `0a6da73`, `e866cb3` | W |
| Y. A new game's card says what needs a plan (26) | `7cf94c3` | |
| Z. A tall code film (27) | `8a1bca7` | |
| AA. Two videos on the animation page (28) | `aa32a2a` | you have listened |
| AB. A lighter home page on a phone (29) | `776b4a1` | |
| AC. The peaks of the other Cut Room tools (30) | `c197abf`, `83230ba` | T |
| AD. The free credits' line on a laptop (31) | `6419e7b` | goes with A |
| AE. The home page's pictures on a phone (32) | `3bbf54d` | AB |
| AF. The sign-up button with GitHub sign-in on (33) | `04f6aad` | F and M |
| AG. Films under the prompt box on two pages (34) | `6f0de6f` | AA |
| AH. The Builder machine's hardware once (35) | `0a9ce03` | |
| AI. The film cards' titles (36) | `0814a62` | |
| AJ. "Create account" on the smallest phones (37) | `0a69f72` | W; **without it the branch makes live worse there** |
| AK. "A plan", not "added credits" (38) | `d0cf5bb` | W |
| AL. A PNG does not stay sharp (39) | `6c5656f` | |
| AM. Billing tells a free account what it can start (40) | `daff7d6` | |
| AN. The old plan line (41) | `f1cd6ae` | |
| AO. One film at a time (42) | `fdb5076` | AA |
| AP. The studio's keyboard and focus (P32) | `f2ce2b5` | |
| AQ. The demo starts FilmCraft itself (P23) | `8599763` | |
| AR. The README's test command | `eeccefe` | |
| AS. A scheduled task's credits (43) | `9e49927` | |
| AT. An unsaved scheduled task is kept (44) | `5df31af` | |
| AU. Machine time comes on top (45) | `fdd0d64` | AS |
| AV. The Cut Room needs a plan (46) | `930f7fb` | W |

A to S were each compiled on the `main` of their day, after what they need. The tests and pictures are of all of them together.

## P54: whoever comes from a film finds the chat (`film-visitors.patch`, not in the branch)

The empty prompt box of the home page says "Chat it here: a short cartoon of my cat falling off the table" where it said "What do you want to create?".
It is an example, gone as soon as someone types, and one the free video can make. `shots/s23-film-visitors.jpg`: left is now, right is with the patch.

1. **Reproduced before?** What the page says, yes. That a film's viewer is lost there is the tester's reading (`t39.md` of that seat, its second half), not a measurement.
2. **There now?** In Chromium, in the demo build. Nothing on the first screen moves by a pixel at 390x664, 320x568, or 1366x768.
3. **What else could it affect?** Every visitor of the home page sees it, not only those of a film. A screen reader still hears "What do you want to
   create?", the field's label. The other pages keep their own examples. The patch applies to `main` alone (8c523b82) and to this branch; types, lint,
   and the web tests pass on both (42 and 44).
4. **Stripped?** Yes: one constant and the line that uses it.

**Not recommended any more.** T41 (`t41.md` of the tester's seat) found no difference in whether four model readers type, or what. It stays out.

**Not known:** nobody sent this prompt to Moody, so what a free account gets for it was not seen.

**Left out: an example for each film.** The feed's post texts hold no address with `utm_campaign`, so there is nothing to match, and a list in the code would need
a new line for every film. **An option:** "A free account starts with 300 credits, no card needed." under the box takes no more lines at the three sizes either. The
line is this branch's own (`START_FREE` in `lib/startFree.ts`), so it is not in the patch.

## P55: bugs 28 and 29 of the tester, both left

- **28, the sign-in sheet over the sketch.** Seen again: on a phone the sheet takes 512 of 664 pixels, from 152 down, and the sketch is 205 high. Neither a longer wait nor a
  scroll makes room for both. What would is a choice for Gus: a sheet with Google alone and the email form behind a button, or no sheet once a sketch is
  drawn, since the bar "Sign in to read the whole reply and keep going" is already under it. The second is the smaller change and may cost sign-ups.
- **29, links by hue alone.** #159 decided it in so many words ("blue, never underlined"). Not undone here. An underline only for links inside a sentence would answer the
  tester.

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

The chat's "Show on screen" link is 20. The branch `claude/zen-edison-fql3b1` also changes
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
4. **Stripped?** Yes. R takes out the three bullets of plans further down; the cards are in the page without a script.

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

## 15. P22: a motion video's music stopped with the voice

Commit `Moody Cut Room: a motion video's music plays on after the voice ends` (`motionkit/sound.py`, its test). The filter
that lowers the music under the voice ends when its key, the voice, does. The key is now padded with silence, as `edit.py`
and `explainer.py` already did; those two never had the fault.

| A 90-second mix, voice for the first 80 | Before | Now |
| --- | --- | --- |
| While the voice speaks | -16.1 dB | -16.1 dB |
| 82 to 87 seconds, music alone | Digital silence | -27.7 dB |

1. **Reproduced before?** Yes: the new test failed on the old code with a level of exactly 0, and the table.
2. **Gone now?** Yes, in the mix that `cutroom motion` lays under its picture. Measured, not listened to.
3. **What else could it affect?** Only a scene with both a voice and music. The mix takes as long as before. All of
   `addons/modal/cutroom`: 651 passed, 15 skipped, on Python 3.13 (the image has 3.14) and FFmpeg 6.1.
4. **Stripped?** Yes: one filter and a comment.

It reaches people when the Cut Room's image is built again. Faults 2, 4, and 5 of the Scout's list are 21 to 23; 3 is below.

## 16. P21, bug 8: the price beside Generate

Commit `Moody studio: a video's card shows its price beside Generate before it is opened`. #148 left the price out of the
closed card on purpose, and seven pages say that it is there, so **this one needs your yes**. If you say no, the pages
should change instead. Pictures: `shots/p21-price-phone.jpg`, `shots/p21-price-laptop.jpg`.

1. **Reproduced before?** Yes: `?demo=take` showed "Generate" alone at 390 and 1366 wide.
2. **Gone now?** Yes: "Generate 18 credits" at both. Not seen on a real account.
3. **What else could it affect?** At 390 wide the two buttons no longer fit on one line, so the card is 36 pixels taller.
   A card already answered keeps its buttons at the left. No other branch had touched the file since #148.
4. **Stripped?** Yes: one condition, two lines of style that keep the wrapped buttons at the right, and the docblock.

## 17. P20, first half: what text to animation costs

Commit `Moody site: the text to animation page says what a plan opens`: the two texts of the Launch lead's proposal, which
the Gatekeeper passed (`verdicts/L10-L13.md`), word for word.

1. **Reproduced before?** Yes: the page answered "Is there a free tool?" with the free credits, and `Sessions.start` refuses
   a cloud machine to an account that never paid.
2. **Gone now?** Yes, in the built page.
3. **What else could it affect?** That page, and the answer search engines read from it.
4. **Stripped?** Yes.

**The two videos are not added.** The proposal and the verdict both ask for two things first: someone opens the sources of
V13's facts, and someone listens to both videos. The Gatekeeper also suggests V43 in place of V13.

## 18. Bug 10: the free line on the music, voice, and sound pages

Commit `Moody site: the music, voice, and sound pages say what the free credits make`. The tester found it on the music
page; the other two had the same line, "for your first pictures".

| Page | Now |
| --- | --- |
| Music | "300 free credits, no card, for your first songs. Mixing in SoundCraft needs a plan." |
| Voice | "300 free credits, no card, for your first readings. Laying them under a video needs a plan." |
| Sound effects | "300 free credits, no card, for your first sounds. Mixing in SoundCraft needs a plan." |

1. **Reproduced before?** Yes, on the built pages, against `paid_for` in `control/service.py` and `PLAN_TOOLS` in
   `control/agent.py`, which hold back video and machines but not sound.
2. **Gone now?** Yes: all three at 390 and 1366 wide, no sideways scroll and no script error.
3. **What else could it affect?** Those three pages. How many songs 300 credits make is not said, since I could not check it.
4. **Stripped?** Yes.

## 19. P19: a shorter pricing page

Commit `Moody site: the pricing page says each thing once`. Before and after at 390 wide: `shots/p19-pricing.jpg`.

| Width | Before | Now |
| --- | --- | --- |
| 390 | 19,716 pixels | 14,672 |
| 1366 | 11,773 pixels | 9,232 |

Gone: the list of plans, the packs, the four steps, and the list of apps, which the cards and the facts under them say or
which are not about price; and four of the eight related pages, all in the directory below. All six questions stay.

1. **Reproduced before?** Yes: the table.
2. **Gone now?** Yes. What is left is mostly the plan cards (2,674), the directory of every page (3,453), and the footer
   (2,030), which other pages share, so I left them.
3. **What else could it affect?** Search engines find about 600 fewer words there. Plan prices are still in the cards, which
   the build writes into the page, and in the text file for language models. The line that a plan gives some percent more
   than its price buys is gone; no card says it.
4. **Stripped?** Yes: the helpers that only the old text used went with it.

## 20. P24, the end of bug 5: "Show on screen"

Commit `Moody studio: "Show on screen" in the chat is a finger's size on a touch screen`.

1. **Reproduced before?** Yes: 16 pixels tall in Chromium's phone emulation.
2. **Gone now?** Yes: 44 pixels to press, tried at its top and bottom edge; the line itself is as tall as before.
3. **What else could it affect?** Nothing with a mouse: measured the same at 1366 wide.
4. **Stripped?** Yes, two class names.

## 21. The Scout's fault 5: a motion video peaked over -1 dBTP

Commit `Moody Cut Room: a motion video's sound peaks under -1 dBTP once it is encoded` (`motionkit/sound.py`, `render.py`, a
test). The mix was held to -1.5, then the AAC encoder added to it: four of the seven example videos on the site are over
-1, the worst at +1.7.

| 28 mixes: the 7 examples' voices, each alone and with 3 kinds of music | Before | Now |
| --- | --- | --- |
| Files over -1 dBTP | 6 | 0 |
| The worst | +2.9 | -1.1 |

**Not as the Scout put it:** aiming at -2 is not enough. Five of the 28 were still over, one at +0.8, and no encoder setting
tried removed it. So the encoded file is measured and, if it is over, made again that much quieter.

1. **Reproduced before?** Yes: the table, and the new test measures the plain encoding over -1 beside the new one.
2. **Gone now?** Yes, and in a whole rendered example: -1.3, with sound and picture where they were, to the sample.
3. **What else could it affect?** Only `cutroom motion`. A file that was over is quieter by about what it was over; the others
   are as loud as before. It takes one to four seconds more.
4. **Stripped?** Yes. The encoder's noise substitution is also off: each player draws that noise anew, so a measurement
   does not hold for it.

**Corrected in shift 8:** it also made those files up to 5 dB quieter as a whole. 30 replaces how it is done, so take T and AC together.

## 22. The Scout's fault 2: a word landed outside its box

Commit `Moody Cut Room: a phrase with a box of its own arrives inside it` (`styles/words.py`, a test). Before and now:
`shots/fault2-box.jpg`; in the third picture, "CELLS" landed on "YOUR OWN".

1. **Reproduced before?** Yes: the new test failed on the old code, a word 34 pixels past its box.
2. **Gone now?** Yes, in the test and in the rendered example.
3. **What else could it affect?** Phrases with a `box`: 17 of the 230 frames compared in that example. A word that fills
   its box now lands without growing past it, so its hit is softer. Phrases without a `box` are as before.
4. **Stripped?** Yes.

## 23. The Scout's fault 4: a year read 1,935

Commit `Moody Cut Room: a counter can show a year without a comma` (`styles/words.py`, a test, the skill's page). A counter
takes `separator`, as the charts do; `""` leaves the comma out. A draft made from a script writes the number as the script
does.

1. **Reproduced before?** Yes: the new test failed on the old code, showing "1,935" and "$1,250" for "1935" and "$1250".
2. **Gone now?** Yes, in the test. Not looked at in a rendered video.
3. **What else could it affect?** A scene that names no `separator` keeps its comma. A negative amount now reads -$5, not
   $-5. A draft of a script that says "1500 people" shows 1500.
4. **Stripped?** Yes: the counter's own number writer is gone, for the shared one.

## The Scout's fault 3: not changed

The clear edge at the right is 65 pixels of 1080, and the sprint keeps 130. I read no platform's own figure: in one search,
third-party pages gave TikTok 120 at each side and 180 to 300 at the right below the middle
([Socialync](https://www.socialync.io/tools/safe-zones/tiktok), [AdKit](https://adkit.so/tools/safe-zones/tiktok)), and
[TikTok's help](https://ads.tiktok.com/help/article/video-ads-specifications?lang=en) says that it depends on the caption.
The figure is shared by all seven styles, so changing it moves every vertical video's layout. It is a card of its own.

## 24. P25, bug 13: the pages agree on what is free

`free-lines.patch` (also what `4597110` and `4d91561` carry) and commit `Moody site: the pages say what the free credits cover since
#155`. The words come from #155's `site/content/free.ts`, so a number changed in the catalog changes them all. Picture: `shots/p25-home.jpg`.

| Where | Before | Now |
| --- | --- | --- |
| Under the prompt box, on the home page and most others | "Video and engines come with a plan." (on this branch) | "They cover your first pictures and one short video with sound; more video comes with a plan." |
| Home page: prices and answers | "Engines and video come with a plan" (live) | The free video and Blender minutes, then what a plan adds |
| Blender on iPad, Chromebook, Blender AI | "Starting Blender needs a plan." (on this branch) | 15 free minutes, then a plan |
| Blender MCP | On `main`, the 15 free minutes | A plan: the control plane opens no free minutes to an API key |

1. **Reproduced before?** Yes: read in the built pages of `main` and of this branch, against `control/free.py`.
2. **Gone now?** Yes: every sentence about free credits, plans, and cards in the 58 built pages was listed and read, for this branch; for the
   patch, the old sentences were searched for and are gone.
3. **What else could it affect?** Text only. 14 pages at 390 and 1366 wide: no sideways scroll, no script error. In the guest sign-in a longer sentence
   had pushed "Create account" out of view on a laptop; the shorter one leaves the button where it was at
   four sizes, and at 320x568 24 pixels lower, still in view.
4. **Stripped?** The patch is six files and 30 lines.

**The free video opens only once #155's database step has run** (`for-gus.md`, list 5). Do that before the patch goes live.

**Your call:** the terms still say that "cloud apps and video generation" need a paid plan. I leave a legal text alone.

## 25. Bugs 11 and 14: which games and machines need a plan

Commits `... the game pages say that a Three.js game needs no plan` and `... a page that names a cloud machine says that it needs a plan`. Three
game pages have a line of their own under the box. Thirteen pages (the game maker, Unreal, cloud Blender, the render farm, the video editor, CAD, 3D models, rigging,
textures, pixel art, architecture, interiors, and product photography) and the pricing page now say it where they name a machine.

1. **Reproduced before?** From the tester's table (`promises.md`), read again in the source.
2. **Gone now?** Yes, in the built pages; the three game pages also at 390 and 1366 wide.
3. **What else could it affect?** Those pages' text.
4. **Stripped?** Yes.

## 26. Bug 12: the card that asks a game's kind

Commit `Moody: a new game's card says which kinds need a plan, to an account without one`. "Unreal Engine game" and "World" end in "Needs a
plan." for an account that cloud engines are not open to. #155 lets a project change its kind later, so the choice is no dead end, but nothing said
what it needs. The catalog marks the two kinds (`needs_plan`).

1. **Reproduced before?** Yes: the new test failed on the old code.
2. **Gone now?** Yes, in the test, through the route the page uses. The longer line fits its tile at 390 and 1366 wide (`shots/bug12-kinds.jpg`,
   where I typed the words into the demo, which does not have them: its half is in `studio/demo.ts`, which #154 changes).
3. **What else could it affect?** An account with a plan or added credits sees the card as before; the same test holds it.
4. **Stripped?** Yes.

## 27. P28: a tall code film

Commit `Moody Cut Room: a code film can be drawn tall`. `cutroom codefilm proof` and `render` take `--height`, so `--width 1080 --height
1920` works. Some studies draw only widths divisible by 32, so the study draws 1088 and the film is its middle. The skill now says that the camera has to be
moved as well: most studies keep their subject small in a tall frame. Six real studies: `shots/p28-tall.jpg`.

1. **Reproduced before?** Yes: two new tests failed on the old code, which had no such option.
2. **Gone now?** Yes: in the tests, in six studies of the library drawn at 270x480, one of them also at 1080x1920 and as a short film.
3. **What else could it affect?** Without `--height`, sizes are as before. 624 of the 630 looks were not tried here.
4. **Stripped?** Yes. It reaches people when the Cut Room's image is built again.

## 28. P20, the rest: two videos on `/text-to-animation/`

Commit `Moody site: the text to animation page shows two motion videos`: V43 and V14, at 3.1 and 1.3 MB. Only the pictures (93 KB) load until a visitor
presses play. Picture: `shots/p20-films.jpg`.

1. **Reproduced before?** Yes: the page had no example of what it sells.
2. **Gone now?** Yes, at 390 and 1366 wide: the video is asked for only after play, no sideways scroll, no script error.
3. **What else could it affect?** Any page's section can now hold videos; no other does.
4. **Stripped?** Yes.

**Before it ships:** listen to both. Nobody has. The facts of both were checked by their maker against search results only.

## 29. P26: the home page on a slow phone

Commit `Moody site: a phone fetches a small copy of the home page's moving cards`. The film behind the prompt box, 5.5 MB, was three quarters
of the page. A phone draws its tiles 45 to 75 pixels wide, so up to 960 pixels wide it now gets a copy of 1.5 MB. A visitor whose browser asks to
save data gets the still picture, as on the other pages. Pictures: `shots/p26-phone.jpg`.

| 390x664, 1.6 Mbit/s, 150 ms, the built site on this machine | Before | Now | Saving data |
| --- | --- | --- | --- |
| Downloaded | 7.20 MB | 3.18 MB | 1.39 MB |
| The last of the film arrives | 36.8 s | 16.6 s | never asked for |
| The cards start to move | 9.8 s | 7.9 s | never |
| The page says it has loaded | 10.4 s | 10.5 s | 7.7 s |

1. **Reproduced before?** Yes: the table, and the tester's 6.7 MB on the live page.
2. **Gone now?** Yes, in Chromium's phone emulation; not on a real phone. The loading time itself did not change: that is the pictures.
3. **What else could it affect?** At 1366 wide it is the same 6.90 MB. On a narrow window later made wide, the small film stays, a little softer.
4. **Stripped?** Yes.

## 30. P30: the peaks of the other Cut Room tools

Commit `Moody Cut Room: a cut, a translation, an explainer, and a reveal peak under -1 dBTP`.

**`edit.py` does not have the fault**, though 21 said it did: 0 of 33 finished edits were over, six of them plucked notes. It is left alone. The others do.
Nearly all of it is in the first 13 thousandths of a second of a clip that opens on a hard sound.

| Real runs, 3 clips that open hard | Before | Now | Loudness now |
| --- | --- | --- | --- |
| `cutroom cut` | +1.4 to +3.0 dBTP | -1.7 to -1.1 | -14.0 to -13.6 |
| `cutroom translate` | +1.4 to +3.0 | -1.7 to -1.1 | -14.0 to -13.6 |
| `cutroom explainer` | +1.3 to +3.8 | -1.5 to -1.4 | -14.2 to -13.7 |
| `cutroom reveal` (2 measured before) | -0.4 | -1.4 to -1.1 | -14.1 to -13.4 |

How common: of 53 stretches cut from the middle of a video, 3 were over with the same sound chain, the worst at +0.7.

The finished file is measured. One that is over has its sound alone made again, with a limiter and its first 50 ms faded in, and is only turned down if
that is not enough. On the 15 worst mixes this costs 0.3 dB of loudness at most; turning the whole file down, as 21 did, cost up to 4.8.

1. **Reproduced before?** Yes: the table.
2. **Gone now?** Yes: the table, and a new test, which also holds that the picture is the same to the byte and a file under the limit is not touched.
3. **What else could it affect?** `cutroom motion` shares it. A file under the limit costs one measurement. One that is over has its sound encoded twice.
4. **Stripped?** Yes. `minifilm.py` was left: it fades its sound in already, and was not measured.

Nobody has listened. It reaches people when the Cut Room's image is built again.

## 31. The free credits' line ran under the music player

Commit `Moody site: the free credits' line stays under the prompt box, clear of the music player`. **This branch made the fault**, with the longer line of A;
the live site does not have it, and `free-lines.patch` does not bring it. Picture, before above and after below: `shots/s9-line.jpg`.

1. **Reproduced before?** Yes: at 961, 1024, 1280, 1366, and 1440 wide the line ran past the prompt box and under the player.
2. **Gone now?** Yes, measured at ten widths from 320 to 2560: inside the box, and never under the player.
3. **What else could it affect?** That line alone. On a phone it breaks more evenly, in as many lines as before.
4. **Stripped?** Yes, one rule and its narrow size.

## 32. P33: the home page's pictures on a phone

Commit `Moody site: the home page's screenshots have small copies, and a phone loads in 6.2 s, not 10.4`. Five screenshots, up to 2,880 pixels wide, were sent
whole to be shown 90 to 350 wide. Each now has copies of 480 and 1200 pixels, and the browser takes the one that fits.

| 390x664, density 3, 1.6 Mbit/s, 150 ms, the built site, 3 runs | Before | Now |
| --- | --- | --- |
| The page says it has loaded | 10.4 to 10.5 s | 6.2 s |
| Downloaded | 3.22 MB | 2.66 MB |
| The last of the film arrives | 16.6 s | 13.8 to 13.9 s |

| The whole page scrolled, on a fast line | Before | Now |
| --- | --- | --- |
| 390 wide, density 3 | 6.76 MB | 6.12 MB |
| 820 wide, density 2 | 6.99 MB | 6.49 MB |
| 1366 wide | 9.69 MB | 9.01 MB |
| 1440 wide, density 2 | 11.14 MB | 10.87 MB |

1. **Reproduced before?** Yes: the table. 2. **Gone now?** Yes, in Chromium's phone emulation; not on a real phone. 3. **What else could it affect?**
Pictures of the first screen and of the product section, before and after, differ by at most 1.03% at the four sizes above, and look the same side by side. The page's height did not change.
4. **Stripped?** Yes. The three wide stills, 1 MB together, load only when scrolled to and were left.

## 33. P38: "Create account" with GitHub sign-in on

GitHub sign-in is off on the live site, so this shows only once you turn it on. Google and GitHub then share one row. Picture: `shots/p38-github.jpg`.

| Window | Button's bottom edge, before | Now | The sheet ends at |
| --- | --- | --- | --- |
| 375x548 | 576, cut | 518 | 548 |
| 320x568 | 620, cut | 562 | 568 |
| 390x664 | 692, cut | 634 | 664 |
| 1366x650 | 646, cut | 588 | 605 |
| 1280x640 | 647, cut | 589 | 595 |

1. **Reproduced before?** Yes: the table, in the demo with GitHub switched on in the source for the measurement. It was cut on laptops too.
2. **Gone now?** Yes, measured the same way, in Chromium. Not tried against a real sign-in service.
3. **What else could it affect?** The site's own dialog gets the same row when both are on. With Google alone the button sits at the same height at
   six sizes. A screen reader still hears "Continue with Google"; the eye reads "Google". Whether Google's rules for its button allow the name alone was not
   checked: look before you turn GitHub on. An error where email is off spans the whole row; that was seen at 320 wide.
4. **Stripped?** Yes, one file.

## 34. Bug 17: films under the prompt box on two pages

Seven of the first ten planned posts link to `/text-to-animation/` or `/ai-film-maker/`. Picture: `shots/s11-films.jpg`.

| Where the first film starts, in screens from the top | Before | Now |
| --- | --- | --- |
| `/text-to-animation/`, 390x664 | 7.7 | 3.0 |
| `/text-to-animation/`, 1366x768 | 4.6 | 2.0 |
| `/ai-film-maker/`, 390x664 | none on the page | 3.3 |
| `/ai-film-maker/`, 1366x768 | none on the page | 2.1 |

The film maker page shows "The brass token", a photoreal short, and "The cat who was mayor". Both are on the live home page already, so nothing
new is published and no file is added. The animation page's two are the ones of 28, moved up.

1. **Reproduced before?** Yes: the table.
2. **Gone now?** On a laptop, yes. **On a phone only partly**: the tester asked for the first screen or two, and the films start where the second ends.
   Higher means above the prompt box, which I did not do: the box is what the page is for.
3. **What else could it affect?** The other pages have no films and render from the same template. Two posters load with these pages, 135 KB on the film
   maker's. No video loads before play; after play only the pressed one. No sideways scroll or script error at 320, 390, 768, and 1366 wide.
4. **Stripped?** Yes: a section can no longer hold films, since nothing uses it.

## 35. Bug 18: the Builder machine's hardware once

`/pricing/` said it twice, because the catalog's line repeats what the page writes from the numbers beside it. The line now reads "No GPU. Builds and
publishes Unreal games, and runs Blender." 1. **Reproduced?** Yes, in the built page. 2. **Gone?** Yes, there. 3. **What else?** The catalog also
reaches the agent, which still gets the cores and memory from the machine's own fields; "8 vCPUs" is no longer said there. 4. **Stripped?** One line.

## 36. Bug 19: the film cards' titles on the home page

A darker shade behind them. Contrast against the palest 5% of what is behind the words, at 390 wide; 4.5 is the usual floor. Picture, before left and after
right: `shots/s11-cards.jpg`.

| Card | Title before | Title now | Style name before | Now |
| --- | --- | --- | --- | --- |
| Why is the sky blue? | 2.6 | 5.3 | 3.3 | 5.6 |
| The first trip around the world | 2.9 | 6.1 | 3.7 | 5.9 |
| The deadliest animal | 2.9 | 5.8 | 3.6 | 5.8 |

1. **Reproduced before?** Yes. 2. **Gone now?** Yes: every title and style name of the nine is over 4.5 at 390 and 1366 wide, on the posters. Not measured
while a film plays. 3. **What else?** Only these cards; the lower half of each poster is darker. 4. **Stripped?** One line.

## 37. Bugs 20 and 21: the sign-up form on the smallest phones

Bug 20 was made by this branch: its longer line about the free credits pushed the button down. The form now says "300 free credits, no card: pictures and
one short video. More video needs a plan." Before and after, at 320 and 375 wide: `shots/s12-signup.jpg`.

| Where "Create account" ends, and where the dialog does | Before | Now |
| --- | --- | --- |
| 320x568 | 601 of 556: hidden | 553 of 556 |
| 375x548 | 577 of 536: hidden | 529 of 536 |
| The form's right edge at 320 wide; "Continue with Google" ends at 283 | 308 | 283 |

1. **Reproduced before?** Yes: the table, on the built page with a stand-in for the sign-up service. 2. **Gone now?** Yes, there, also at 360x640, 390x664, and
1366x768, with Google alone and with GitHub beside it, and after a plan was picked. The 3 pixels to spare at 320x568 are little: a phone with larger text can still hide the button.
3. **What else?** The home page and the other pages keep their longer line. The guest's sign-in shares the form and got its margin; its line did not change. 4. **Stripped?** Yes.

## 38. "A plan", not "a plan or added credits"

Credit packs are sold only beside a plan (`Sessions.checkout` refuses them to any other account), so a free visitor was told of a way that is closed to them.
The site's pages, the card for a stopped step, Billing's line on throwaway mail, the model picker's note, and the refusal of an API key now name the plan alone.

1. **Reproduced before?** Yes: the words were on the built pages, and the refusal is in the code. 2. **Gone now?** Yes: no built file has them. 3. **What else?** Words only. An account
that once bought credits, or was given some, still opens the same things; it is no longer told so. 4. **Stripped?** Yes. `terms.patch` still says "or added credits": as a legal
sentence it is right for those accounts, and it is yours to decide.

## 39. The logo page's PNG

It said that SVG, PDF, and PNG files stay sharp at any size. Now: "SVG and PDF files that stay sharp at any size, and a PNG". 1. **Reproduced?** On the built page.
2. **Gone?** Yes, there. 3. **What else?** The page's description for search engines, within its 160 characters. 4. **Stripped?** Two lines.

## 40. Bug 22: Billing told a free account of machine hours it does not have

Settings, Billing, for an account with 300 free credits, in the demo. Before and after: `shots/s14-billing.jpg`.

| "Your credits last" | Before | Now |
| --- | --- | --- |
| Starter, Builder, Pro | 6 hr 49 min, 2 hr 45 min, 1 hr 32 min | Needs a plan |
| Studio | 1 hr 45 min | 15 min of Blender |
| The line on images, video, and sound | names no limit | "... and one short video. More video needs a plan." |

1. **Reproduced before?** Yes: the table, with the demo's account made a free one by a local edit that is not committed. 2. **Gone now?** Yes, there, in Chromium at 320, 390, and 1366 wide,
and a new check in `billing/usage.test.ts` holds it. Not tried: a real account. 3. **What else?** An account that is paid for reads what it read before (the same check). The minutes are what the control
plane reports as left, or fewer where the credits end first. 4. **Stripped?** Yes.

**Looked at and left:** the refusal "Add credits to start another, or stop one" (the tester's `t21.md`). A free account cannot get it: with one machine open it is refused earlier, by "One machine at a time
here", and with none open the database raises the other refusal (`Sessions.request` in `control/service.py`, `moody_request_session`). Read in the code, not tried.

## 41. Bug 23: a step said "a plan or with credits added"

Commit `Moody: a step that needs a plan says so, and names no credits a free account cannot buy`. The line, which is also what a route refuses with, reads "This step opens
with a plan. What you have made is kept." `STUDIO.md` quoted an older refusal and now quotes this one.

1. **Reproduced before?** By the tester, and in the code. 2. **Gone now?** In what the server sends. The demo has its own copy, corrected by commit `8599763`.
3. **What else?** Nothing reads the words: the page goes by `limit`. What the agent itself is told is unchanged, since credits an operator grants do open the step. 4. **Stripped?** Yes, one sentence.

## 42. Bug 24: two films played at once

Commit `Moody site: one example film plays at a time`. Starting a film pauses the other where it stands.

1. **Reproduced before?** Yes, on the built `/text-to-animation/` at 390 and 1366 wide: both films ran, neither muted. 2. **Gone now?** Yes, there and on the patched `/videos/`: of three
films started in turn only the last ran, and the first went on from where it was. 3. **What else?** Only the films of these grids; the home page's cards had a rule of their own already.
4. **Stripped?** Yes, with a test (`site/oneFilm.test.ts`) that fails when the pause is taken out.

## 43. Bug 26: a scheduled task said nothing of its cost

Commit `9e49927`. The form says "Each run spends credits, as a message in the chat does.", and each past run shows its charge. Picture: `shots/s18-schedule.jpg`.

1. **Reproduced before?** Yes, on the built demo at 1366 and 390 wide: no such words, though the server sends each run's credits. 2. **Gone now?** Yes, the same script on the
new build. No real run was seen; the demo's figures are made up. 3. **What else?** Text alone. **The figure leaves out a machine's minutes**: the server adds up the calls and the
model (`spent` in `control/schedule.py`), so a run that starts Blender costs more than it shows. Read in the code, and not changed here. 4. **Stripped?** Yes.

## 44. Bug 27: closing the new task's form dropped what was typed

Commit `5df31af`. The words and choices are there when "New" is pressed again, until the task is saved, "Cancel" is pressed, another project opens, or the page is loaded again.

1. **Reproduced before?** Yes, on the built demo, by Escape, the X, and the arrow, at both sizes. 2. **Gone now?** Yes, all three, by the same script; after "Cancel" and after a
save the form is empty. 3. **What else?** Editing an existing task still drops its changes on Escape: kept ones could undo what the agent changed meanwhile. 4. **Stripped?** Yes.
No test covers it but the script. 43 and 44 also apply to `main` alone.

## 45. P50: a run's credits looked like all it cost

Commit `fdd0d64`. Above the runs, the history says "Time on a cloud machine is charged on top of the credits shown.", only where a run shows credits. Picture: `shots/s19-machine-time.jpg`,
before and after on a phone, and after on a laptop.

1. **Reproduced before?** Yes, on the built demo at 1366 and 390 wide: the credits stood alone. 2. **Gone now?** Yes, the same script on the new build; nothing scrolls sideways.
3. **What else?** Text alone, in one place. Every task with a charged run shows it, those that never start a machine too, since the server does not say which did. The sum itself (`spent` in
`control/schedule.py`) is unchanged. 4. **Stripped?** Yes: one line and its condition. Checked: all 40 web test files, lint, the build of 58 pages, `ruff-check`, `codespell`, and the vendored-skills
hook. Not run: the Rust hooks, `web-lint`, `settings-doc`, and `file-index`, whose files did not change, and the Python tests, since no Python did.

## 46. P51: "a plan or bought credits", once more

Commit `930f7fb`. The cost section of `/text-to-animation/` still named bought credits, which are sold only beside a plan (38 missed this one).

1. **Reproduced before?** Yes: the words were on the built page. 2. **Gone now?** Yes: no built file has them. 3. **What else?** Three words on one page. 4. **Stripped?** Yes.
Checked: all 40 web test files, lint, types, the build of 58 pages, `ruff-check`, `codespell`, and the vendored-skills hook. Not run: the Rust hooks, `settings-doc`, and
`file-index`, and the Python tests, since no Rust or Python changed.

## Not a commit: P51, what a first try costs, on a phone's first screen

**Yours to decide**, with P31. The sentence under the heading of `/text-to-animation/` ("A free account makes one short video with sound, up to 10 seconds at 480p; more video
comes with a plan.") is whole on every phone tried, but alone it pushes the prompt box down by 76 pixels, off the first screen of a 390x664 phone. With P31's order, both fit.
`shots/s20-cost-line.jpg` shows, left to right, now, the sentence alone, and both; 390x664 above and 320x568 below.

| `/text-to-animation/`: the box starts at, its button ends at | Now | The sentence alone | The sentence, and the box above the paragraph |
| --- | --- | --- | --- |
| 390x664 | 594, 810 | 670, 886 | 366, 581 |
| 360x640 | 621, 855 | 697, 931 | 366, 600 |
| 320x568 | 689, 959 | 765, 1035 | 406, 676 |

I recommend both: `cost-line-box.patch`. It holds `p31-box.patch` too, so take one of the two, never both. It puts the box first on `/text-to-animation/` and `/ai-film-maker/` alone.

1. **Reproduced before?** Yes, on the built page. 2. **Gone now?** Yes, in Chromium, on emulated phones; no real phone. 3. **What else?** Measured on those two pages at 320, 360, 390, 820, and
1366 wide. At 1366 the heading of `/text-to-animation/` moves up 56 pixels for the sentence, its box stays, and `/ai-film-maker/` does not move. No other page was measured this time. The
paragraph moves to below the example prompts on a phone and on a tablet. 4. **Stripped?** Yes. Lint, types, and the build pass with it.

## Looked at and left: P39's still, and P41

- **A still on the first phone screen (P39):** not built. At 390x664 the box starts at 594 on `/text-to-animation/` and at 689 on `/ai-film-maker/`, so a still of 160 pixels
  above it takes the box off the first screen of the one page that shows it, and one under it is not on that screen. If you say yes to P31, it can be looked at again.
- **The answers before paying (P41):** nothing to paste. Whether a free account is enough for a video is answered on the home page and on `/pricing/`, and so is what a video's price depends on. The
  others wait for your word, at the top of the Launch lead's `faq.md`.

## P37: four control-plane tests that failed on `main`

**The environment, not a fault.** The four import `control/app.py`, which imports the `modal` package, and the README's test command does not install it.
With the version `addons/modal/requirements.txt` pins, all four pass; without it, the same four fail. Commit `eeccefe` corrects the
README's command. It is not a commit, since #154 changes the README; it applies to `main`, to #154's branch, and here.

## Not a commit: the terms' sentence on video

`terms.patch`, **yours to decide**, since it is a legal text. "Some features, such as cloud apps and video generation, need a paid plan" becomes "Some features,
such as video generation and apps on cloud machines, need a paid plan or added credits beyond what a free account includes", which is what the code does
(`Sessions.paid_for`, `control/free.py`). It also sets the page's date to 26 December: change it to the day you publish. The words on annual billing stay
as they are, since they are right again if you sell it. It applies to `main` and here. Built with it: the page shows the new sentence and the old one is gone.

## Not a commit: P35, the page for someone who saw a video

**Yours to decide.** `videos-page.patch` adds `/videos/`: the nine videos of the calendar's first three days, each with a prompt under it that starts something like it, and a link to the page
from the home page's video section. The text is the Launch lead's (`pages/videos.md`, L30 and L35, as pushed at 16:27 UTC: V53, V60, V51, V24, V27, V01, V13, V32, and V05). Picture: `shots/p35-videos.jpg`. After the pull request, in a branch of its own:

```sh
git show origin/claude/sprint-10-product-engineer:moody/sprint/work/10-product-engineer/videos-page.patch | git apply
git show origin/claude/sprint-10-product-engineer:moody/sprint/work/10-product-engineer/videos-media.sh > ../videos-media.sh
bash ../videos-media.sh moody/web/public/media/seen
```

*You should see* nine `.mp4` and nine `.webp` files, 36 MB together, after about two minutes. They stay in the repository's history for good.

1. **Missing before?** Yes: no page shows the videos that are posted. 2. **There now?** Yes, on the built page in Chromium: all nine play, no failed request, no sideways scroll at 320, 390, and 1366 wide, and each
   link carries its prompt, format, and style. **No link was followed into the studio and no prompt was sent to Moody.** Somebody with an account should send the nine first, and drop those that lead nowhere near.
3. **What else?** The template is every page's. From 480 to 1,023 pixels wide the films of this page come before the prompt box; on a phone the box stands after the first film (P57, shift 28, below).
   `/text-to-animation/`, looked at on the patched build at 390 and 1366, keeps its box first and its two films. The build now refuses a film whose prompt names a kind of project the catalog lacks (tried with a
   wrong one). Types, the build, and the lint of `src/site` and `src/landing` pass; the web tests were not run, and none covers these files.
4. **Stripped?** Yes. Three things differ from the text: the films stand in one grid, in the calendar's order, not in two groups; the search term is "videos drawn in code", because the other one showed as
   "Videos made with moody" at the top of the page; and `/ai-video-maker/` cannot be a related page (the template lists only its own kind), so two others are.

**Bug 25, shift 15:** the buttons under the church, the egg, and the island started motion graphics, which need a plan. They now start a 3D scene in Blender on the agent's own computer, which
`free.ts` says a free account may have, and a line under each says that it is not the film. Followed into the studio, signed out, at 390 and 1366: each opens a new Art project with its prompt. Picture: `shots/s15-notes.jpg`.
What a free account gets from the other six is still not known.

**P56, shift 26 (the patch made again, two changes the Gatekeeper asked for):** picture `shots/s26-videos.jpg`, at 390 and 1100.

- Under the church, the egg, and the island the line now stands below the button: "You get a 3D scene and its .blend file. The film itself needs a plan." The card said "the 3D scene"; it says "a", because
  these three films have no 3D scene of their own. In the code it holds: the agent's own computer, where Blender is, opens on any balance, and motion graphics need a plan. Nobody has sent the prompts.
- Below 480 pixels the films stand in one column: about 42 letters to a line at 390, and 32 at 320. **It had a price, which P57 took away:** at 390 the prompt box at the end of the list goes from 3,766 pixels down to 7,849, and the page from
  11,025 to 15,109. Each film keeps its own button, and "Start creating" stays at the top. From 480 on nothing moves, but at 480 a line has only about 25 letters.
- Checked on the built page in Chromium, at seven widths from 320 to 1366: no failed request, no sideways scroll. `/text-to-animation/` keeps two films side by side. The three buttons, followed into the studio signed out, open an Art
  project with their prompt. The build of 59 pages, types, lint, and all 44 web test files pass; no test covers this layout.

**P57, shift 27 (the patch made again): on a phone the box comes before the films.** Picture `shots/s27-videos.jpg`: 390 before, 390 after, 768, and 1100.

| `/videos/` | Box starts at, before | after | First film starts at, before | after |
| --- | --- | --- | --- | --- |
| 320x568 | 7,467 | 587 | 550 | 1,356 |
| 390x664 | 7,835 | 495 | 458 | 1,162 |
| 479x800 | 7,808 | 468 | 431 | 1,054 |

- **It has a price:** at 390x664 no film is on the first screen any more; the first starts on the second. The page is as long as before.
- From 480 up nothing moved, at six widths to 1366, nor did `/text-to-animation/`, at nine widths. The order is one class on the box. "Show all" would need a state and a button, so it was not built.
- With the keyboard, Tab now reaches the box before the films at every width. That matches the picture on a phone and on a wide screen; from 480 to 1,023 the box is still drawn after the films, so there Tab goes to it first and then
  back up.
- Measured on the built page in Chromium, not on a real phone: no failed request, no sideways scroll. The build of 59 pages, types, lint, and all 44 web test files pass; no test covers this layout.

**P57, shift 28 (the patch made again): one film above the box.** The Gatekeeper's verdict `page-videos-phone.md`: a phone's first screen must show a film, so below 480 pixels the box now stands
between the first film and the second. Picture `shots/s28-videos.jpg`: 390 before, 390 after, and 768. This replaces the order of shift 27.

| `/videos/` | First film starts at, before | after | Box starts at, before | after |
| --- | --- | --- | --- | --- |
| 320x568 | 1,356 | 550 | 587 | 1,381 |
| 390x664 | 1,162 | 458 | 495 | 1,340 |
| 479x800 | 1,054 | 431 | 468 | 1,313 |

- Whichever film the list names first stands above the box. At 320x568 only its top 18 pixels are on the first screen.
- Heading, box, films, and page length are the same as before at six widths from 480 to 1366, and on `/text-to-animation/` at all nine widths from 320.
- The order is made by the styles alone. With the keyboard on a phone's width, Tab still reaches the box before the first film, which is now drawn above it.
- Measured on the built page in Chromium, not on a real phone: no failed request, no sideways scroll, and one film still stops when another starts. The build of 59 pages, types, lint of `src/site` and `src/landing`,
  and all 44 web test files pass; no test covers this layout.

It clashes with `p31-box.patch`, which changes the same lines: whichever you take second, this seat makes again. It goes together with the other patches here.

## Not a commit: P31, the prompt box on a phone's first screen

**Yours to decide.** `p31-box.patch` puts the opening paragraph under the box on `/ai-film-maker/`, on narrow screens alone. It is one word a page
(`boxFirst: true`), and goes on after the pull request. Before and after: `shots/p31-box.jpg`.

| 390x664 | Now | With the patch |
| --- | --- | --- |
| `/ai-film-maker/`: the box starts at, its button ends at | 689, 995 | 330, 636 |
| If all 54 pages followed: box starts below the first screen | 27 pages | 0 |
| ... its button ends below it | 53 pages | 4 |

I recommend all pages. What it costs: a visitor reads the title and then the box, and what Moody does with the prompt comes after it.
1. **Reproduced before?** Yes: the table. 2. **Gone now?** Yes, on the built page in Chromium. 3. **What else?** Compared on a third of the pages at 390, 820,
and 1366 wide: only this page moved, and not at 1366. The paragraph is still before the box for a screen reader. 4. **Stripped?** Yes. Lint, types, and the build pass.

## P32: two bugs in the studio

Commit `f2ce2b5`, in the branch since #154 was merged. "With the patch" below means with that commit.

| `?demo=movie`, 1366x768 | Before | With the patch |
| --- | --- | --- |
| 15: press "Video", then type | Nothing appears | The words are in the message box |
| 16: Tab presses to the message box | 32 | 4, by "Skip to content" |

1. **Reproduced before?** Yes: the table. 2. **Gone now?** Yes, in the demo, in Chromium. Picture: `shots/p32-studio.jpg`. 3. **What else?** Any project in which nothing
was said yet now opens with the cursor in its box, on a wide screen only: on a phone the keyboard would cover the starts. 4. **Stripped?** Yes.
Types and lint pass on `main` and on #154's branch.

**P34, now in the same patch:** after an answer is picked with the keyboard, the focus stays on that answer, and Tab goes on from there.

1. **Reproduced before?** Yes: after two answers in a row the focus was on the page itself. 2. **Gone now?** Yes, for both, in the demo, in Chromium. 3. **What else?**
Pressing Enter or Space again, or clicking twice, sends the answer once; with the mouse the question looks as it did. Not tried: an answer that fails to send, a screen reader.
4. **Stripped?** Yes. Pressing Generate still drops the focus: its button gives way to "Generate again", which spends credits, so the focus should not land there unasked.

## P23: the demo asked before a machine

Commit `8599763`, in the branch since #154 was merged. The movie scene starts FilmCraft by itself, as the product does, and names its cost in the report. Without the
half in `studio/demo.ts`, a person who stopped the turn early and came back found FilmCraft waiting for a machine that nobody started.

It was the demo's only scene with an approval, so with the patch the approval card can no longer be seen in the demo.

**Shift 17**: the patch now also has "Needs a plan." on the demo's two game cards made on a cloud machine, by the server's
rule (`opening_card`), for a demo account without a plan alone. Picture: `shots/s17-kinds.jpg`: without a plan, the same on a phone, with a plan.

1. Reproduced: in the code alone. `kindCard` gave the bare line whatever the plan, while the server adds the words. No picture of before was taken.
2. Gone: yes, in the built demo, by pressing "Games": the words show at 1280 and 390 wide, and not in `?demo=subscribed`.
3. Other effects: `kindCard` has one caller. `?demo=limit` still opens, with FilmCraft started and no approval asked. The movie scene was played through in shift 18.
4. Stripped: seven added lines, two of them in docblocks, one of which the patch had left stale.

## Checks after #160 was merged, shift 23

On the branch with 8c523b82 in it; the numbers are in `pull-request.md`. Three control-plane tests failed at first: `brotli` was installed beside them, which
the control plane does not carry and the workflow keeps apart. Without it the file passes whole. `/opt/hyperframes/chrome/chrome` has to lead to a Chrome, as
the workflow links it, or 16 of the Cut Room's tests are skipped.

## Checks after #154, #156, and #157 were merged, shift 18

The branch with `main` at 4778fe41 in it, merged without a conflict.

- The control plane's and the catalog's tests: 3,706 passed, 196 skipped. The Cut Room's: 660 passed, 22 skipped. The database's: all pass.
- The web: all 40 test files, lint, and the build of 58 pages, again after 43 and 44; the other suites ran before those two, which change only the web.
- `ruff-check`, `codespell`, and the documents' tables. Not run: the Rust hooks, and the other hooks. No Rust changed on this branch.
- Chromium: P32's two bugs again, beside the new Scheduled panel; the demo's movie from its first question to its last word, at 1366 and 390 wide, with no approval asked.

## Checks with the three open pull requests, shift 17

One tree of this branch, #154 (48f0778d), #156 (4c106720), #157 (7bf8f874), `p32-studio.patch`, `p23-demo.patch`, and
`test-command.patch`, pushed nowhere. No conflict.

- `npm run build` and `npm run lint` pass; so do all 40 web test files and the control plane's tests (3664 passed, 196 skipped).
- These ran before the seven lines above were added. After them: `tsc`, lint of the changed files, the build, and the browser. No test covers `kindCard`.
- Not run: the Cut Room's own tests, the Rust hooks, `pre-commit` as a whole, and anything live.

## Checks for 41, 42, and P35, shift 15

All 38 of the web's test files, types, lint of the whole package, and the build of 58 pages; with `videos-page.patch`, types, lint, and the build of 59. `ruff`, `codespell`, and the other hooks that are not Rust passed on the
whole tree. All of `moody/control`, in parts, passed but for four tests that need the `modal` package; those fail the same on `main` without it and pass with it (`test-command.patch`). Chromium only. The Rust hooks were left out:
no Rust changed.

## Checks for 40 and P35, shift 14

All 37 of the web's tests, types, lint of `src/studio` and `src/lib`, and the build of 58 pages; with `videos-page.patch`, types, lint of `src/site` and `src/landing`, and the build of 59. `ruff`, `codespell`, and the
vendored-skills hook passed on the whole tree. `clippy` was tried and cannot build here (`libudev` is missing); most other Rust hooks and `web-lint`, which does not read Moody's web, were left out. No Python and no Rust
changed, so their tests were not run again. Chromium only.

## Checks for 37 to 39, shift 12

All 37 of the web's tests, types, lint, and the build of 58 pages. All of `moody/control` and `moody/catalog`: 3,587 passed, 196 skipped, none failed.
That is 9 fewer than shift 11 noted; the branch as shift 11 left it and as it is now collect the same 3,783 tests, so none was lost here.
`ruff`, `codespell`, and the vendored-skills hook passed on the whole tree; the Rust hooks and `web-lint`, which does not read Moody's web, were left out, and no Rust
changed. Chromium only. `free-lines.patch` was made again, with the words of 38: on `main` alone its types, lint, and test pass, and the branch merges onto it cleanly.

## Checks for 34 to 36, shift 11

All 37 of the web's tests, types, lint, and the build. All of `moody/control` and `moody/catalog`, with `modal`, `numpy`, and `pillow` installed: 3,596 passed,
196 skipped. Every `pre-commit` hook but the Rust ones, which cannot build here; no Rust changed. Chromium only, on the built pages.

## Checks for 33, P37, and the terms, shift 10

All 37 of the web's tests, types, lint, and the build of 58 pages, on the branch. The control plane's whole suite without `modal`: 3,541 passed, 196 skipped, and the four of
P37 failed; those four were then run with `modal` and passed. No Python changed. `clippy` and the other Rust hooks were not run; no Rust changed.

## Checks for 31, 32, and P34, shift 9

All 37 of the web's tests, types, lint, and the build of 58 pages, on the branch and again with `p32-studio.patch` on it. `ruff`, `codespell`, and the vendored-skills
hook passed on the whole tree. `clippy` was tried and cannot build here (`libudev` is missing); the other Rust hooks and `web-lint`, which does not read Moody's web, were
left out. No Python and no Rust changed, so their tests were not run again. Only Chromium was used.

## Checks for 29, 30, and the pull request, shift 8

All of `addons/modal/cutroom`: 660 passed, 22 skipped. After the last change of one word there, the two files that test it again: 113 passed. The tree the
pull request makes, in a fresh clone: all of `moody/control`, 3,545 passed and 196 skipped, all 37 of the web's tests, types, lint, and the build of 58 pages.
`ruff`, `codespell`, and the vendored-skills hook passed on the whole tree; the Rust hooks, the two that build with Rust, and `web-lint`, which
does not read Moody's web, were left out. Only Chromium was used. The sound was measured, not listened to.

## Checks for 24 to 28, shift 7

On the merged tree: all of `moody/control`, 3,544 passed, 196 skipped. After the later commits, the tests they touch again: 604 passed. All of
`addons/modal/cutroom`: 665 passed, 16 skipped. All 37 of the web's tests, types, lint, and the build of 58 pages. `free-lines.patch` on `main` alone: 36 web
tests, types, lint, and the build. `ruff`, `codespell`, and the vendored-skills hook passed on the whole tree; the Rust hooks, the two that build with Rust, and
`web-lint`, which does not read Moody's web, were left out. Only Chromium was used.

## Checks for 21 to 23, shift 6

All of `addons/modal/cutroom`: 657 passed, 15 skipped, on Python 3.13 and FFmpeg 6.1, with system fonts in place of the motion
fonts. The four files of `moody/control` that name the motion skill: 1,040 passed. `ruff`, `codespell`, and the vendored-skills
hook passed on the whole tree; the Rust hooks and `web-lint` were left out, and no Rust or web file changed. The sound was
measured, not listened to.

## Checks for 15 to 20, shift 5

`main` with #152 merged in: all of `moody/control`, 3,385 passed and 196 skipped. #153 came later and changes skills'
text alone; the 21 test files of `moody/control` that read skills were run again on it: 1,262 passed, 196 skipped. After the last change: all 35 of the web's tests, types, lint, and the
build of 58 pages. `ruff`, `codespell`, and the vendored-skills hook passed on the whole tree; the Rust hooks, the two that
build with Rust, and `web-lint`, which does not read Moody's web, were left out. Each of N to S was put on `main` by itself,
after what it needs, and compiled. Only Chromium was used.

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

## Checks after #161 was merged, shift 39 (P58)

On the branch with 48a9e9ee in it. No conflict, no code of ours changed, and `pull-request.md` still gives 102 files.

- **Web:** the build, types, lint, and all 45 test files pass.
- **`moody/control` and `moody/catalog`:** one full run gave 3,784 passed, 196 skipped, 4 failed, and 2 files that did not load. All six lacked `modal`, `numpy`,
  or `PIL` in this shift's environment. With those installed, the three control files concerned and all of `moody/catalog` pass (566). The full run was not repeated.
- **Patches:** `videos-page`, `cost-line-box`, `p31-box`, and `terms` were each applied alone; types, lint, and all web tests pass with each. No control test was run
  with them. `film-visitors.patch` applies, and nothing more was run. `free-lines.patch` applies on `main` alone, as it should, and not on this branch.
- **Looked at** in Chromium, `/app/?demo=schedule-ask` at 1440x900 and 390x664: the card, "Activate", then the task live in the conversation, and on the wide screen
  under the Screen. On the phone our "1 machine on" stands in the header beside it, with nothing cut off sideways and no page error.
- **Not run:** `addons/modal` and the Cut Room, which #161 does not touch, and the Rust hooks. `ruff` and `codespell` pass.

## Checks after a free account's glimpse (9212e77), shift 39

`main` moved a second time in this shift, straight on `main` with no pull request. A free account no longer gets a video of up to 10 seconds, but a glimpse of up to 5,
made after a picture. It clashed with this branch in `test_free.py`, `free.ts`, and `GuestStudio.tsx`. Billing said it the old way with no clash.

- **What our lines say now:** "pictures and a few seconds of video". The long sentence keeps the words of `main`: "one short glimpse of your idea in motion, a video with
  sound of up to 5 seconds at 480p". "Added credits" stays out, as in 38. The guest sheet of `main` said "New accounts get free credits for their first pictures and a
  short glimpse of the idea in motion"; ours says "Free credits cover first pictures and a few seconds of video", so that both sheets and the pages read one text.
- **Why not "glimpse" everywhere:** it made the sign-up form one row taller, and "Create account" slipped out of view again on a small phone (bug 20).

| Sign-up form: the button's end, of the dialog's | Before | With "glimpse" | Now |
| --- | --- | --- | --- |
| 320x568 | 553 of 556 | 553 of 556 | 553 of 556 |
| 375x548 | 529 of 536 | 553 of 536: hidden | 529 of 536 |
| 390x664 | 529 of 652 | 553 of 652 | 529 of 652 |

  Built page, a stand-in for the sign-up service. The home page, `/text-to-animation/`, and the guest sheet have not moved by a pixel at 320x568, 390x664, and 1366x768.
- **Tests:** build, types, lint, and all 45 web test files; all of `moody/control` and `moody/catalog`: 3,826 passed, 196 skipped.
- **`free-lines.patch` was made again** on 1f6af12, where build, types, lint, and tests pass. The old one no longer applies. The new one merges with the branch.
- **Other patches:** all but `p01-docs.patch` (part of the branch already) apply. They were not tested again on 9212e77. The recipe gives 102 files.
- **Not checked:** a real glimpse, and what the agent says around it.

## Checks after #162 was merged, shift 40 (P59)

On the branch with f6434bf in it: #162 (a series of scheduled posts agreed once) and a new version of a Rust crate. No conflict, no code of ours changed,
and the recipe of `pull-request.md` still gives 102 files.

- **Web:** the build, types, lint, and all 45 test files pass.
- **`moody/control` and `moody/catalog`:** all of it in one run: 3,872 passed, 196 skipped.
- **Patches, each alone in a worktree of its own:** `videos-page`, `cost-line-box`, `p31-box`, `terms`, and `film-visitors` on this branch, `free-lines` on `main`. Build,
  types, lint, and web tests pass with each. No control test was run with them.
- **Looked at** in Chromium, `?demo=schedule-ask` and `?demo=schedule-series` (new in #162) at 390x664 and 1440x900: the card, "Activate", then the tasks live. Both buttons are
  in view, nothing runs off sideways, no page error.
- **Seen in #162's own words, not changed:** the line left after a series says "last Tomorrow at 02:29", with a capital in the middle, and "without asking. · Posts to", a full
  stop before the dot (`ScheduledLine.tsx`). Cosmetic, on `main`, and not worth opening the frozen pull request for.
- **Not run:** `addons/modal` and the Cut Room, which #162 does not touch, and the Rust hooks. `ruff` passes.
