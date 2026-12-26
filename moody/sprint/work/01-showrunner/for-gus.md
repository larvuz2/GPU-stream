<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# For Gus: decisions only you can make

Brought up to date at hour 10 (26 December, 12:35 UTC). The most valuable first. Links open the file on its branch.

## 1. Make the free video real, then try it once

The [pricing page](https://moody.tools/pricing/) promises every new account one short video with sound and 15 minutes of
Blender. #155 came with a database step and new images, and no agent here can see whether they were done.

**Recommendation:** first of all, and before any post or merge. The three steps are the last list, "What #155 needs", at the end of
[the Product engineer's for-gus.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-10-product-engineer/moody/sprint/work/10-product-engineer/for-gus.md).
The last one is to sign up with a fresh address and ask for a five-second video. Note where you wait or hesitate.

## 2. Then open the pull request: the last look found nothing against it

The tester built exactly the tree of the pull request and tried all sixteen known bugs on it: twelve are gone, two more go with a
small patch that waits for #154, one cannot be seen in the demo, and one stays, in the demo only
([the table](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-11-new-user-tester/moody/sprint/work/11-new-user-tester/t13.md)). The site builds
and its tests pass. Four tests of the control plane failed there, as they do on `main`: the engineer found that the README's test command leaves out one package, and that nothing in the code is wrong.

It also ends the contradiction on the live site: the home page still says "Engines and video come with a plan" (read again at about 12:27 UTC), so whoever reads only
that page never learns that one video is free.

**Recommendation:** open it as soon as step 1 works.
[pull-request.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-10-product-engineer/moody/sprint/work/10-product-engineer/pull-request.md) has every command to paste,
what must happen before the merge, and what to look at after it. It is 81 files, without the sprint's own, and a few more once the engineer has put a film beside the prompt box of two pages: seven of the first
ten posts lead to a page without a picture. Do not wait for that. Listen first to the two videos that it puts on `/text-to-animation/`. If that is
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
- `motion`, new: a word that does what it means. It won clearly, twice; one effect was changed since, and that version is not judged yet. With it comes a small rule, to draw a mark for a
  count or a comparison, which won three pairs of three.

**Recommendation:** yes to the first three now, the fourth when its last pair is judged. The commands on that page are new, and the warning that stood here is gone: the Scout tried them before and after
the pull request of item 2, in fresh clones, and they undo nothing of it. Use these, not the ones of this morning.

## 8. The launch date

The Launch lead recommends no earlier than 12 January 2027, with no discount, and Product Hunt and Show HN on
different days. Hacker News is reported not to allow generated text, so that post has to be your own.

**Recommendation:** choose after hour 24, when we know what passed.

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

## 11. Three seats that mostly wait for you

The Product engineer, the Launch lead, and the Scout each have work for one or two more shifts, and then only what an answer of yours releases. The makers, the Gatekeeper, the
Sound designer, and the Editor do not depend on you.

**Recommendation:** keep all twelve until hour 12. If items 1 and 2 are still open then, take these three out of `seats` in `launch.json` until they are answered. An empty shift costs little, but not nothing.

## Ready when you are

Thirty-nine videos have passed, and all have their final sound: [the private page](https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r), where five still play a draft (V24, V49, V51, V54, V55). If you
watch only five, take V27, V48, V29, V55, and V49. Then V40, which promises to follow the drums: nobody here can hear whether it does. Posts, with
covers and words, are the rows marked ready in the Editor's
[calendar.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-08-editor/moody/sprint/work/08-editor/calendar.md); this is
[how a profile looks](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-08-editor/moody/sprint/work/08-editor/media/E26-grid.jpg) with the first nine. Listen before you post. No post
says that something is free.

Do not use the film for the top of a launch page yet. It has been cut again and now says in its first seconds what Moody is; the Gatekeeper has not judged that version.
