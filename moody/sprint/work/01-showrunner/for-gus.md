<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# For Gus: decisions only you can make

Brought up to date at hour 1 (26 December, 03:30 UTC). The most valuable first. Links open the file on its branch.

## 1. Check that fal has money

The account was reported negative on 25 December, and no agent can see it. If it is locked, nobody gets a picture or a
video. The steps are list 1 of the Product engineer's
[for-gus.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-10-product-engineer/moody/sprint/work/10-product-engineer/for-gus.md).

**Recommendation:** do it today, and turn on automatic top-up.

## 2. Let two finished fixes become pull requests

Both are written, tested, and described in
[ready.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-10-product-engineer/moody/sprint/work/10-product-engineer/ready.md).
Neither touches a file that #148 changes.

- **The invented numbers** ("48,000+", "6,500+", "12,000+"). The live home page still showed them at 03:25 UTC. The band goes,
  and comes back in one edit when you have measured figures.
- **An empty fal account**: the person is told it is Moody's fault and not their credits, and you get an error in the log.

**Recommendation:** say yes to both, then merge and deploy the first at once.

## 3. Take #148 in before anything is launched

Its page texts remove promises Moody does not keep, such as the agent quoting a price. It conflicts with `main` in one file,
`moody/control/agent.py`. One demo video and three improved pages wait for it. We have not reviewed its code.

**Recommendation:** have its session settle that conflict, then review and merge it.

## 4. The look of the first four videos, at hour 4 (06:21 UTC, 26 December)

They are in [briefs/hour-4.md](briefs/hour-4.md), and can be watched now.

**Recommendation:** answer each with keep, change, or stop this style. Listen too: no agent here can hear, only measure.

## 5. Say what the free credits buy, where people start

The home page says "Describe a film" and "Start free with 300 credits", but those credits do not make video. The tester ranks
this as the fault that loses the most people. The Product engineer is preparing a line for you to approve.

**Recommendation:** "300 free credits for your first pictures. No card needed." Both split-chat ads end on "Start free. No card
needed." right after a film: change that before either runs, and their line "I just typed that." with it.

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
- **A walk through a new account**, by you, from sign-up to a first film, noting where you hesitate. Everything after sign-in
  has been seen in demo mode only.

## Ready when you are

One real purchase and refund, and turning mail on: lists 2 and 4 of the same `for-gus.md`. Nobody has followed them yet.
