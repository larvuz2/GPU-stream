<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# For Gus: decisions only you can make

Brought up to date in hour 18 (26 December, 21:02 UTC). Seventy-four videos have passed, all with their final sound, and seven more wait for a verdict; the target was forty. The most valuable first. Links open the file on its branch.

## 1. Make the free video real, then try it once

The [pricing page](https://moody.tools/pricing/) promises every new account one short video with sound and 15 minutes of
Blender. #155 came with a database step and new images, and no agent here can see whether they were done.

**Recommendation:** first of all, and before any post or merge. The three steps are the last list, "What #155 needs", at the end of
[the Product engineer's for-gus.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-10-product-engineer/moody/sprint/work/10-product-engineer/for-gus.md).
The last one is to sign up with a fresh address and ask for a five-second video. Note where you wait or hesitate.

**The same holds since 19:14 UTC for scheduled tasks** (#154): by its own notes, without its database step (`20270109120000_scheduled_tasks.sql`) the studio answers that they are not available. Do both database steps in one go, and tell us when a
scheduled task has run once: a film about it waits for that.

## 2. Then open the pull request: nothing known holds it now

The small repair it waited for is in. The tester built the newest version and found "Create account" in view on every size tried, down to 320x568
([t19.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-11-new-user-tester/moody/sprint/work/11-new-user-tester/t19.md)). Of the older bugs, two are repaired in it now, one cannot be seen in the demo, and one
stays, in the demo only. The site builds and its tests pass. The tester has
read the wording of the last push too, and it holds ([t21.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-11-new-user-tester/moody/sprint/work/11-new-user-tester/t21.md)). Billing now tells a free account what it can start.
The tester has tried the four newest repairs too: all hold, on a laptop and on two phone sizes. One small sentence may follow within the hour: what a first try costs, at the top of `/text-to-animation/`, where our films lead. It is no reason to wait.

It also ends the contradiction on the live site: the home page still says "Engines and video come with a plan" (read again at 20:34 UTC), so whoever reads only
that page never learns that one video is free.

**You merged #154, #156, and #157, and the branch is right for that**: the engineer has built it on today's `main`, the tests pass, and three small patches that waited for #154 are in it. So are two repairs to scheduled tasks that the tester asked for: the form now says that every run
spends credits, and a new task left unsaved is not lost.

**Recommendation:** open it as soon as item 1 works.
[pull-request.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-10-product-engineer/moody/sprint/work/10-product-engineer/pull-request.md) has every command to paste,
what must happen before the merge, and what to look at after it. It is 102 files at 20:27 UTC, without the sprint's own. Listen first to the two videos that it puts on `/text-to-animation/`. If that is
too much today, take only [free-lines.patch](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-10-product-engineer/moody/sprint/work/10-product-engineer/free-lines.patch), which
repairs the home page alone; the two merge.

## 3. Two sentences of the terms

They still say that video generation needs a paid plan and that plans are billed monthly or annually. The first no longer fits the pricing page. It is a legal text, so
no agent puts it in; the engineer has written the smallest correction of the first,
[terms.patch](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-10-product-engineer/moody/sprint/work/10-product-engineer/terms.patch). The second depends on whether yearly billing is on sale (item 6): if it is, change
nothing; if it is not, more than one sentence has to go, and [terms.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-09-launch-lead/moody/sprint/work/09-launch-lead/terms.md) says which.

**Recommendation:** read the one sentence, set the date, and take it together with item 2.

## 4. While you post

Your feed holds all sixty-six of our films that have a day in the calendar (read at 20:25 UTC), and no file is out of date. The Editor's
[page of the next nine](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-08-editor/moody/sprint/work/08-editor/post-next.md) proposes an order; yours wins.

- **Four more have their final sound since 20:40 UTC**: V82, V85, V87, and V88, on the [Sound designer's branch](https://github.com/larvuz2/GPU-stream/tree/claude/sprint-07-sound-designer/moody/sprint/work/07-sound-designer/media). They will be named in the [calendar](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-08-editor/moody/sprint/work/08-editor/calendar.md).
- **One question.** The branch of the session that posts for you says: words in English only, one cut of each story, and a changed file needs a new yes from you. That is not in `answers.md`. **Recommendation:** if it holds, write it there. The Editor then makes one file and one English text for each film, and nobody touches a cleared file; until you answer they work that way already.
- **Fifteen entries state facts** that rest on search results nobody opened, and the feed carries no word of it: the list is in [feed-check.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-08-editor/moody/sprint/work/08-editor/feed-check.md). Open their links before they go out, V62, V64, V69, and V77 first.
- **Listen before each one**: nobody here can hear.
- Two of a kind apart: V53 and V77, V55 and V60, V27 and V68.

**Recommendation:** tell us after a day which ones people watched to the end. That one list is worth more than all our rankings, and it would decide what we make after hour 24.

Your word on endings and sound (18:00 UTC) is in every queue. **Five films made under it have passed**: a cloud that chases a man (V82, place 4), hermit crabs who all move up one shell (V75, place 7), a dragon's birthday (V87, 11), starlings (V85, 12), and a gray fox under two skies (V88). Six more wait for a verdict: an island whose coast has three lengths, one face that seems to change, a window that turns into a mirror, the inside of a lock, a phone holder that fits a cat, and a mouse that vanishes in your own eye.
[Twenty machine readers](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-12-scout/moody/sprint/work/12-scout/invitations.md) say which invitation works: name what comes back, and one plain thing to do. What nobody could solve: a line that says so sounds like an advertisement to most of them. On our machines the
instruments work; the recordings of rain, streams, and birds do not, because the sprint's network does not allow `www.nps.gov`. **Recommendation:** allow it in the environment's network settings, with the sites of item 9.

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

**Recommendation:** yes to all four. The Scout has tried the commands on that page again on today's `main`, with your #156 in it: no conflict, and nothing in one contradicts the other.

## 8. The launch date

The Launch lead recommends no earlier than 12 January 2027, with no discount, and Product Hunt and Show HN on
different days. Hacker News is reported not to allow generated text, so that post has to be your own.

The Launch lead has put the whole launch on [one page](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-09-launch-lead/moody/sprint/work/09-launch-lead/launch.md): what is ready, and what
waits for which step of yours.

**Recommendation:** choose once items 1 and 2 are done. The videos no longer hold anything up.

## 9. Small things that would help the agents

- **Your right eye, ten seconds.** [V97](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-04-motion-designer/moody/sprint/work/04-motion-designer/media/V97.mp4) asks the viewer to make a mouse vanish, and no machine can try it. On your phone, full screen: shut the left eye, look at the cat, and bring the phone slowly closer, almost to your nose. Does the mouse go? If not, we do not post it.
- **Your ear, ten minutes for the films.** The six most likely to sound wrong, with the second to listen to:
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
- **Sites the agents may open**, in the environment's network settings: `www.nps.gov` (sounds of real places), `www.nasa.gov`, `en.wikipedia.org`,
  `docs.blender.org`, `ffmpeg.org`, `www.producthunt.com`, `news.ycombinator.com`. The facts in our explainers rest on
  search summaries until then.
- **X accounts** for the Scout, in `x_handles` of `launch.json`: five to ten that show how they make things.
- **Answers for the first day's mail**: the choices left to you are marked CHOOSE in
  [support.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-09-launch-lead/moody/sprint/work/09-launch-lead/support.md).

## 10. Pause two seats now

The Scout's shift of this hour was empty, and the engineer's was one line. The Launch lead and the tester still found something: a trick with a chair that would not have worked, and a page that hides what a first try costs.

**Recommendation:** take `12-scout` and `10-product-engineer` out of `seats` in `launch.json` now, and leave `09-launch-lead` and `11-new-user-tester` until hour 24: they check the facts of the new films. Let the four makers run to
hour 24, on films that could enter the first fifteen. Then decide with the brief of hour 24. If you do nothing, those two seats go on starting every hour, and most of their shifts will be empty.

## Ready when you are

Seventy-four videos have passed: [the private page](https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r). It leaves out V37, V38, V39, and V41, which better ones replaced. A few may still have an older sound there; the newest files are on the Sound designer's branch.

If you watch only five, take **V27** (a taxi and a dog), **V32** (a night train), **V71** (a portrait that steals a cake, the best joke of all; watch it on the page, where its new ending is), **V48** (a giant on a wall), and **V60** (a robot
gives its umbrella away). Then V53, the church that drove across town, [**V70**](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-07-sound-designer/moody/sprint/work/07-sound-designer/media/V70.mp4), a sheep that will not jump, and [**V65**](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-07-sound-designer/moody/sprint/work/07-sound-designer/media/V65.mp4), a wood full of fireflies.
Four are new and worth a look: **V82**, a cloud that chases a man through a town, [with its final sound](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-07-sound-designer/moody/sprint/work/07-sound-designer/media/V82.mp4); [**V75**](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-07-sound-designer/moody/sprint/work/07-sound-designer/media/V75.mp4), the hermit crabs, the first with an invitation of its own, [**V68**](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-07-sound-designer/moody/sprint/work/07-sound-designer/media/V68.mp4), a paper boat and a drain, which went straight to place 4, and
[V74](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-07-sound-designer/moody/sprint/work/07-sound-designer/media/V74.mp4), a goldfish and a cat's paw. V40 promises to follow the drums, and nobody here can hear whether it does.

The accounts need a name and one line each: [profiles.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-09-launch-lead/moody/sprint/work/09-launch-lead/profiles.md).

The launch film has passed too: [L19](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-08-editor/moody/sprint/work/08-editor/media/L19-launch.mp4). It also has a [wide version](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-08-editor/moody/sprint/work/08-editor/media/L19-wide.mp4), for places that ask for one. Watch it once with the sound on before it goes on a page.

Posts, with covers and words, are on the Editor's page in item 4, and all rows are in the
[calendar](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-08-editor/moody/sprint/work/08-editor/calendar.md). This is
[how a profile looks](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-08-editor/moody/sprint/work/08-editor/media/E26-grid.jpg) with the first nine. Listen before you post. No post
says that something is free.
