# Bugs, ranked by how many people each would lose

Shifts 1 to 18, 2026-12-26. Live site moody.tools signed out, and the demo studio from a checkout (`npm run dev`,
`/app/?demo=<scene>`). Chromium at laptop sizes and as a phone. Numbers are names and do not change; the order here is
the ranking: 13, 14, 17, 28, 2, 3, 4, 25, 24, 1, 8, 15, 12, 10, 7, 5, 6, 26, 27, 16, 9, 23, 11, 19, 29, 18, 21. Bug 20 is fixed; 22 is fixed on the fix branch.
24 and 25 are on a page that is only a patch.

Shift 19 (26 December, from 20:23 UTC): bugs 15, 16, 26, and 27 tried in the demo of `claude/sprint-10-product-engineer`
(25a007a9, `main` 4778fe41 in it). All four are fixed there, and none is merged. Notes under each.

Shift 9 (26 December, about 10:30 to 11:05 UTC): all the repairs as one tree (the fix branch at 6dd529564 on `main`
at 42d2f06, plus `p32-studio.patch`) tried against 1 to 16. See `t13.md`. 1 to 8, 10, 11, and 13 to 16 are gone there;
12 cannot be seen in the demo; 9 is still there. None of it is live until it is merged.

Shift 7 (26 December, from about 08:24 UTC): #155 is merged and its site pages are live; the fix branch is not merged.
See `first-visit.md`. Bug 11 counts only on the fix branch.

Shift 8 (26 December, from about 09:25 UTC): bugs 11 to 14 looked at on the fix branch at 4023ea7, and the demo studio
of `main` (42d2f06, unchanged since shift 7) walked with the keyboard alone (bugs 15 and 16).

**Fixed, waiting for Gus to merge** means seen working on `claude/sprint-10-product-engineer` (c01a288) merged locally
with `main` (d0bf100), at about 06:28 UTC on 26 December. It merges cleanly and builds (58 pages). The web tests were
not run. Bugs 1 and 5 were not looked at again in shift 5; they were seen fixed in shift 2.

Shift 6 (about 07:35 UTC) looked again at the branch at afd0ed3: bugs 5, 8, and 10 are fixed there (notes under each).
Bug 11 is **in that branch and not live**, so it is best fixed before the merge.

## 28. The sign-in sheet covers the sketch of the visitor's own idea, four seconds after it is drawn

**On `main` (8c523b82, with #159); demo only, not known to be live.** `t39.md`.

- Did: `/app/?demo=guest` at 390x664 and 1366x768, and waited.
- Happens: the sketch starts at 1.7 s, is finished at 5.2 s, and at 9.1 s the sheet rises over it. On the phone it
  covers the whole sketch and the whole reply; only the prompt is left above it. On the laptop the dialog covers about
  three quarters of the sketch.
- Expected: what `GuestStudio.tsx` says it does, "the prompt and the reply's first lines stay readable above it", and
  the sketch with them, since it is the thing to sign in for.
- Who: every signed-out visitor who sends a prompt and gets a sketch, most of all on a phone. Closing the sheet shows
  it all again; nothing says so.
- Code: `dialogDelay` and `DIALOG_AFTER_SKETCH_MS` in `web/src/studio/GuestStudio.tsx`; the sketch stands between the
  prompt and the reply in `GuestConversation`, which pushes the reply under the sheet.
- Shots: `shots/28-sheet-covers-sketch.jpg` (closed, then open), `shots/28-sheet-covers-sketch-laptop.jpg`.

## 29. A link differs from the text around it by hue alone

**On `main` (8c523b82).** Minor.

- Did: read the computed colors of inline links at 390x664.
- Happens: no underline. "Offer terms" on the home page is #7cb7ff in #bbbbbb text, 1.1 to 1 in brightness; "Terms of
  Service" and "Privacy Policy" in the sign-in dialog are #7cb7ff in #868686, 1.8 to 1.
- Expected: 3 to 1, or an underline (WCAG 1.4.1). Most people see the blue; someone who sees color poorly may not.
- Code: the link rule in `web/src/styles.css`, changed by #159.

## 25. Three "Start with this prompt" buttons lead to work that needs a plan

**Fixed in `videos-page.patch` (ed9cc959), seen in shift 16 (`t28.md`); the page is not live.** From the page and the code; no real account.

- Did: the patched `/videos/` at 390x664. Read what the three buttons under the giant, the church, and the egg open.
- Happens: they open `/app/` with `format=Motion+graphics` and a style. The page says "These need a plan", at 5,140
  pixels; the buttons are at 1,590, 2,300, and 3,500. The line under the prompt box says the free credits cover "one
  short video with sound".
- Expected: "Needs a plan" beside those three buttons, or prompts that a free account can make.
- Who: free visitors who came for the giant, the church, or the egg. They sign up and are stopped.
- Code: the films' `start` in the patch's `web/src/site/content/film.ts`; `FilmGrid` in `web/src/site/SitePage.tsx`.
- Also not known: what a free account gets from the six other prompts. Two ask for 20 and 25 seconds, and the free
  generated video is 10 at most (`catalog.json`, `free`). Nobody has sent one of the nine.

## 24. A second film starts while the first goes on playing

**Fixed on the fix branch (fdb50760), seen in shift 16 (`t28.md`); not live** (`main`'s site pages have no video).

- Did: on `/videos/`, played two films by touch at 390x664, and three by mouse at 1366x768.
- Happens: all of them play at once, unmuted. On a phone two stand side by side, so both voices are heard together.
- Expected: starting one pauses the others.
- Who: everyone who tries a second film without pausing the first.
- Code: `FilmGrid` in `web/src/site/SitePage.tsx`, the `<video>` has no `onPlay`. `/text-to-animation/` uses it too.
- Tried: pausing every other `video` on each `play` event, added in the page, left one playing of three. The shape of the
  fix, not tried in the source: an `onPlay` on that `<video>` that pauses its siblings.
- Shot: `shots/24-two-films-play.jpg`.

## 23. An older step still says "a plan or with credits added to your account"

**Fixed on the fix branch in what the server sends (f1cd6aea); open on `main`.** The demo's copy waits for #154 (`t28.md`).

- Did: `?demo=no-plan` at 390x664 and 1366x768, then sent one more message.
- Happens: the card "Cloud engines and video like this open with a plan" turns into a line that says "This step opens
  with a plan or with credits added to your account", beside "Choose a plan". A free account cannot buy credits.
- Expected: "This step opens with a plan. What you have made is kept."
- Who: free accounts that met the stop and went on. Small.
- Code: `PLAN_STOPPED` in `control/turn.py` (also `PLAN_NEEDED`, a route's refusal), and the demo's copy in
  `web/src/studio/demo.ts`. `PLAN_NEEDED_CALL` in `control/service.py` tells the agent the same. Credits an operator
  grants do open the step, so the sentence is true for the server and useless to the visitor.
- Shot: `shots/23-old-plan-line.jpg`.

## 13. The home page says video needs a plan; other pages offer a free one

**Fixed, waiting for Gus to merge** (shift 8, built pages at 390 and 1366: home, its FAQ, `/ai-video-maker/`, and
`/llms.txt` now name the one free video). Still open on `main`; `free-lines.patch` applies to 42d2f06. Since #155.

- Did: read the live home page, then `/ai-video-generator/`, `/pricing/`, `/blender-mcp/`, and `/llms.txt`.
- Happens: home says "300 free credits for its first pictures. Engines and video come with a plan"; its FAQ and
  `/ai-video-maker/` say the same. The others say "A free account makes one short video with sound, up to 10 seconds at
  480p" and "15 minutes in a live Blender window". `/llms.txt` says both.
- Expected: one answer, and the free video named on the home page: it is the best reason to sign up.
- Who: everyone on the home page who wants video or Blender. They believe they must pay first, and many leave.
- Code: `web/src/landing/Pricing.tsx:82,181`, `landing/Faq.tsx:74`, `video-landing/page.ts:41,325`,
  `VideoLanding.tsx:184`, `studio/GuestStudio.tsx:566`. Take the sentences from `site/content/free.ts`.
- Shot: `shots/13-home-first-pictures.jpg`.
- Check first that the free video works (`first-visit.md`).

## 14. Pages offer a cloud machine beside "300 free credits" and never say it needs a plan

**Fixed, waiting for Gus to merge** (shift 8: the pages in table B of `promises.md` that I re-read now say which
machine needs a plan). A free account gets 15 minutes of live Blender and no other machine.

- Did: read every sitemap page (`promises.md`, table B).
- Happens: `/unreal-engine-online/`, `/ai-video-editor/`, `/cloud-blender/`, `/blender-render-farm/`, and others name a
  machine and the free credits, with no word of a plan.
- Expected: `FREE_MACHINE` or `BEYOND_FREE` from `site/content/free.ts` on each.
- Who: people who came for Unreal or a render and are refused after signing up.
- From the pages and the code; no real account.

## 17. Two pages that videos link to have no picture and no video

**Open, live; mostly fixed on the fix branch (55388c2): films on screen 3 of a phone (`t19.md`).** New in shift 10 (`t14.md`). `/text-to-animation/` and `/ai-film-maker/` at 390x664, signed out.

- Did: watched the first ten planned posts and opened the page each one links.
- Happens: seven of the ten open one of these two pages: 20 screens of text and cards, with no picture, film, or still
  (no `img` or `video` element). The fix branch adds two films to the first page, on screens 7 and 8, none to the second.
- Expected: something of what the viewer just watched, in the first screen or two.
- Who: everyone who follows a link from those posts, and searchers for animation or film. None has been posted yet.
- Code: `web/src/site/SitePage.tsx` (the hero is text and a prompt box); films exist only inside a body section on the
  branch.
- Shot: `shots/17-linked-pages-first-screen.jpg` (animation, video maker, film maker, home, left to right).

## 20. On small phones the fix branch pushes "Create account" out of the sign-up dialog

**Fixed on the fix branch (fa61e65, `t19.md`).** It was never live. New in shift 11.

- Did: opened `/#signup` with touch at 375x548 and 320x568 (small iPhones with browser bars), branch with a stand-in
  sign-up service (Google and email on, as live), built with `npm run build`, then the live site, signed out, nothing sent.
- Happens: the button's bottom edge is at 577 where the dialog ends at 536 (375x548), and at 601 against 556
  (320x568): a sliver at most shows. Live: 537 against 536 and 556, so it is in view. Fine on the branch at 360x640,
  390x664, and on laptops, and after "Get Lite" (its line is shorter).
- Expected: the button in view, as live.
- Who: people with the smallest phones who sign up by email. The dialog scrolls, and Google stays in view.
- Code: `START_FREE` in `web/src/lib/startFree.ts` with `FREE_START` (`site/content/free.ts`) makes a line of five
  rows where live has two, under the title (`components/AuthDialog.tsx`).
- Tried: with the line set to "300 free credits: pictures and one short video. No card needed." the button ends at 529
  on both, and "300 free credits, no card: pictures and one short video. More video needs a plan." ends at 529 and 553.
  `START_FREE` is also the line under the prompt box on the home page and site pages: give the dialog its own, or
  shorten both. The two lines were put into the built page to measure them; web tests not run with either.
- Shot: `shots/20-signup-button-hidden.jpg` (live left, branch right, 320x568).

## 21. At 320 wide the sign-up fields run into the dialog's right edge

**Fixed on the fix branch (fa61e65, `t19.md`); still live.** New in shift 11. Small and cosmetic.

- Did: `/#signup` at 320 wide, signed out.
- Happens: Email, Password, and "Create account" end at the dialog's edge (308), with no margin, while "Continue with
  Google" ends at 283. All is readable and pressable. Not at 360 or 375.
- Expected: the same margin on both sides.
- Who: the narrowest phones only.
- Code: the magic-link button under the form (`btn btn-quiet w-full` in `web/src/components/AuthDialog.tsx`) cannot
  wrap (`.btn` has `white-space: nowrap`), is 273 px wide, and stretches the form's one column past its 246 px.
- Shot: `shots/20-signup-button-hidden.jpg`.

## 22. Billing tells a free account its credits last hours on machines it cannot start

**Fixed, waiting for Gus to merge** (b926b1ad, shift 15, `t26.md`); still open on `main`.

- Did: the studio's Settings, Billing, in the demo (`?demo=usage&usage=none&settings=billing`), with the account made a
  free one by a local edit of `studio/demo.ts` (`credits: 300`, `free: {clips_left: 1, engine_minutes: {blender: 15}}`,
  `engines_open: false`), 390x664 and 1366x768.
- Happens: "Your credits last" says 6 hr 49 min on Starter, 2 hr 45 min on Builder, 1 hr 45 min on Studio, and 1 hr 32
  min on Pro. The control plane gives a free account 15 minutes of Blender on Studio and refuses every other machine
  start (`startable` and `free_engine` in `control/service.py`; `catalog.json`, `free`). Nothing seen on the tab names
  the 15 minutes or the one free video.
- Expected: what the account can start: "15 minutes of Blender" on Studio and "Needs a plan" on the rest, and the free
  video named.
- Who: free accounts that open Billing to see what their credits buy. They plan on hours and are refused at the start.
- Code: `MachineRates` in `web/src/studio/settings/Billing.tsx` reads `spendable(me)` and the rates, never `me.free`.
- Not checked: a real account (the demo draws the same component), so the four machines are the demo's.
- Shot: `shots/22-billing-free-hours.jpg`.

## 1. The home page invites a film, and a free account cannot make one

**Changed by #155** (shift 7): a free account now makes one video of up to 10 seconds, so the invitation is true once.
The live home line still names no limit; the fix branch's wording is now wrong (bug 13). As found before:

**Fixed on the branch.** The home page, `/ai-video-generator/`, and `/ai-video-maker/` now say video comes with a plan, at 320 to 1366 wide. The old line is still on the live home page.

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

**Fixed, waiting for Gus to merge.** Three plan cards with buttons sit near the top, "See pricing" goes to them, and nothing scrolls sideways at 320 to 1920. Live still had no plan button at about 06:27 UTC.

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

**Fixed, waiting for Gus to merge.** In the dialog after the first prompt the button is in view at 390x664, 375x548, 320x568, and 1280x640. The plain sign-up dialog is another matter: bug 20. With GitHub on, shift 11 sees the same there as without.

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

**Fixed, waiting for Gus to merge.** The form reads "You picked Lite, billed monthly. Create your account first, then pay in the studio." (Ultra the same). Live still showed the free wording at about 06:27 UTC. Seen with a stand-in sign-up service: whether the choice survives a real sign-up is not checked.

- Did: opened the address the home page's "Get Lite" button links to, `/?plan=lite&interval=month#signup`.
- Happens: "Create your Moody account. Start with 300 free credits. No card needed." Nothing says Lite, $20, or that
  payment comes next. It is word for word the free dialog, so the person cannot tell whether the choice was kept.
- Expected: one line: "Lite, $20 a month. Create your account, then pay."
- Who: visitors who chose to pay before having an account.
- Code: `web/src/components/AuthDialog.tsx:437`. The choice is kept in the address (`lib/offers.ts`,
  `planChoiceIn`); whether it survives sign-up was not checked, since no account may be made.
- Shot: `shots/6-get-lite-dialog.jpg`.

## 11. The fixed line tells a game maker that the free game needs a plan

**Fixed on the branch** (shift 8: the three game pages read "300 free credits, no card, to start your first Three.js
game. Unreal Engine games need a plan."). It was never live.

- Did: on the branch, opened `/ai-game-maker/`, `/make-a-game-with-ai/`, `/three-js-editor/`, and the home page with
  "Three.js game" picked, at 390 wide.
- Happens: under the box, "Start with 300 free credits for your first pictures, no card needed. Video and engines come
  with a plan.", next to "The agent opens Three.js, Blender, and Unreal Engine". A stranger reads that their game needs
  a plan. It does not: the same pages' FAQ says the Three.js game plays with no cloud machine on the free credits, and
  in `control/` only video (and tools that make video) asks for a plan, not `game_character` or `game_prop`.
- Expected: "300 free credits, no card, to start your first Three.js game. Unreal Engine games need a plan."
- Who: everyone who came to make a game for free. They leave before trying the one thing that is free.
- Code: give the three pages a `startLine`, as the music page now has (`web/src/site/content/games.ts`, and the
  `three-js-editor` entry of `engines.ts`). The home page's line does not change with the picker (`web/src/landing/Hero.tsx`).
- Live today: the line is "Start free with 300 credits. No card needed.", and above it the agent works "on a cloud
  GPU", on a page that says the game needs "no cloud machine". The branch removes those words.
- Shot: `shots/11-games-free-line.jpg`.
- Not checked: whether 300 credits covers a character's 3D build. The price is the provider's and is not in the code.

## 15. After "Video", what a person types goes nowhere

**Fixed, waiting for Gus to merge** (f2ce2b5e, shift 19: after "Video", by mouse and by keyboard, the message box has
the focus and takes the words, at 1366x768; on a narrow screen it is left alone on purpose). Still open on `main`. New in
shift 8. Demo studio of `main`, 1366x768, `?demo=movie`.

- Did: pressed "Video" under Create, waited 3 s for "What shall we make?", and typed a sentence.
- Happens: nothing appears. Focus stays on the "Video" button, after a mouse click too. With the keyboard the message
  box is 29 more Tab presses away.
- Expected: a new, empty project puts the cursor in the message box, as the screen says "or write your own".
- Who: everyone who starts a project and types at once; they lose a few seconds, and keyboard users far more.
- Code: `web/src/studio/Workspace.tsx:896` focuses the box only when `props.arrived` is true.
- Shot: `shots/15-typed-nowhere.jpg`.
- Not checked: a real account.

## 12. A person without a plan can lock a project to Unreal, with no word of a plan

**Fixed, waiting for Gus to merge** (shift 8: the branch's `control/test_free.py` passes, 29 tests, among them the
card's "Needs a plan." through the project route). The demo's card still says nothing. Still on `main` in shift 7. Since #155 the agent can change a project's kind in place when asked
(`project_kind`), and the Unreal kind's ready starts are pictures and documents, so it is no longer a dead end. The
card still says "locked in" and names no plan. New in shift 6. Demo studio (`?demo=no-plan`) on the fix branch, phone.

- Did: New project, Games. "Unreal Engine game", then the template "Racing".
- Happens: Unreal and World sit beside Three.js as equals: "Bigger worlds, on a cloud machine." Nothing says plan.
  "Choose one and it is locked in." The demo goes on to "Racing it is. I start Unreal Engine with it next." By the
  code the start is refused without a plan (`Sessions.start`, `paid_for`), and the site says a project's kind does
  not change afterwards.
- Expected: "Needs a plan" on the Unreal and World cards of an account without one, before the lock.
- Who: every free account that picks the bigger-sounding card. Their first project is a dead end.
- Code: no file under `web/src` reads `engines_open` or `has_plan`. The kinds are in `moody/catalog.json`,
  `disciplines[games].kinds`.
- Shots: `shots/12-game-kinds-no-plan.jpg`, `shots/12-unreal-locked.jpg`.
- Not checked: a real account. The real agent is told that machines are closed and may say so before it starts.

## 8. The pages say a video's card shows its price; the card hides it

**Fixed, waiting for Gus to merge** (shift 6: "Generate, 18 credits" on the closed card at 390 and 1366). Still live.
Below as first found. New in shift 4. Seen in the demo studio from `main` (c9e5402); the pages' words are live.

- Did: `?demo=take` at 1366x768 and 390x664: a video card waiting on Generate.
- Happens: the card shows the length, the model, the wait, the pictures, Generate, and View details. No price. One
  press on Generate spends the credits. After View details the price is on the Generate button and in the take, about
  2,000 px down on a laptop and 2,800 px on a phone.
- Expected: the price beside Generate before anything is pressed, as the live pages say: "the clip is made when you press
  Generate on its card, which shows its price" (`/text-to-video/`), "its card shows its price before it is made"
  (`/ltx-studio-alternative/`), and the same on `/pricing/`, `/ai-film-maker/`, `/ai-video-generator/`,
  `/ai-commercial-maker/`, and `/moody-vs-runway/`.
- Who: everyone who makes a video, which means everyone who paid to.
- Code: `web/src/studio/take/TakeCard.tsx:747` (`unfolded && total > 0`). It is meant: the docblock at the top of the
  file says nothing else shows folded, "the price included". Either the card or the pages should change.
- Shot: `shots/8-card-no-price.jpg`.
- Not checked: a real account's card.

## 10. The music page says the agent opens SoundCraft, which a free account cannot

**Fixed, waiting for Gus to merge** (shift 6, 390 and 1366: "for your first songs. Mixing in SoundCraft needs a plan.").
Below as first found. New in shift 5. On the fix branch's wording (`main`'s line is bug 1's). From the page and the code; no real
account.

- Did: `/ai-music-generator/` at 390x844, the song journey.
- Happens: under the prompt box, "The agent opens SoundCraft and works in it with you", then "Start with 300 free credits
  for your first pictures, no card needed. Video and engines come with a plan." A musician is not told that the free
  credits make a song, nor that SoundCraft is one of the "engines". The page's SoundCraft section says its machine is
  billed by the minute, and nowhere that it needs a plan. By the code, a song is paid from free credits (`paid_for` in
  `control/service.py`; `PLAN_TOOLS` in `control/agent.py` has no audio), and starting SoundCraft is refused.
- Expected: "Your 300 free credits make songs. Mixing in SoundCraft comes with a plan."
- Who: people who came for music. Some leave at "pictures"; some expect a mix and are stopped after the song.
- Code: `web/src/site/SitePage.tsx:115` takes `page.startLine`; give the `ai-music-generator` page in
  `web/src/site/content/generate.ts` its own.
- Shot: `shots/10-music-free-line.jpg`.
- Not checked: whether the real agent warns before it composes (it is told that machines are closed to the account), and
  what a song costs out of the 300.

## 7. On a phone, the return key sends the message, and the hint talks about Enter

**Fixed, waiting for Gus to merge.** In the demo chat on a touch screen, return now adds a line. Emulation only.

- Did: `?demo=movie` and `?demo=no-plan` at 390x664 with touch; typed in the home box and in the chat and pressed Enter.
- Happens: Enter sends at once. A phone keyboard has no Shift+Enter, so a person cannot start a new line, and one who
  tries sends half a story. Under each question the chat says "Press Enter in the empty message box to go with the
  recommendation" and the box says "Enter to agree", while the send arrow is dimmed. Tapping the option works.
- Expected: on touch, return adds a line and the arrow sends. The hint says "Tap an answer".
- Who: phone users who write more than one line. They lose a turn, not the account.
- Code: `web/src/studio/Composer.tsx:278`, `web/src/landing/PromptBox.tsx:149`; the words in `Composer.tsx` (the
  placeholder) and `studio/Conversation.tsx` (`ask-hint`). No check for a touch screen in any of them.
- Not checked: a real phone keyboard. Enter was pressed in Chromium's phone emulation, and the rest is from the code.
- Shot: `shots/7-phone-enter.jpg`.

## 5. On a phone, a running cloud machine is out of sight

**Fixed, waiting for Gus to merge.** The header says "1 machine on" at 320 and 390. At 320 the project's name shrinks to about one letter. "Show on screen" is now 44 px tall on a phone (shift 6).

- Did: `?demo=movie` at 390x844, approved "Start FilmCraft" (171 credits an hour).
- Happens: the header shows only the project's name. "Agent working" is hidden under 640 px, and the running
  machine is listed only in the side panel behind an unlabeled icon. The chat's "Show on screen" link is 16 px tall.
- Expected: a mark in the header that a machine is running and costing credits.
- Who: paying users on phones.
- Code: `web/src/studio/Workspace.tsx:755-765` (`hidden ... sm:flex`).
- Shot (the approval, before the start): `shots/4-phone-approve.jpg`.

## 6. The pricing page offers yearly billing that no page prices

**Mostly fixed, waiting for Gus to merge.** `/pricing/` no longer mentions yearly billing. The terms still say "Plans are billed monthly or annually". Live `/pricing/` still said "monthly or yearly" at about 06:27 UTC.

- Did: read all 57 pages, and the home page's plan cards.
- Happens: `/pricing/` says plans are "billed monthly or yearly" and "once a year for less", its search description
  says "monthly or annual plan", and the terms say the same. No page gives a yearly price, the home cards have no
  Monthly/Annual switch, and every card says "billed each month". The switch shows only when a yearly price is on sale
  (`web/src/components/offers/OfferPlans.tsx`), so none seems to be.
- Expected: a yearly price, or no mention of one.
- Who: people comparing prices; a small group, but it is a promise about money.
- Code: `web/src/site/content/hubs.ts:788-807`. Not in the Product engineer's P06 table as of shift 2.
- Not checked: the Billing tab of a signed-in account.

## 26. A scheduled task never says what a run costs, or what one cost

**Fixed, waiting for Gus to merge** (9e49927d, shift 19). The form says "Each run spends credits, as a message in the
chat does.", above Save, at 1366x768, 1366x650, 390x664, and 320x568; on the two phone sizes it is below the first
screen, and so is Save. A task's history says "15 credits" or "under 1 credit" beside each past run. The run that "Run
now" adds in the demo has no figure. The list's "Recent" rows have none either. No real run was seen.

New on `main` with #154. Demo studio built from `main` at 4778fe41; no real run was seen. The form at laptop and phone sizes, the rest at laptop size.

**Did:** set up a one-off and an hourly task, tried the monthly form, opened task pages and their runs, pressed "Run now".
**Happened:** the form says when it runs, the time zone, and what it may post or make unasked. Neither it, nor the task's
page, nor the history, nor the Scheduled list says that a run spends credits, or how many one spent.
**Expected:** a line in the form that each run spends credits, and the credits of each past run beside it.
**Code:** no `credits` in `moody/web/src/studio/schedule/`, though a run carries them (`control/schedule.py`, `run_view`).
![](shots/27-no-cost.jpg)

## 27. Closing the new-task form throws away what was typed, without asking

**Fixed, waiting for Gus to merge** (5df31af6, shift 19). The words were there again after Escape, the X, and the back
arrow, at all four sizes, and "Cancel" empties the form. Editing a saved task still drops its changes, on purpose.

**Did:** "New", typed an instruction, pressed Escape; again with the X; again with the back arrow. Laptop.
**Happened:** the form closes at once, and "New" opens empty.
**Expected:** ask "Discard?" once something is typed, or keep the words for the next "New".
**Code:** `moody/web/src/studio/schedule/ScheduleDialog.tsx` (`onClose`, `back`).
![](shots/26-form-discard.jpg)

## 16. The studio has no way past the sidebar by keyboard

**Fixed as written, waiting for Gus to merge** (f2ce2b5e, shift 19): "Skip to content" is the first Tab stop, and a
picked answer keeps the focus. **Left over:** the link lands at the top of the conversation, and the message box is after
all of it. In `?demo=no-plan` it takes 105 presses with the link and 131 without (`?demo=take`: 102 and 128;
`?demo=movie` while its first turn runs: 9 and 37). A second link, "Skip to the message box", would end it.

As first found, new in shift 8, in the demo studio of `main`, 1366x768, keyboard only.

- Did: tabbed from the top of an open project.
- Happens: the message box is the 32nd stop, after the logo, seven kinds, and every project with its menu. It grows
  with each project. After picking an answer, or pressing Generate, focus drops to the page body; the next Tab goes on
  from nearby, so a sighted person is not lost.
- Expected: a "Skip to content" link, as the site has (`landing/Landing.tsx`, `site/SiteShell.tsx`).
- Who: keyboard and screen-reader users only.
- What works: focus is visible on the buttons, the message box, and the panel divider; the plan dialog and the picture
  viewer take focus and give it back on Escape; Shift+Tab from the box reaches the answer choices in 4 presses.
- Not checked: a screen reader.

## 9. The demo asks before starting a cloud machine; by the code, the product does not

**Open.** New in shift 4. From reading the code; no real account to see it.

- Did: `?demo=movie` (public at `moody.tools/app/`) stops to ask "Start FilmCraft", a machine billed by the minute.
- Happens: in `control/agent.py` only `http_request`, `github_pr`, `github_merge`, `social_post`, and `ads` ask, unless
  an operator adds more. Starting an engine does not. `/ai-creative-agent/` also lists no machine among what asks.
- Expected: the demo shows what the product does.
- Who: people who try the demo and then expect to be asked before machine time is spent.
- Code: `web/src/studio/demoMovie.ts` (the approval at the fourth turn).

## 19. Captions on the pale film cards are hard to read

**Open, live; fixed on the fix branch (55388c2, `t19.md`).** New in shift 10 (`t16.md`). Home page, "Short films, made by the agent", 390x664.

- Happens: white titles and style names over pale posters (the whiteboard, the chart, the old map). Measured 3.8 to 4.4
  to 1, and about 3 where the poster is palest; "3 YEARS" in the map poster shows through its title.
- Expected: 4.5 to 1.
- Who: everyone who looks at the examples on a phone, more in sunlight.
- Code: `.film-caption` in `web/src/landing/landing.css:1211`: a darker or taller shade behind it.
- Shot: `shots/19-caption-on-poster.jpg`.

## 18. The Builder tier says its hardware twice

**Open, live; fixed on the fix branch (55388c2, `t19.md`).** New in shift 10 (`t15.md`). `/pricing/`, the tier list.

- Happens: "Builder: no GPU (software rendering), 4 CPU cores, and 16 GB of RAM. 4 CPU cores (8 vCPUs) and 16 GB of
  memory: builds and publishes Unreal games, and runs Blender."
- Expected: the hardware once.
- Who: people comparing tiers; small, and it looks unfinished.
- Code: `moody/catalog.json`, the Builder tier's `blurb`, which repeats what `web/src/site/content/hubs.ts` writes from
  the tier's fields (`hardware`). No shot.

# From a video to the site (card T09)

Sound designer's mixes of V01, V14, V25, V35, seen as eight frames each (not heard). moody.tools live at 390x664,
about 07:32 UTC. A screen is 664 px.

| Video, and what it promises | First screen of moody.tools | Where the person should land | What is missing there |
| --- | --- | --- | --- |
| V01, black hole: "This film was drawn in code." | No. "Film, game, song, or 3D world" | `/text-to-animation/`, "drawn in code" at screen 5 | Live does not say there that it needs a plan; the branch does |
| V14, word test: "Make your own word video" | No | `/text-to-animation/`, "Bold Words" at screen 6 | The same. A free account cannot make this video |
| V25, one street in six looks: "Drawn in code with Moody" | No | No page. "3D" on `/text-to-animation/` means Blender | Nothing found that says Moody draws 3D films in code |
| V35, pick a look: "Make yours at moody.tools" | Partly: "film" | `/ai-filmmaking/`, "The look is chosen from pictures" at screen 6 | The clip is code-drawn art; the plan a film's video needs is not by that line |

For the Editor's links (E11) and the Launch lead: link V01 and V14 to `/text-to-animation/` and V35 to
`/ai-filmmaking/`, not to the home page. V25 has nowhere to go. A link in a profile reaches only the home page, which
shows none of the four things above in words.

# The song journey (card T06, first half)

- **Demo:** the new project screen shows seven kinds and a box, with nothing about credits or plans. A song typed there
  gets "This is the demo, so nothing is generated here". No song, and no plan stop, can be seen in demo mode.
- **By the code**, a person without a plan gets the song and is stopped at SoundCraft. The studio's pages do not read
  `engines_open`, so the first sign in the interface is the refusal. See bug 10.

# Every link and form (card T04)

All 57 sitemap pages answered 200, at 390 px and 1366 px: no sideways scroll, no broken picture or video, no failed
request, no console error. Links to Moody's own pages all answered 200, a mistyped address gets a useful 404 page, and
"Sign in" opens its dialog. Plan prices, weekly credits, packs, and the 300 free credits on the pages match
`catalog.json` on `main`. The one cut text found: two example quotes on `/ai-video-maker/` end in "…" on a laptop.
**Not checked:** links to outside sites (runway.com, vagon.io, ltx.io, blender.org, and the rest are blocked from this
machine), submitting any prompt box or sign-up form, and the reset-password form.

# What #148 changed (card T07)

The live site has it: `/models/`, `/pricing/`, `/ai-film-maker/`, and `/ai-video-generator/` name Kling 4.5.

- **Film card, demo, 1366 and 390 wide:** opens folded; the reference pictures open in the viewer. See bug 8.
- **Viewer:** the X, Escape, and a press outside the picture each closed it, at both sizes. Only pictures were tried, not
  a video or a PDF.
- **Settings, Models:** found in 3 clicks on a laptop (Account, Settings, Models) and 4 taps on a phone. No console error.
- **Pages:** all 57 sitemap pages once at 390 px, with closed FAQ answers opened: no broken picture, no failed request,
  no sideways scroll. The claim that disagrees with the product is bug 8. Cut text was not looked for again by eye.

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

# The first film, in demo mode (card T02)

`?demo=movie` on a phone, all by touch: story, characters, style card, approval to start FilmCraft, pre-production by
five helpers, four animation tests, and my answer on the motion. Then the agent says "That is as far as this scene is
scripted". **No film comes out of demo mode**, so nobody can see the end of a first film without a real account.

Demo mode also cannot show real sign-up, the balance of a fresh free account, real waits, costs, and failures, a live
engine stream (the Screen is a still), or payment at Stripe.

# The rest of the phone (card T03)

With touch at 390x664: the sidebar, the panels, the library, attaching a picture to a message, and the plan dialog
through "Choose Lite" to "Welcome to Lite" all worked. Not checked: the library's own upload button.

# A slow phone, and a keyboard alone (card T10)

Live, signed out, 26 December, shift 7. **No bug found.**

**Slow phone** (390x664, 1.6 Mbit/s, 150 ms, emulated): the home page, `/pricing/`, and `/text-to-animation/` showed
their heading, text, and prompt box, with the header buttons, at the 3, 5, and 10 second screenshots. Loading finished
at 2 s on the last two (0.22 MB each, mostly script and font) and at 11 s on the home page. The home page took 6.7 MB
in 35 s, 5.0 MB of it `/media/landing/studio-reels.mp4` (the moving cards, `landing/StudioStage.tsx`).

**Keyboard alone** (1366x768, home page):

| To reach | Keys | Where you see you are |
| --- | --- | --- |
| "Sign in" | 7 Tab | Ring on the link; Escape closes the dialog and focus returns to it |
| The prompt box | 9 Tab | Lime border on the box |
| A plan | 6 Tab to "Pricing", Enter, 1 Tab | "Get Lite" in view (39 Tab without the header link) |

Not tried: a screen reader, a real phone, sending a prompt.

# A Blender script, in demo mode (shift 11)

`?demo=empty` on the fix branch at 9a0fd09, at 390x664 with touch and 1366x768. **No bug found.**

- "Run my Blender script" opens a file chooser for `.py`, `.blend`, and `.glb`, attaches the file, writes the request,
  and waits for Send. Words typed first are kept. Send answers that the demo generates nothing.
- A `.fbx` handed to the chooser by the test, past its filter, is attached too. Whether the agent can use it was not seen.
- No picture and no `.blend` can be seen in the demo, and no real account was tried.

# Ideas (not bugs)

- Scheduled tasks: with "Hourly" the form says only "Runs every 2 hours.", with no first time or zone until it is saved.
- Scheduled tasks: the list's rows name no time zone; only the form and the task's page do.
- Scheduled tasks: "Runs on the 31st of every month" does not say what happens in a shorter month (it runs on the last
  day).

- Removing the attached script leaves "Run this in Blender..." in the box, so Send would ask for a file that is gone.
- After a script is attached, pressing another ready start keeps the script and the words in the box of the new project.
- On a phone the home page takes 6.7 MB, mostly the 5 MB reel behind the first screen. A smaller reel for narrow
  screens would save a visitor on mobile data most of it.

- The model list in Settings shows no price, so a person cannot tell which model costs less before choosing it.
- After "Welcome to Lite", the video the person had asked for stays unmade until they ask again. Offer "Make the teaser
  now". Seen in the demo only, where the plan is bought at once; real payment leaves the page for Stripe.
- On a phone, most task pages open on a long paragraph and the "Start creating" button of the prompt box is below the
  first screen (the header has one). Shorten the lede or put the box above it.

- Say on the home page what a plan buys in output. The demo's plan dialog says Lite's 462 weekly credits are "about
  8 seconds of video with Seedance 2.5"; a film maker should learn that before signing up, not after. Seen in the demo
  only.
- Show a dollar figure near the first prompt box ("plans from $20 a month").
- The style card's button says "Go with this style" and the line beside it "until you lock it in"
  (`web/src/studio/ui/LockBar.tsx:132`): use one wording.

# The game journey (card T06, second half)

- **Site:** no live game page says that anything needs a plan beside its prompt box. The branch says it, too broadly
  (bug 11).
- **Studio:** the first place a plan matters is the choice of kind, and nothing there says so (bug 12). In demo mode
  the Unreal path ends at "I start Unreal Engine with it next", so the refusal itself was not seen.
- **By the code**, a free account can build and share a Three.js game.
