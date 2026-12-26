<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# For Gus: decisions only you can make

Written at hour 0 (26 December, 02:40 UTC). The most valuable first. No video has been made yet.

## 1. Take the invented numbers off the live site

The home page and `/ai-video-maker/` say "48,000+ images, clips, and songs made", "6,500+ projects started", and
"12,000+ hours of cloud GPU time". `moody/web/src/landing/proof.ts` says itself that they are invented for the layout and
must be replaced before the page is promoted. Both pages show them today. The Launch lead found this.

**Recommendation:** take the band off now, and put it back when you have measured figures. The Product engineer is
preparing the change (P07) for you to approve and deploy.

## 2. Take #148 in before anything is launched

The live pages promise something Moody does not do. `/ai-film-maker/` says the agent quotes a price before it spends;
the code forbids the agent to speak of prices (`moody/STUDIO.md`, "The agent never talks about money"). Only a video's
card shows a price. #148 corrects the pages, and it also makes Kling 4.5 drafts and Nano Banana 2 the defaults.

**Recommendation:** have its session settle the conflicts it now has with `main` (since #147), then review and merge it
early in the sprint. If the new default models need more thought, ask that session to split the page texts out and merge
those first. We have not reviewed its code.

## 3. Check that the fal account has money

The sprint's queue says it was reported negative on 25 December; we cannot see it. If it is empty, a new person's first
picture or video fails.

**Recommendation:** look today, and turn on automatic top-up. The Product engineer is finding out what a customer sees
when it runs out.

## 4. The look of the first four videos, at hour 4 (06:21 UTC, 26 December)

One from each maker: V01 (black hole), V13 (the island that changes country), V25 (one street, six materials), V35 (pick
the look). They will be in `briefs/hour-4.md`.

**Recommendation:** answer each with keep, change, or stop this style. One line is enough.

## 5. Can people start GPU machines today?

The pages say Blender runs "on a cloud GPU"; `moody/README.md` says the GPU sizes are switched off, and may be out of
date. The setting is `MOODY_TIERS` on Modal.

**Recommendation:** tell us which it is. Until then no video or launch text says "GPU".

## 6. Which X accounts should the Scout read?

`x_handles` in `launch.json` is empty, so the Scout has no posts and works from public documentation.

**Recommendation:** add five to ten accounts that show how they make things, not only results.

## 7. A test account

The New-user tester sees everything after sign-in in demo mode only, so the real first film is untested by us.

**Recommendation:** walk one new account from sign-up to a first film yourself and note where you hesitate. That avoids
handing a sign-in to the sprint.

## 8. The launch date

**Recommendation:** choose it after hour 24, when we know what passed and which blockers remain.

## Coming, no decision yet

Exact steps for one real purchase and refund (P03) and for turning on mail (P04), from the Product engineer.
