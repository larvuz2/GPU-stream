<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# The launch, on one page (L29)

Read together on 26 December, about 13:30 UTC, against `main` at `42d2f06` and the live home and pricing pages.
**No free account has been walked**, so nothing about what a visitor gets after sign-up is tested.

**27 December, about 19:30 UTC:** what is free changed on `main` (9212e77). It is now one glimpse of up to 5 seconds at
480p, with sound, made from a picture after a yes. Every text in this folder that says what is free now says that.

## In the order to do it

| # | Who | Do | Then this is ready |
| --- | --- | --- | --- |
| 1 | Gus | Check #155's database step, then walk one free account (`first-hour.md`, steps 3 to 7) | Every sentence about what is free |
| 2 | Gus | Look in Stripe for yearly prices | The yearly line in `faq.md`, section 2 of `terms.md`, the pricing page |
| 3 | Gus | Merge and deploy `free-lines.patch`, the pricing page with plan buttons, "Create account", the page corrections, `terms.patch` | Links to `/pricing/` and to the pages that name a machine |
| 4 | Gus | Agree the five points in `faq.md` and the CHOOSE lines in `support.md` | Mail and comment answers |
| 5 | Gus | Send the nine prompts of `pages/videos.md` | `/videos/`, comment answer 6 |
| 6 | Gus | Decide who signs, the date, no discount, $0 on directories, the daily limits | Product Hunt, Show HN, press kit |
| 7 | Gus | Write the Show HN post in their own words; test a phone and an iPad | Show HN, Product Hunt answer 9 |
| 8 | Gus | Look through `L05-launch-day.md`, "Before", and set the date | The day |

## Ready now, pending only the above
`L02-product-hunt.md`, `L02-show-hn.md` (notes, not a post), `L03-directories.md` (confirm each row on its site),
`L05-launch-day.md`, `L10-gallery.md`, `L19-launch-video.md`, `L21-comments.md`, `support.md`, `press-kit.md` (founder
line and logo missing), `spanish.md` (not read by a native speaker). `email.md` is held: there is no list to send it to.

## Where texts disagreed, or said what is no longer so

Mended today:
- `L01-facts.md`: said yearly billing is offered, and that all 11 apps are open to every account.
- `L02-product-hunt.md`: "cloud apps need a plan" (15 Blender minutes are free); a video card "has its price" (it shows
  once opened).
- `L02-show-hn.md` and `L03-directories.md`: an API key alone does not open a machine.
- `L05-launch-day.md`: asked for a gallery "recapture"; the gallery is now slides made from passed videos.

Still open:
- **Yearly billing.** `faq.md` says there is none; the live pricing page offers it; the live home cards say "billed
  each month". Step 2 settles it.
- **"Added credits".** (The launch texts here now say "a plan" to a free visitor.) The site says more comes "with a plan or added credits", but the live pricing page also says
  packs are sold only to accounts with a plan. A free visitor cannot add credits. `support.md` 6 says this correctly;
  for the Product engineer: consider "with a plan" on the pages a free visitor reads.
- **The home page** still says "Engines and video come with a plan" (L22 waits).
- **The live pricing page** showed no plan buttons in its text. Until it does, send launch links to `/#pricing`.
- **The launch video's end card** (`L19-launch-video.md`, from V25) reads "Drawn in code with Moody". The queue now
  asks for "drawn in code" for scripts run on the sprint's machine. For the Editor and Gatekeeper: check the words on
  the final cut.
