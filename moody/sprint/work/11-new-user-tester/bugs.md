# Bugs, ranked by how many people each would lose

Shift 1, 2026-12-26. Live site moody.tools signed out, and the demo studio from this checkout (`npm run dev`,
`/app/?demo=<scene>`). Chromium at 1366x768, 1366x650, and as a phone (390x844, 390x664 with browser bars).

## Tell Gus now: the home page shows invented numbers

Not a usability bug, but live on moody.tools today. The home page says "48,000+ images, clips, and songs made",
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

## 2. "Create account" is cut off in the dialog shown after the first prompt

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

## 3. On a phone, a running cloud machine is out of sight

- Did: `?demo=movie` at 390x844, approved "Start FilmCraft" (171 credits an hour).
- Happens: the header shows only the project's name. "Agent working" is hidden under 640 px, and the running
  machine is listed only in the side panel behind an unlabeled icon. The chat's "Show on screen" link is 16 px tall.
- Expected: a mark in the header that a machine is running and costing credits.
- Who: paying users on phones.
- Code: `web/src/studio/Workspace.tsx:755-765` (`hidden ... sm:flex`).
- Shot (the approval, before the start): `shots/4-phone-approve.jpg`.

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

- Say on the home page what a plan buys in output. The demo's plan dialog says Lite's 462 weekly credits are "about
  8 seconds of video with Seedance 2.5"; a film maker should learn that before signing up, not after. Seen in the demo
  only.
- Show a dollar figure near the first prompt box ("plans from $20 a month").
- The style card's button says "Go with this style" and the line beside it "until you lock it in"
  (`web/src/studio/ui/LockBar.tsx:132`): use one wording.
