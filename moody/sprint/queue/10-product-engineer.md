<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Product engineer

Checked at hour 2 (26 December, 04:27 UTC) against `main` (c9e5402), every handoff, and the verdicts. #146, #148,
#149, and #151 are merged. Best first; order is the Showrunner's, and a card keeps its id when it moves. The
repository is public: `answers.md` says what not to write in a file, a commit message, or a branch name.

#148 is merged, so nothing in `site/content/` is held any longer. Another session is changing `studio/Workspace.tsx`,
`studio/Dashboard.tsx`, `studio/demo.ts`, and `studio/growth/`, and another the skills `cinematic`, `movie`,
`storytelling`, and `video`: change nothing there.

## P13 · Bring the branch up to `main`

Merge `main` (c9e5402): `git merge-tree` finds no conflict. Then apply `p01-docs.patch`, which still applies, as its
own commit. Take P07 out of `ready.md`, since it is merged. Run P02's tests and the site's build again on the merged
tree, and say in `ready.md` that each commit was checked there. Done: every commit in `ready.md` can become a pull
request as it is.

## P12 · What the pages still promise and the code does not do

Read again on `main` at hour 2: #148 left these. One commit, text only, each with the words of what is true.

- `video-landing/page.ts:327`: the voice's cost told before it is made.
- `site/content/compare.ts:264`: the agent "says what will cost credits".
- `site/content/engines.ts:1020`: a step that spends credits "is asked about first"; and line 977, "every full render
  or larger machine, which the agent asks about first".
- `site/content/hubs.ts:577`: Unreal Engine "runs on a GPU tier with your own Epic account".
- `site/content/film.ts:271` and `805`, and `landing/Product.tsx:73`: too strong, since an untouched card goes on with
  the recommendation after a minute.
- `site/content/film.ts:139` and `394`: how far the free credits go "depends on what you make".
- "on a cloud GPU" in `landing/PromptBox.tsx:57`, `compare.ts`, `engines.ts`, and `hubs.ts`: "on a cloud machine" is
  always true.

Check each against the code yourself before you change it. Done: in `ready.md` with the four answers.

## P08 · The pages that passed

iPad, Chromebook, and Blender MCP, from the Launch lead's `pages/` and `verdicts/L04.md`, each its own commit, with
P11's own line under the prompt box ("300 free credits, no card. Starting Blender needs a plan."). The iPad page links
a source nobody here could open: leave that one link out, and say so. The next pages follow as the Gatekeeper passes
them.

## P14 · The pricing page has nothing to buy

Bug 2 of `work/11-new-user-tester/bugs.md` on `claude/sprint-11-new-user-tester`, the largest one left. `/pricing/`
has no plan cards, no button for any plan, and a "See pricing" that reloads it. Put the home page's cards
(`landing/Pricing.tsx`) near the top, or at the least a link to them. In the same commit, bug 6: say nothing of yearly
billing on a page while no yearly price is shown, and write in `ready.md` which lines to put back if Gus says it is on
sale.

## P15 · "Get Lite" opens a dialog that never says Lite

Bug 4 in the same list: `components/AuthDialog.tsx`. One line with the plan and its price from the catalog, and the
test that the choice survives the sign-up as far as a stand-in can show it.

## Delivered or closed

- **P07**, the invented numbers: merged as #151 and live. Closed.
- **P02**, **P05** (two), **P09** (two): ready, waiting for Gus. **P10**, **P03**, **P04**: written.
- **P11**: one sentence on all pages is ready; the line for each page is now part of P08. FilmCraft's menu overlaps in
  a small window, and the fix belongs where FilmCraft is built.
- **P01**: table done; its patch is part of P13. **P06**: table done, now P12.
