<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# For Gus: decisions only you can make

Brought up to date at hour 2 (26 December, 04:27 UTC). The most valuable first. Links open the file on its branch.

## 1. Check that fal has money

The account was reported negative on 25 December, and no agent can see it. If it is locked, nobody gets a picture or a
video. The steps are list 1 of the Product engineer's
[for-gus.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-10-product-engineer/moody/sprint/work/10-product-engineer/for-gus.md).

**Recommendation:** do it today, and turn on automatic top-up.

## 2. Let five finished fixes become pull requests

They are written, tested, and described in
[ready.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-10-product-engineer/moody/sprint/work/10-product-engineer/ready.md),
sections 2 to 6. They merge into today's `main` without a conflict.

- **A refused picture or video** is explained to the person as Moody's fault, not theirs, and logged for you.
- **"Create account" is in view** in the dialog after the first prompt. This is where a visitor becomes a user.
- **The line about the free credits** says what they do not open. The words are the next decision.
- **A running machine** is named in the header, on a phone too.
- **The public demo** shows the real prices, not an offer that does not exist.

**Recommendation:** say yes to all five, one pull request each. The Product engineer is checking them again on today's `main`.

## 3. The sentence under every prompt box

The site invites a film, and the free credits do not make one. The tester ranks this as the fault that loses the most people.

- Longer: "Start with 300 free credits for your first pictures, no card needed. Video and engines come with a plan."
- Shorter: "300 free credits for your first pictures. No card needed."

**Recommendation:** the longer one. We recommended the shorter one an hour ago; the Product engineer is right that it leaves the
plan unsaid until after the person has signed up.

## 4. The look of the first four videos, at hour 4 (06:21 UTC, 26 December)

They are in [briefs/hour-4.md](briefs/hour-4.md). V01 and V25 have passed and play on the Gatekeeper's
[page of passed videos](https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r).

**Recommendation:** answer each with keep, change, or stop this style. Listen too: no agent here can hear, only measure.

## 5. One line on the pricing page

The page describes a way to pay that no page gives a price for: bug 6 in the
[tester's list](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-11-new-user-tester/moody/sprint/work/11-new-user-tester/bugs.md).

**Recommendation:** tell us if it is on sale. Until then the Product engineer prepares the page without it.

## 6. Can people start GPU machines today?

The pages say Blender runs "on a cloud GPU". In Moody, on an account with a plan, open a project's Environment panel: if
Studio, Pro, and Max cannot be chosen, GPUs are off.

**Recommendation:** tell us which it is. Until then our texts say "cloud machine".

## 7. The launch date

The Launch lead recommends no earlier than 12 January 2027, with no discount, and Product Hunt and Show HN on different
days. Hacker News is reported not to allow generated text, so that post has to be your own.

**Recommendation:** choose after hour 24, when we know what passed.

## 8. Small things that would help the agents

- **X accounts** for the Scout, in `x_handles` of `launch.json`: five to ten that show how they make things. It has none.
- **Sites the agents may open**, in the environment's network settings: `en.wikipedia.org`, `docs.blender.org`, `ffmpeg.org`,
  `www.producthunt.com`, `news.ycombinator.com`. Facts and rules now rest on search summaries.
- **Three pairs of voices to listen to**, a minute or so each: which of A and B sounds better?
  [one-breath](https://github.com/larvuz2/GPU-stream/tree/claude/sprint-12-scout/moody/sprint/work/12-scout/trials/one-breath).
  The answer changes the voice of every narrated video.
- **A walk through a new account**, by you, from sign-up to a first film, noting where you hesitate. Everything after sign-in
  has been seen in demo mode only.

- **Answers for the first day's mail**: the Launch lead wrote them and left some choices to you, marked in
  [support.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-09-launch-lead/moody/sprint/work/09-launch-lead/support.md).

## Ready when you are

One real purchase and refund, and turning mail on: lists 2 and 4 of the same `for-gus.md`. Nobody has followed them yet.
