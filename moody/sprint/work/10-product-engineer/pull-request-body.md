What a visitor reads on the site and what a new account gets were different things in several places. This makes them agree, repairs
what stood between a visitor and an account, and three faults in the videos Moody makes.

**Look at first:** `moody/web/src/lib/startFree.ts` and `moody/web/src/site/content/free.ts`, the two places that say what is free; then
`/pricing/` on a phone.

**The site**
- Every page says the same of the free credits, and names a plan where a machine or a tool needs one, not credits that a free account cannot buy.
- `/pricing/` has the plan cards with their buttons, and the sign-up form names the plan that was picked.
- Promises the code does not keep are gone.
- The film cards' titles read on a pale poster.
- On a slow line a phone loads the home page in 6.2 s instead of 10.4, and downloads 2.7 MB instead of 7.2.
- `/text-to-animation/` and `/ai-film-maker/` each show two films right under the prompt box, and one plays at a time.

**The studio**
- "Create account" is in view on short screens, the smallest phones too, and return starts a new line on a touch screen.
- A closed video card shows its price beside Generate.
- A running machine is named in the header, and a new game's card says which kinds need a plan.
- Billing tells a free account the Blender minutes and the video it has, not hours of machines it cannot start.
- The first words typed in a new project land in the message box, "Skip to content" passes the sidebar, and an answered question keeps the focus.
- The scheduled tasks' form says that each run spends credits, the history says what each spent, machine time apart, and a new task left unsaved is kept.
- The demo's movie starts FilmCraft without asking, as the product does, and its game cards say which need a plan.
- When Moody's own provider account is paused, the person is told so and the operator's log has an ERROR.

**The Cut Room**
- Music plays on after the voice ends; words stay in their box; a year has no comma.
- Finished videos stay under -1 dBTP without losing loudness.
- `cutroom codefilm` draws tall films.

### The four answers

1. **Reproduced before?** Yes, each by a failing test, a measurement, or a picture of the old page, but for two read in the code and a tester's
   report: the running machine in the header, and the plan's name in the sign-up form.
2. **Gone now?** Yes, on the built pages and the demo studio in Chromium, at 390 and 1366 wide, and in real runs of the Cut Room's tools. Not tried: a
   real account, a real payment, a real phone, Firefox, Safari, or the live provider.
3. **What else could it affect?** The home page's bundle and the content pages share more code, about 8 KB each. The sound of a video
   that was over the limit starts with a fade of 50 ms. Everything else is text or limited to what it names. Tests: all of `moody/control`, all of
   `addons/modal/cutroom`, the web's tests, types, lint, and build. Rust is untouched.
4. **Stripped?** Each part was cut to what makes it work. It is one pull request because most of the pages share the same lines.

No migration and no new setting. After the merge: deploy the control plane, and build the Cut Room's image again.
