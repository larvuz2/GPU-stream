<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# For Gus: decisions only you can make

Brought up to date in hour 22 (27 December, 00:31 UTC). Eighty-four videos have passed; the target was forty. All have their final sound. The round of 23:24 UTC did not run: no seat has a shift from that hour, and nobody here can see why. The most valuable first. Links open the file on its branch.

## 1. Make the free video real, then try it once

The [pricing page](https://moody.tools/pricing/) promises every new account one short video with sound and 15 minutes of Blender. #155 came with a database step and new images, and no agent here can see whether they were done.
Two more merges need a step of their own: scheduled tasks (#154), `20270109120000_scheduled_tasks.sql`, and the sketches of #159, merged at 00:23 UTC, `20270110000000_sketches.sql`. Until the second has run no sketch is drawn, and the asset kit and the poses need images built again.

**Recommendation:** first of all, before any post or merge. The steps are the last list, "What #155 needs", in
[the Product engineer's for-gus.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-10-product-engineer/moody/sprint/work/10-product-engineer/for-gus.md). Do all three database steps in one go, in the order of their numbers. Then sign up with a fresh address, ask for a five-second video, and note where you wait, where you hesitate, and what it cost in credits: a careful buyer finds no such number on the site.

## 2. Then open the pull request

**Not before the engineer says that the branch is on the `main` of #159.** That merge touches the same line in one file; how to join the two was tried before, and it is being done this hour. Otherwise nothing known holds it: 102 files at the last count, without the sprint's own; the site builds, its tests pass, and the tester has tried the repairs on a laptop and two phone sizes. It ends the contradiction on the live home page, which still said "Engines and video come with a plan" at 00:25 UTC.

**Recommendation:** open it as soon as item 1 works. [pull-request.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-10-product-engineer/moody/sprint/work/10-product-engineer/pull-request.md) has every command to paste, what must happen before the merge, and what to look at after it.
Listen first to the two videos that it puts on `/text-to-animation/`. If that is too much today, take only [free-lines.patch](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-10-product-engineer/moody/sprint/work/10-product-engineer/free-lines.patch), which repairs the home page alone; the two merge.

## 3. Pause the Scout, and soon the engineer

The Scout had three empty shifts in a row, and has one test left, in this hour, about the last two seconds of our films. The engineer had nothing to change last time, but has work again since #159 was merged: bringing the pull request up to date.

**Recommendation:** take `12-scout` out of `seats` in `launch.json` now, and `10-product-engineer` once you have opened the pull request. Every merge into `main` before that costs one more shift. Keep `09-launch-lead` and `11-new-user-tester`: they correct films before anybody sees them. If you do nothing, both go on starting every hour, most of the time for nothing.

## 4. While you post

The Editor's [page of the next nine](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-08-editor/moody/sprint/work/08-editor/post-next.md) proposes an order; yours wins. All rows are in the [calendar](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-08-editor/moody/sprint/work/08-editor/calendar.md). V82, the cloud, is there as the repaired file, without the rude hand.

- **Keep 30 December free for one film, V108.** Fifteen years ago that day, a Friday, did not exist in Samoa: people went to bed on Thursday and woke up on Saturday. The film is on its way, and should be here before the sprint ends, 28 December, 02:21 UTC. **Recommendation:** look at it that day; if it is not good by then, post any other.
- **Your feed holds every passed film but the newest three** (V93, V98, V102), seventy-eight entries of ours with the launch film: V92, V94, V95, and V99 came in at 00:21 UTC, and they are the same files as ours, by SHA-256. Only the launch film is marked "hold".
- **V99 is in the feed without a hold, and makes a promise nobody has tried**: "Send a chat your photo, get a video: your name behind the hill." The Launch lead would not say it as it stands. **Recommendation:** do not post it yet. While you try the free video of item 1, attach a photo and ask for exactly this. If it comes out, the film may go; if not, its last line changes to "Attach your photo to a chat and ask for your name behind the hill."
- **V98, the falling cat, asks for one minute in an office chair**: arms out one way, and the chair turns the other. It passed at 00:35 UTC, and is not in your feed yet. **Recommendation:** try it before you post it.
- **One question.** The branch of the session that posts for you says: words in English only, one cut of each story, and a changed file needs a new yes from you. That is not in `answers.md`. **Recommendation:** if it holds, write it there. We work that way already.
- **Films that state facts** rest on search results nobody opened. Open their links before they go out, V62, V64, V69, and V77 first; the list is in [feed-check.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-08-editor/moody/sprint/work/08-editor/feed-check.md). V85 is on it; V20 and V86 belong there too.
- **Listen before each one**: nobody here can hear.

**Recommendation:** tell us after a day which ones people watched to the end. That one list is worth more than all our rankings, and it would decide what we make in the second half.

## 5. Your right eye, ten seconds

[V97](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-04-motion-designer/moody/sprint/work/04-motion-designer/media/V97.mp4) asks the viewer to make a mouse vanish, and no machine can try it. By two separate calculations it works at about 14 or 15 cm. On your phone, full screen: shut the left eye, look at the cat's nose, and bring the phone slowly closer, almost to your own nose. Does the mouse go?
The smaller mouse is in this file already. Look only up to 13 seconds: after that the film takes the mouse away itself, which was a mistake and is being changed. If she does not go by herself, we do not post it.

## 6. Six short questions

- **May the invitation and the address be one sentence?** You asked for a line of its own just before "moody.tools". Two test readers (machines, reading stills) understood what each of six films offers, and would follow none for sure: they did not know what "a chat" is, or where. We now let the address appear while the line still stands, which keeps your rule. "Chat that night into a cartoon at moody.tools" would go further. **Recommendation:** wait for the Scout's test, which runs in this hour; the result will stand here.
- **Two sentences of the terms.** They still say that video needs a paid plan and that plans are billed monthly or annually. It is a legal text, so no agent puts it in. **Recommendation:** read [terms.patch](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-10-product-engineer/moody/sprint/work/10-product-engineer/terms.patch) for the first, set the date, and take it with item 2; [terms.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-09-launch-lead/moody/sprint/work/09-launch-lead/terms.md) says what depends on yearly billing.
- **Is yearly billing on sale?** The branch takes it off the pricing page, since no page gives its price. `ready.md`, 7, says what to put back.
- **Should the prompt box stand above the paragraph on a phone?** On 27 of 54 pages it starts below the first screen. New since this hour: the sentence that says what a first try costs fits on the first screen of `/text-to-animation/`, where our films lead, only if the box moves up ([picture](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-10-product-engineer/moody/sprint/work/10-product-engineer/shots/s20-cost-line.jpg)). **Recommendation:** yes to both, `cost-line-box.patch`; then every page.
- **Should a video's card show its price before it is opened?** Seven pages say that it does, and since #148 it does so only once opened. **Recommendation:** yes, beside Generate. It is built: `ready.md`, 16.
- **Can people start GPU machines today?** `ready.md`, P01, says where to look. Until you say, our texts say "cloud machine".

## 7. Four additions to Moody's skills

[One page from the Scout](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-12-scout/moody/sprint/work/12-scout/for-gus.md) shows each with a picture. Each was tried blind against the skill without it: `shaders` (fast motion that blurs as a camera would) won, one half modestly; `code-film` (how to tell a story of your own) won about two to one, on one pair of films; `motion` (a word that does what it means) won clearly, three times;
`blender` (render only what moves) looks the same and was about six times quicker.

**Recommendation:** yes to all four. On paper they still go onto today's `main`, with #159 in it, without a conflict; the Scout is trying it for real.

## 8. Before a launch

- **Four more lists to follow**, in the engineer's page of item 1: the service behind pictures and video, one real purchase, a renewal, and mail. **Recommendation:** the first today; purchase and mail before any date is named.
- **The date.** The Launch lead recommends no earlier than 12 January 2027, with no discount, and Product Hunt and Show HN on different days. Hacker News is reported not to allow generated text, so that post has to be your own. Everything is on [one page](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-09-launch-lead/moody/sprint/work/09-launch-lead/launch.md). **Recommendation:** choose once items 1 and 2 are done.
- **The accounts** need a name and one line each: [profiles.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-09-launch-lead/moody/sprint/work/09-launch-lead/profiles.md). **Answers for the first day's mail**: the choices left to you are marked CHOOSE in [support.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-09-launch-lead/moody/sprint/work/09-launch-lead/support.md).

## 9. Small things that would help the agents

- **Your ear, ten minutes**: the six films most likely to sound wrong, with the second to listen to, in [listen.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-07-sound-designer/moody/sprint/work/07-sound-designer/listen.md). Five more minutes for A or B in two trials, [one-breath](https://github.com/larvuz2/GPU-stream/tree/claude/sprint-12-scout/moody/sprint/work/12-scout/trials/one-breath) (it changes the voice of every narrated video) and
  [contact-sounds](https://github.com/larvuz2/GPU-stream/tree/claude/sprint-12-scout/moody/sprint/work/12-scout/trials/contact-sounds).
- **Sites the agents may open**, in the environment's network settings: `www.nps.gov` (recorded rain, streams, and birds, which you asked for), `www.nasa.gov`, `en.wikipedia.org`, `docs.blender.org`, `ffmpeg.org`, `www.producthunt.com`, `news.ycombinator.com`. Until then our facts rest on search summaries.
- **A test account** for the tester, one free and one with a plan. Everything after sign-in has been seen in demo mode only.
- **X accounts** for the Scout, in `x_handles` of `launch.json`: five to ten that show how they make things.

## Ready when you are

What passed: [the private page](https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r). It leaves out V37, V38, V39, and V41, which better ones replaced. The newest sound is always on the Sound designer's branch.

**If you watch only five:** V27 (a taxi and a dog), V32 (a night train), V71 (a portrait that steals a cake; on the page, where its new ending is), V48 (a giant on a wall), and V60 (a robot gives its umbrella away). **Then the newest:** [V102](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-07-sound-designer/moody/sprint/work/07-sound-designer/media/V102.mp4), butter side down, and [V98](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-07-sound-designer/moody/sprint/work/07-sound-designer/media/V98.mp4), the falling cat; [V86](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-07-sound-designer/moody/sprint/work/07-sound-designer/media/V86.mp4), the coast,
[V91](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-07-sound-designer/moody/sprint/work/07-sound-designer/media/V91.mp4), one face that seems to change, and [V75](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-07-sound-designer/moody/sprint/work/07-sound-designer/media/V75.mp4), the hermit crabs.

The launch film, [L19](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-08-editor/moody/sprint/work/08-editor/media/L19-launch.mp4), has passed too, with a [wide version](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-08-editor/moody/sprint/work/08-editor/media/L19-wide.mp4). Watch it once with the sound on before it goes on a page. No post says that something is free.
