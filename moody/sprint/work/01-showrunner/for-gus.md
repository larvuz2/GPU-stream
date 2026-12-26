<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# For Gus: decisions only you can make

Brought up to date at hour 12 (26 December, 14:30 UTC). Forty-seven videos have passed; the target was forty. The most valuable first. Links open the file on its branch.

## 1. Make the free video real, then try it once

The [pricing page](https://moody.tools/pricing/) promises every new account one short video with sound and 15 minutes of
Blender. #155 came with a database step and new images, and no agent here can see whether they were done.

**Recommendation:** first of all, and before any post or merge. The three steps are the last list, "What #155 needs", at the end of
[the Product engineer's for-gus.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-10-product-engineer/moody/sprint/work/10-product-engineer/for-gus.md).
The last one is to sign up with a fresh address and ask for a five-second video. Note where you wait or hesitate.

## 2. Then open the pull request: nothing known holds it now

The small repair it waited for is in. The tester built the newest version and found "Create account" in view on every size tried, down to 320x568
([t19.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-11-new-user-tester/moody/sprint/work/11-new-user-tester/t19.md)). Of the older bugs, two go with a small patch that waits for #154, one cannot be seen in the demo, and one
stays, in the demo only. The site builds and its tests pass. Not looked at by a second pair of eyes: the wording of the last push, which the tester reads this hour.

It also ends the contradiction on the live site: the home page still says "Engines and video come with a plan" (read again at 14:26 UTC), so whoever reads only
that page never learns that one video is free.

**Recommendation:** open it as soon as item 1 works.
[pull-request.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-10-product-engineer/moody/sprint/work/10-product-engineer/pull-request.md) has every command to paste,
what must happen before the merge, and what to look at after it. It is 84 files, without the sprint's own. Listen first to the two videos that it puts on `/text-to-animation/`. If that is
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

## 11. Pause two seats now, and two more soon

The Product engineer and the Launch lead both write in their handoffs that a further shift is not worth running until something of yours moves. They are right: each has one small card left this
hour. The tester and the Scout have two or three cards, then the same.

**Recommendation:** take `09-launch-lead` and `10-product-engineer` out of `seats` in `launch.json` after this hour, and `11-new-user-tester` and `12-scout` after 17:00 UTC, unless items 1 or 2 have moved. Let the four makers run to
hour 24, on films that could enter the first fifteen. Then decide with the brief of hour 24. If you do nothing, those four seats go on starting every hour, and most of their shifts will be empty.

## Ready when you are

Forty-seven videos have passed: [the private page](https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r). V56 and the new ending of V46 have their final sound, which the page does not have yet.

If you watch only five, take **V60** (a robot gives its umbrella away), **V27**, **V32**, **V48**, and **V53** (a church drives across town). Then V40, which promises to follow the drums: nobody here can hear whether it does.
**V66**, a shy ghost in an elevator, has no verdict yet, but from eighteen frames it is my favorite of the new ones: [V66](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-05-film-maker/moody/sprint/work/05-film-maker/media/V66.mp4), its sound
still a draft.

The launch film has passed too: [L19](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-08-editor/moody/sprint/work/08-editor/media/L19-launch.mp4). Watch it once with the sound on before it goes on a page.

Posts, with covers and words, are the rows marked ready in the Editor's
[calendar.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-08-editor/moody/sprint/work/08-editor/calendar.md). Its first five days are being put in a new order this hour: two agents who scrolled past stills left the quiet
stories early and stayed for the odd facts, so V53 goes first. This is
[how a profile looks](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-08-editor/moody/sprint/work/08-editor/media/E26-grid.jpg) with the first nine. Listen before you post. No post
says that something is free.
