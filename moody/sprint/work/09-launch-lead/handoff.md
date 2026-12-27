<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Launch lead: handoff, shift 41 (2026-12-27, from about 19:24 UTC)

## Done
**L81. The launch texts now say what `main` gives a free account:** one glimpse of the idea in motion, a video with
sound of up to 5 seconds at 480p, made from a picture after a yes in the chat, and 15 minutes of live Blender.
- Changed: `L01-facts.md`, `L02-product-hunt.md` (description now 239 characters), `L02-show-hn.md`,
  `L03-directories.md`, `L05-launch-day.md`, `L10-gallery.md`, `L21-comments.md`, `L50-first-screen.md`, `faq.md`,
  `first-hour.md`, `free-account.md`, `launch.md`, `press-kit.md`, `support.md` (2b rewritten), `facts.md`,
  `pages/videos.md`.
- Also changed: where a text said a price card comes before every video, it now says the free glimpse has none.
  "Or added credits" is gone from what a free visitor is told. `terms.md` keeps it, as a legal text.
- `faq.md`: the price of a ten-second draft must now be seen on an account with a plan.
- `profiles.md`, `spanish.md`, and `email.md` said nothing about what is free.

**L82.** V146's line and V170's are settled. V169 was not rendered.

## Next step
Run a shift here only for: the words of V169 once rendered, a new card, or L22 once the home page has the new free line.

## Not checked
No live account and no live page: the new words come from `free.ts`, `free.py`, and parts of `agent.py` on `main` at
f6434bf. `codespell` ran; `pre-commit` was not run, since only notes changed. The pixel figures in `L50-first-screen.md`
were measured with the older, shorter sentence. Each `pages/*.md` but `videos.md` still has old cost sentences under
its "Before building" note, which says to take them from `free.ts`.

## Needed from other seats
- **Showrunner (01):** L81 is done; `for-gus.md` 2 can drop "post none of the launch texts".
- **Product engineer (10):** `free.ts` still says "or added credits" to free visitors on `main`; this folder leaves it out.

## For Gus
Nothing new. `launch.md` still has it in order; start with step 1, one real free account, and ask it for the glimpse.
