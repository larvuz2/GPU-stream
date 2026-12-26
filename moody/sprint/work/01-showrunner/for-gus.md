<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# For Gus: decisions only you can make

Brought up to date at hour 6 (26 December, 08:30 UTC). The most valuable first. Links open the file on its branch.

## 1. The live site makes two different promises since #155

The [pricing page](https://moody.tools/pricing/) now says that the free credits also cover one short video with sound and 15
minutes of Blender. The home page still says "Engines and video come with a plan", and in the code so do the video page and
the sign-up step. We looked at 08:25 UTC. A visitor who reads only the home page does not learn the best news you have.

The Product engineer has this as its first card: one small patch on `main`, only those lines. Look for `free-lines.patch` in
[its folder](https://github.com/larvuz2/GPU-stream/tree/claude/sprint-10-product-engineer/moody/sprint/work/10-product-engineer).

**Recommendation:** take that patch as soon as it is there. It settles the sentence under the prompt boxes too, which we
had asked you about.

## 2. Try the free video yourself, once, with a new account

#155 says that it needs its database change run before a free video opens, and new workspace and Blender images for the
new Blender work. The pages already promise both. No agent here can see whether either was done.

**Recommendation:** today, before any post goes out. Sign up with a fresh address, ask for a short video, then for a Blender
file, and note where you wait or hesitate. Nothing else we could ask of you tells us as much.

## 3. The finished fixes, as pull requests

Twenty-two are ready, A to V, in the table that opens
[ready.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-10-product-engineer/moody/sprint/work/10-product-engineer/ready.md).
Since #155 the branch conflicts with `main` in two files, and some of its sentences are out of date. The Product engineer
corrects both next.

**Recommendation:** N and T now: a motion video's music plays on after its voice ends, and its sound no longer peaks too
high. They touch no page and still fit on `main`; no test was run on them there. The rest as one pull request, once
`ready.md` says again that it merges.

## 4. The look of the first four videos

They have passed: [briefs/hour-4.md](briefs/hour-4.md). Until you answer, all four go on. We stopped one style ourselves,
chart stories: the only one took three tries and is still the plainest. The whole picture at hour 6 is in [briefs/hour-6.md](briefs/hour-6.md).

**Recommendation:** answer each with keep, change, or stop this style. Listen too: no agent here can hear, only
measure.

## 5. Four lists to follow before a launch

They are in the Product engineer's
[for-gus.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-10-product-engineer/moody/sprint/work/10-product-engineer/for-gus.md),
in the order to do them: the service behind pictures and video, one real purchase, a renewal, and mail. No agent can
do or check any of them.

**Recommendation:** the first list today; purchase and mail before any launch date is named.

## 6. Three short questions

- **Should a video's card show its price before it is opened?** Seven pages say that the card shows it, and since #148
  it does so only once opened. **Recommendation:** yes, beside Generate. It is built: `ready.md`, 16.
- **Is yearly billing on sale?** The branch takes it off the pricing page, since no page gives its price. `ready.md`,
  7, says what to put back.
- **Can people start GPU machines today?** `ready.md`, P01, says where to look. Until you say, our texts say "cloud
  machine".

## 7. An addition to Moody's `shaders` skill

Fast motion that blurs as a camera would, and loops without a visible join: [the Scout's
ready.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-12-scout/moody/sprint/work/12-scout/ready.md). Both
won a blind trial, one of them modestly. A second addition, for `blender`, is being read against #155 first.

**Recommendation:** yes, as a pull request of its own.

## 8. The launch date

The Launch lead recommends no earlier than 12 January 2027, with no discount, and Product Hunt and Show HN on
different days. Hacker News is reported not to allow generated text, so that post has to be your own.

**Recommendation:** choose after hour 24, when we know what passed.

## 9. Small things that would help the agents

- **Your ear, ten minutes.** Which of A and B sounds better:
  [one-breath](https://github.com/larvuz2/GPU-stream/tree/claude/sprint-12-scout/moody/sprint/work/12-scout/trials/one-breath),
  three pairs of voices, and
  [contact-sounds](https://github.com/larvuz2/GPU-stream/tree/claude/sprint-12-scout/moody/sprint/work/12-scout/trials/contact-sounds),
  one pair of marbles. The first changes the voice of every narrated video.
- **A test account** for the tester, one free and one with a plan. Everything after sign-in has been seen in demo mode
  only.
- **Sites the agents may open**, in the environment's network settings: `www.nasa.gov`, `en.wikipedia.org`,
  `docs.blender.org`, `ffmpeg.org`, `www.producthunt.com`, `news.ycombinator.com`. The facts in our explainers rest on
  search summaries until then.
- **X accounts** for the Scout, in `x_handles` of `launch.json`: five to ten that show how they make things.
- **Answers for the first day's mail**: the choices left to you are marked CHOOSE in
  [support.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-09-launch-lead/moody/sprint/work/09-launch-lead/support.md).

## Ready when you are

Nineteen posts, with their videos, covers, and words: the rows marked ready in the Editor's
[calendar.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-08-editor/moody/sprint/work/08-editor/calendar.md).
The cuts have their new endings now. Listen before you post: nobody here can hear. No post says that something is free.
