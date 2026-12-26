# Bugs, ranked by how many people each would lose

Shifts 1 and 2, 2026-12-26. Live site moody.tools signed out, and the demo studio from this checkout (`npm run dev`,
`/app/?demo=<scene>`). Chromium at 1366x768, 1366x650, and as a phone (390x844, 390x664 with browser bars).

## Tell Gus now: the home page shows invented numbers

Not a usability bug, but still live on moody.tools in shift 2 (`/` and `/ai-video-maker/`). The Product engineer has
a fix committed on `claude/sprint-10-product-engineer` (90a4588e), not merged. The home page says "48,000+ images, clips, and songs made",
"6,500+ projects started", and "12,000+ hours of cloud GPU time" (`shots/0-proof-numbers-live.jpg`).
`moody/web/src/landing/proof.ts` says every figure but the model count is "invented for the page's layout, not
measured", to be replaced before the page is promoted. A visitor is being told things nobody measured, and this
sprint is about to send people there. Fix: real figures, or remove the band (`landing/Proof.tsx`). No seat may
repeat these numbers in a video or a post.

## 1. The home page invites a film, and a free account cannot make one

- Did: opened the home page. It reads "Describe a film, game, song, or 3D world", the picker is on "Film & TV", and
  under the box "Start free with 300 credits. No card needed." The sign-up dialog says the same.
- Happens: free credits make pictures only; video and cloud apps need a plan or bought credits. In the demo
  (`?demo=no-plan`) the person asks for a teaser video and is told "free sign-up credits don't cover them".
- Expected: the line under the box and the sign-up dialog say it before the person types a film.
- Who: everyone who arrives to make a film, game, or anything with video. The pricing section says it, 13 screens
  down. `/ai-video-generator/` has the same line beside a video prompt; its "video comes with a plan" is inside a
  closed FAQ answer.
- Code: `web/src/landing/Hero.tsx:150`, the sign-up dialog's lede. The video landing page and the guest dialog
  already say "first pictures" (`web/src/video-landing/VideoLanding.tsx:184`, `web/src/studio/GuestStudio.tsx:566`).
- Shot: `shots/2-home-phone.jpg`.

## 2. The pricing page has nothing to buy, and "See pricing" reloads it

- Did: opened `/pricing/`, where "Pricing" in the header of every other page leads (the home page's own "Pricing"
  scrolls to the plan cards instead).
- Happens: the plans are three bullets in a 17,000 px page on a phone. No plan has a button and nothing links to the
  cards on `/#pricing`. The only boxes ask for a prompt, with a band poster as the example. The button "See pricing"
  near the end links to `/pricing/`, the page it is on.
- Expected: the three plan cards with their buttons near the top, or at least a link to them.
- Who: everyone who came to pay, or to compare before paying.
- Code: `web/src/site/content/hubs.ts`, the `pricing` entry (from line 784): text sections only. The cards are
  `web/src/landing/Pricing.tsx`.
- Shot: `shots/5-pricing-no-buttons.jpg`.

## 3. "Create account" is cut off in the dialog shown after the first prompt

- Did: `?demo=guest`, the dialog "Sign in to see the rest".
- Happens: at 390x664 (a phone with browser bars) the button starts at y=644 of 664, its label half off the screen.
  At 1366x650 (a common laptop window) it spans 584 to 628 and the dialog ends at 605. At 1280x640 it is almost
  gone. The dialog scrolls, but nothing shows that it does. Google sign-in stays visible; email sign-up is what is hit.
- Expected: the whole form, or at least the button, in view. This is the step where the visitor becomes a user.
- Code: `dialog.dialog-sheet` in `web/src/styles.css:987-1008`: `max-height: min(100dvh - 9rem, 40rem)`, `75dvh`
  on a phone, against about 700 px of content. Tighten the guest form or give the sheet more height.
- Shots: `shots/1-signup-cut-phone.jpg`, `shots/1-signup-cut-laptop.jpg`.
- Not checked on the live site (it needs the first prompt, behind the person check). The plain `#signup` dialog there
  does fit at both sizes.

## 4. "Get Lite", "Get Plus", "Get Ultra" open a dialog that never names the plan

- Did: opened the address the home page's "Get Lite" button links to, `/?plan=lite&interval=month#signup`.
- Happens: "Create your Moody account. Start with 300 free credits. No card needed." Nothing says Lite, $20, or that
  payment comes next. It is word for word the free dialog, so the person cannot tell whether the choice was kept.
- Expected: one line: "Lite, $20 a month. Create your account, then pay."
- Who: visitors who chose to pay before having an account.
- Code: `web/src/components/AuthDialog.tsx:437`. The choice is kept in the address (`lib/offers.ts`,
  `planChoiceIn`); whether it survives sign-up was not checked, since no account may be made.
- Shot: `shots/6-get-lite-dialog.jpg`.

## 5. On a phone, a running cloud machine is out of sight

- Did: `?demo=movie` at 390x844, approved "Start FilmCraft" (171 credits an hour).
- Happens: the header shows only the project's name. "Agent working" is hidden under 640 px, and the running
  machine is listed only in the side panel behind an unlabeled icon. The chat's "Show on screen" link is 16 px tall.
- Expected: a mark in the header that a machine is running and costing credits.
- Who: paying users on phones.
- Code: `web/src/studio/Workspace.tsx:755-765` (`hidden ... sm:flex`).
- Shot (the approval, before the start): `shots/4-phone-approve.jpg`.

## 6. The pricing page offers yearly billing that no page prices

- Did: read all 57 pages, and the home page's plan cards.
- Happens: `/pricing/` says plans are "billed monthly or yearly" and "once a year for less", its search description
  says "monthly or annual plan", and the terms say the same. No page gives a yearly price, the home cards have no
  Monthly/Annual switch, and every card says "billed each month". The switch shows only when a yearly price is on sale
  (`web/src/components/offers/OfferPlans.tsx`), so none seems to be.
- Expected: a yearly price, or no mention of one.
- Who: people comparing prices; a small group, but it is a promise about money.
- Code: `web/src/site/content/hubs.ts:788-807`. Not in the Product engineer's P06 table as of shift 2.
- Not checked: the Billing tab of a signed-in account.

# Every link and form (card T04)

All 57 sitemap pages answered 200, at 390 px and 1366 px: no sideways scroll, no broken picture or video, no failed
request, no console error. Links to Moody's own pages all answered 200, a mistyped address gets a useful 404 page, and
"Sign in" opens its dialog. Plan prices, weekly credits, packs, and the 300 free credits on the pages match
`catalog.json` on `main`. The one cut text found: two example quotes on `/ai-video-maker/` end in "…" on a laptop.
**Not checked:** links to outside sites (runway.com, vagon.io, ltx.io, blender.org, and the rest are blocked from this
machine), submitting any prompt box or sign-up form, and the reset-password form.

# Answers for a stranger (card T01)

| Question | Laptop 1366x768 | Phone 390x844 |
| --- | --- | --- |
| What is Moody? | first screen | first screen |
| How do I start? | first screen: the box | first screen: the box |
| What does it cost, free | first screen, without the catch of bug 1 | first screen, same |
| What does it cost, in dollars | one click (Pricing), or 13 screens of scroll | two taps, or 12.6 screens |

Home page load: about 2 s from this data center. At 1.6 Mbit/s with 150 ms delay the first screen was drawn by 3 s and
loading finished at 31 s. No console errors and no failed requests on the home page. No sideways scroll on the pages
visited. Times are machine load times and scroll distance, not a person's reading time.

# What demo mode cannot show (card T02)

Real sign-up and the claim of the first reply, the balance of a fresh free account, real waits, costs, and failures,
a live engine stream (the Screen is a still), and a finished film: the `movie` scene reached four animation tests
(plan step 4 of 6) and asked for a pick on the motion, which this shift did not answer.

# Ideas (not bugs)

- On a phone, most task pages open on a long paragraph and the "Start creating" button of the prompt box is below the
  first screen (the header has one). Shorten the lede or put the box above it.

- Say on the home page what a plan buys in output. The demo's plan dialog says Lite's 462 weekly credits are "about
  8 seconds of video with Seedance 2.5"; a film maker should learn that before signing up, not after. Seen in the demo
  only.
- Show a dollar figure near the first prompt box ("plans from $20 a month").
- The style card's button says "Go with this style" and the line beside it "until you lock it in"
  (`web/src/studio/ui/LockBar.tsx:132`): use one wording.
