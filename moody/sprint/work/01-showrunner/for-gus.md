<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# For Gus: decisions only you can make

Brought up to date at hour 11 (26 December, 13:30 UTC). Forty-two videos have passed; the target was forty. The most valuable first. Links open the file on its branch.

## 1. Make the free video real, then try it once

The [pricing page](https://moody.tools/pricing/) promises every new account one short video with sound and 15 minutes of
Blender. #155 came with a database step and new images, and no agent here can see whether they were done.

**Recommendation:** first of all, and before any post or merge. The three steps are the last list, "What #155 needs", at the end of
[the Product engineer's for-gus.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-10-product-engineer/moody/sprint/work/10-product-engineer/for-gus.md).
The last one is to sign up with a fresh address and ask for a five-second video. Note where you wait or hesitate.

## 2. Then open the pull request, once one small repair is in it

The tester built the whole branch and tried all sixteen bugs known then: twelve are gone, two more go with a small patch that waits for #154, one cannot be seen in the demo, and one stays, in the demo only
([the table](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-11-new-user-tester/moody/sprint/work/11-new-user-tester/t13.md)). The site builds
and its tests pass.

**New since the last version of this page:** on the smallest phones (375x548, 320x568) the branch pushes "Create account" below the edge of the sign-up dialog, and the live site does not
([bug 20](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-11-new-user-tester/moody/sprint/work/11-new-user-tester/bugs.md)). A shorter line cures it; the engineer has it as the first card.

It also ends the contradiction on the live site: the home page still says "Engines and video come with a plan" (read again at 13:26 UTC), so whoever reads only
that page never learns that one video is free.

**Recommendation:** open it as soon as step 1 works and the engineer's handoff calls bug 20 done.
[pull-request.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-10-product-engineer/moody/sprint/work/10-product-engineer/pull-request.md) has every command to paste,
what must happen before the merge, and what to look at after it. It is 82 files, without the sprint's own, and a few lines more after
this hour. Listen first to the two videos that it puts on `/text-to-animation/`. If that is
too much today, take only [free-lines.patch](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-10-product-engineer/moody/sprint/work/10-product-engineer/free-lines.patch), which
repairs the home page alone; the two merge.

## 3. Two sentences of the terms

They still say that video generation needs a paid plan and that plans are billed monthly or annually. The first no longer fits the pricing page. It is a legal text, so
no agent puts it in; the engineer has written the smallest correction of the first,
[terms.patch](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-10-product-engineer/moody/sprint/work/10-product-engineer/terms.patch). The second depends on whether yearly billing is on sale (item 6): if it is, change
nothing; if it is not, more than one sentence has to go, and [terms.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-09-launch-lead/moody/sprint/work/09-launch-lead/terms.md) says which.

**Recommendation:** read the one sentence, set the date, and take it together with item 2.

## 4. The look of the first four videos

They have passed: [briefs/hour-4.md](briefs/hour-4.md). Until you answer, all four go on. We stopped one style ourselves,
chart stories: the only one took three tries and is still the plainest. The whole picture at hour 6 is in [briefs/hour-6.md](briefs/hour-6.md).

**Recommendation:** answer each with keep, change, or stop this style. Listen too: no agent here can hear, only
measure.

## 5. Four more lists to follow before a launch

In the same [for-gus.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-10-product-engineer/moody/sprint/work/10-product-engineer/for-gus.md):
the service behind pictures and video, one real purchase, a renewal, and mail. No agent can do or check any of them.

**Recommendation:** the first list today; purchase and mail before any launch date is named.

## 6. Four short questions

- **Should a video's card show its price before it is opened?** Seven pages say that the card shows it, and since #148
  it does so only once opened. **Recommendation:** yes, beside Generate. It is built: `ready.md`, 16.
- **Should the prompt box stand above the paragraph on a phone?** By the engineer's count, on 27 of 54 pages it
  starts below the first screen. One page is
  built the other way, with a picture: `ready.md`, "P31". **Recommendation:** yes, on every page.
- **Is yearly billing on sale?** The branch takes it off the pricing page, since no page gives its price. `ready.md`,
  7, says what to put back.
- **Can people start GPU machines today?** `ready.md`, P01, says where to look. Until you say, our texts say "cloud
  machine".

## 7. Four additions to Moody's skills

[One page from the Scout](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-12-scout/moody/sprint/work/12-scout/for-gus.md) shows
each with a picture. Each was tried blind against the skill without it:

- `shaders`: fast motion that blurs as a camera would, and loops without a visible join. It won, one half modestly.
- `code-film`: how to tell a story of your own. It won about two to one, on one pair of films.
- `blender`: a still camera renders only what moves. No visible difference, and about six times quicker in the trial.
- `motion`, new: a word that does what it means. It won clearly, three times, the last with the effect that had been changed. With it comes a small rule, to draw a mark for a
  count or a comparison, which won three pairs of three.

**Recommendation:** yes to all four. The commands on that page are new, and the warning that stood here is gone: the Scout tried them before and after
the pull request of item 2, in fresh clones, and they undo nothing of it. Use these, not the ones of this morning.

## 8. The launch date

The Launch lead recommends no earlier than 12 January 2027, with no discount, and Product Hunt and Show HN on
different days. Hacker News is reported not to allow generated text, so that post has to be your own.

The Launch lead has put the whole launch on [one page](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-09-launch-lead/moody/sprint/work/09-launch-lead/launch.md): what is ready, and what
waits for which step of yours.

**Recommendation:** choose once items 1 and 2 are done. The videos no longer hold anything up.

## 9. #154 needs one more look before it is merged

Scheduled tasks and #155 each bring a database file with the same number, `20270109000000`. The README has you run
them by hand in the order of their names, which leaves their order unclear; a tool that goes by the number would take them for
one. Neither has changed since. I read the names only and ran neither. #154 also conflicts with
`main` in four files.

**Recommendation:** ask the session that owns #154 to give its file the next number when it brings `main` in.

## 10. Small things that would help the agents

- **Your ear, ten minutes for the films.** The five most likely to sound wrong, with the second to listen to:
  [listen.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-07-sound-designer/moody/sprint/work/07-sound-designer/listen.md).
- **Your ear, five more for two trials.** Which of A and B sounds better:
  [one-breath](https://github.com/larvuz2/GPU-stream/tree/claude/sprint-12-scout/moody/sprint/work/12-scout/trials/one-breath),
  three pairs of voices, and
  [contact-sounds](https://github.com/larvuz2/GPU-stream/tree/claude/sprint-12-scout/moody/sprint/work/12-scout/trials/contact-sounds),
  one pair of marbles. The first changes the voice of every narrated video.
- **A test account** for the tester, one free and one with a plan. Everything after sign-in has been seen in demo mode
  only.
- **One number**: what a ten-second draft cost in credits, from a real account. A careful buyer finds it nowhere on the site
  ([ten questions](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-11-new-user-tester/moody/sprint/work/11-new-user-tester/t15.md)). You will see it when you do item 1.
- **Sites the agents may open**, in the environment's network settings: `www.nasa.gov`, `en.wikipedia.org`,
  `docs.blender.org`, `ffmpeg.org`, `www.producthunt.com`, `news.ycombinator.com`. The facts in our explainers rest on
  search summaries until then.
- **X accounts** for the Scout, in `x_handles` of `launch.json`: five to ten that show how they make things.
- **Answers for the first day's mail**: the choices left to you are marked CHOOSE in
  [support.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-09-launch-lead/moody/sprint/work/09-launch-lead/support.md).

## 11. How the sprint goes on from here

The target of forty was reached at hour 11 of 48, and forty-two videos are two weeks of three posts a day. More of the same is worth less every hour. What
is missing is yours: listening, items 1 and 2, and the first post. The Product engineer, the Launch lead, and the Scout have small work left, and then only what an answer of yours releases.

**Recommendation:** if items 1 and 2 are still open at hour 14, take `09-launch-lead`, `10-product-engineer`, and `12-scout` out of `seats` in `launch.json` until they are answered. Let the four makers run to hour 24, on small stories only: that is
what the ranking says is strongest. Then decide with the brief of hour 24.

## Ready when you are

Forty-two videos have passed, and all have their final sound: [the private page](https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r). If you
watch only five, take V27, V32, V48, V55, and V30: the [first five of the new ranking](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-02-gatekeeper/moody/sprint/work/02-gatekeeper/verdicts/ranking-2.md). Then V40, which promises to follow the drums: nobody here can hear whether it does. Posts, with
covers and words, are the rows marked ready in the Editor's
[calendar.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-08-editor/moody/sprint/work/08-editor/calendar.md), which is being put in the order of that ranking; this is
[how a profile looks](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-08-editor/moody/sprint/work/08-editor/media/E26-grid.jpg) with the first nine. Listen before you post. No post
says that something is free.

Do not use the film for the top of a launch page yet: its three small repairs were made at 13:28 UTC, and the Gatekeeper has not judged them.
