<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# For Gus: decisions only you can make

Brought up to date in hour 39 (27 December, 17:27 UTC). A hundred and fifty-one videos have passed; the target was forty. All but the newest have their final sound. The sprint ends at 02:21 UTC on 28 December. The most valuable decision comes first. Links open the file on its branch.

## 1. Make the free video real, then try it once

The [pricing page](https://moody.tools/pricing/) promises every new account one short video with sound and 15 minutes of Blender. No agent here can see whether what that needs was done. (#161 speaks of a real approval card for a scheduled task, so the step for #154 may be behind you.) Three merges left a database step of their own: #155, scheduled tasks (#154, `20270109120000_scheduled_tasks.sql`), and sketches (#159, `20270110000000_sketches.sql`). #155 and #159 also need images built again.

**Recommendation:** before any post or merge, do all three database steps in the order of their numbers. All steps are list 5 of [the Product engineer's page](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-10-product-engineer/moody/sprint/work/10-product-engineer/for-gus.md). Then sign up with a fresh address, ask for a five-second video, and note where you wait, where you hesitate, and what it cost in credits.

## 2. Then open the pull request

Nothing known holds it: 102 files, tried on today's `main` with #160 in it, without the sprint's own. It ends a contradiction on the live home page, which still said "Engines and video come with a plan" at 17:26 UTC.

**New: #161 is open** (the card and the panel of scheduled tasks, from another session). It changes nine files that ours changes too. I merged the two branches as a trial, and git met no conflict; no test was run on the result. **Recommendation:** either order works; whichever comes second has its tests run again first.

**Recommendation:** open it as soon as item 1 works. [pull-request.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-10-product-engineer/moody/sprint/work/10-product-engineer/pull-request.md) has every command. Listen first to the two videos that it puts on `/text-to-animation/`. If that is too much today, take only [free-lines.patch](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-10-product-engineer/moody/sprint/work/10-product-engineer/free-lines.patch), which repairs the home page alone.

**One more reason:** four test readers, all machines, looked at the first screen of the home page, two of them with a small patch. Each expected two or three tries, and a free account has one video. The branch says "one short video" on the home page and before the sign-up. That patch, which stood here (`film-visitors.patch`) made no difference to them, so I no longer recommend it.

## 3. Ten films need a person for one minute

| Film | Try this | If it fails |
| --- | --- | --- |
| **V99**, a name behind the hill (in your feed) | With item 1, attach a photo and ask for exactly that | Do not post it until its last line is changed; tell us |
| **V98**, the falling cat (in your feed) | In an office chair: arms out one way, and the chair turns the other | Do not post it, and tell us |
| **V97**, the mouse that vanishes (in your feed) | On your phone, full screen: shut the left eye, look at the cat's nose, and bring the phone closer, to about 14 cm | Do not post it, and tell us |
| **V117**, the mirror (in your feed) | Write a word on a clear freezer bag, and hold it up to a real mirror: it should read right | Do not post it, and tell us |
| **V109**, the fingertip in a soup spoon (in your feed) | Hold a fingertip close inside a real, shiny spoon: it should stand upright there | Do not post it, and tell us |
| **V124**, the two notepads (in your feed since 11:20 UTC) | Lay the pages of two notepads over each other one by one, then pull the backs apart: they should hold | Do not post it, and tell us |
| **V125**, the rubber band (in your feed since 10:20 UTC) | Stretch a wide band quickly and touch it to your lip: warm. Hold it, let it go slack, and touch again: cool | Do not post it, and tell us |
| **V154**, a sea made of two combs (in your feed since 15:20 UTC) | Two combs with long teeth, a little crossed, before one small, bare lamp in a dark room: soft bands should slide on the wall | Do not post it, and tell us |
| **V145**, the two eggs (in your feed since 16:20 UTC) | On a plate with a rim, spin a raw egg and a cooled, hard-boiled one. Stop each with a finger, and lift it at once: the raw one should start again by itself. Wash your hands | Do not post it, and tell us |
| **V156**, a bird with two owners (in your feed since 17:20 UTC, and its text there says "Try it") | Two people, one hand each, both palms toward their owner, wrists crossed, thumbs hooked, before a lamp: one bird on the wall | Post it as a story, and take "Try it" out of its text |

## 4. While you post

- **Keep 30 December free for one film, V108.** Fifteen years ago that day, a Friday, did not exist in Samoa. It is in your feed, with a cover and a text: [the file](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-07-sound-designer/moody/sprint/work/07-sound-designer/media/V108.mp4). **Recommendation:** open the two pages named at the end of [its verdict](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-02-gatekeeper/moody/sprint/work/02-gatekeeper/verdicts/V108.md) first, one for 1892 and one for 2011; search summaries agree with the film, and do not tell the great-great-grandmother in it as history: she is invented.
- **V90, the alarm clock, is best on a Sunday**, since its last joke is that it is Sunday. The calendar has it on 3 January.
- **Films that state facts** rest on search results nobody opened. Open their links before they go out, V53 and V51 first, since they stand on day 1; the list is in [feed-check.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-08-editor/moody/sprint/work/08-editor/feed-check.md).
- **Listen before each one**: nobody here can hear. V153, the thing in the wall, most of all, and it came into your feed at 15:20 UTC without a hold: is it one and the same song, first as a groan and then as a small voice?
- **V131, the dark photo** (in your feed since 10:20 UTC): its caption says that such a photo is "often not empty", which is a little more than we know. **Recommendation:** post it as it is, and write "can hide more than you think" beside it, never that every dark photo can be saved.
- **V123, the wrinkled fingers: post it under its text's title**, "It is your nerves that wrinkle your fingers". Its name in the feed still says "on purpose", and why fingers wrinkle is disputed.
- [The next nine](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-08-editor/moody/sprint/work/08-editor/post-next.md) are a proposal, and yours wins; every row is in the [calendar](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-08-editor/moody/sprint/work/08-editor/calendar.md).
- **Write the invitation beside the film in plain words, and say what moody.tools is.** None of the last eight test readers could; three guessed a mood tracker. In an earlier test, four readers, all machines, called the last lines of four new films unclear or gibberish: "Chat its wait into a cartoon". **Recommendation:** in your own post say "describe it in a chat", and pin one post that says in a sentence what Moody is. The films stay as they are, and new ones get a plainer line.
- **The invitation reads as an advertisement.** In the last hour all sixteen readings of new films (machines, from stills without sound) called it an ad, or bolted on, and many would leave there. It is your rule, so every film keeps it. **Recommendation:** leave it until you have real numbers; if people leave in the last five seconds, ask us for the same film with "moody.tools" alone, and post the two on different days.
- **One question.** The branch of the session that posts for you says: English only, one cut of each story, and a changed file needs a new yes from you. **Recommendation:** if that holds, write it into `answers.md`. We work that way already.

**Recommendation:** tell us after a day which films people watched to the end. That one list is worth more than all our rankings, and it decides what we make next.

## 5. Pause one seat

The Product engineer has nothing to do until the pull request is open or `main` moves. Its shifts end within minutes, so this saves little.

**Recommendation:** take `10-product-engineer` out of `seats` in `launch.json`, and put it back when you open the pull request. Leave the Scout running: the makers begin films until 22:21 UTC, and need its stories. If you would rather use it for posts: five to ten X accounts in `x_handles`. Keep the New-user tester: this morning its readers found that nobody understood the haze in V126, which all of us had missed. A test account, one free and one with a plan, would give that seat a real day's work.

## 6. Yes or no to four additions to Moody's skills

[One page from the Scout](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-12-scout/moody/sprint/work/12-scout/for-gus.md) shows each with a picture. Each was tried blind against the skill without it: `shaders` (fast motion that blurs as a camera would) won, one half modestly; `code-film` (how to tell a story of your own) won about two to one, on one pair of films; `motion` (a word that does what it means) won clearly, three times; `blender` (render only what moves) looks the same and was about six times quicker.

**Recommendation:** yes to all four. They go onto today's `main`, with #160 in it, without a conflict, and all 3,973 tests of the control plane pass with them.

## 7. Five short questions

- **Two sentences of the terms** still say that video needs a paid plan and that plans are billed monthly or annually. **Recommendation:** read [terms.patch](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-10-product-engineer/moody/sprint/work/10-product-engineer/terms.patch), set the date, and take it with item 2; [terms.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-09-launch-lead/moody/sprint/work/09-launch-lead/terms.md) says what depends on yearly billing.
- **Is yearly billing on sale?** The branch takes it off the pricing page, since no page gives its price. `ready.md`, 7, says what to put back.
- **Should the prompt box stand above the paragraph on a phone?** On 27 of 54 pages it starts below the first screen ([picture](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-10-product-engineer/moody/sprint/work/10-product-engineer/shots/s20-cost-line.jpg)). **Recommendation:** yes, `cost-line-box.patch` first; then every page.
- **Should a video's card show its price before it is opened?** Seven pages say that it does. **Recommendation:** yes, beside Generate. It is built: `ready.md`, 16.
- **Can people start GPU machines today?** `ready.md`, P01, says where to look. Until you say, our texts say "cloud machine".

## 8. Before a launch

- **Four lists to follow**, in the engineer's page of item 1: the service behind pictures and video, one real purchase, a renewal, and mail. **Recommendation:** the first today; purchase and mail before any date is named.
- **The date.** The Launch lead recommends no earlier than 12 January 2027, with no discount, and Product Hunt and Show HN on different days. Hacker News is reported not to allow generated text, so that post has to be your own. Everything is on [one page](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-09-launch-lead/moody/sprint/work/09-launch-lead/launch.md). **Recommendation:** choose once items 1 and 2 are done.
- **The accounts** need a name and one line each: [profiles.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-09-launch-lead/moody/sprint/work/09-launch-lead/profiles.md). **The first day's mail**: what is left to you is marked CHOOSE in [support.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-09-launch-lead/moody/sprint/work/09-launch-lead/support.md).

## 9. Small things that would help

- **Your ear, ten minutes**: the six films most likely to sound wrong, with the second to listen to, in [listen.md](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-07-sound-designer/moody/sprint/work/07-sound-designer/listen.md). Five more for A or B in two trials: [one-breath](https://github.com/larvuz2/GPU-stream/tree/claude/sprint-12-scout/moody/sprint/work/12-scout/trials/one-breath), which would change the voice of every narrated video, and [contact-sounds](https://github.com/larvuz2/GPU-stream/tree/claude/sprint-12-scout/moody/sprint/work/12-scout/trials/contact-sounds).
- **Sites the agents may open**, in the environment's network settings: `www.nps.gov` (recorded rain, streams, and birds, which you asked for), `www.nasa.gov`, `en.wikipedia.org`, `docs.blender.org`, `ffmpeg.org`, `www.producthunt.com`, `news.ycombinator.com`. Until then our facts rest on search summaries.

## Ready when you are

What passed: [the private page](https://claude.ai/artifact/BjLncPHfeR6R3idTmn4x5r). It leaves out V37, V38, V39, and V41, which better ones replaced. The newest sound is always on the Sound designer's branch. Your feed holds 144 films of the sprint, the launch film among them, at 17:21 UTC.

**Passed, and not yet in your feed:** four, all new in this last hour, and all but V164 final. Their covers and texts are being made now.

- [V163](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-07-sound-designer/moody/sprint/work/07-sound-designer/media/V163.mp4), a stern woman in a round hall, and a wall that carries a whisper: place 9. Just before the answer, at about 20 s, it is fully silent for a second and a half. That is meant: does it feel like held breath, or like a fault?
- [V161](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-07-sound-designer/moody/sprint/work/07-sound-designer/media/V161.mp4), a monster's footprints that get smaller with every step: place 12.
- [V159](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-07-sound-designer/moody/sprint/work/07-sound-designer/media/V159.mp4), a round one and a square one, and the five who stand between them: fourth among the demos.
- **V164**, a sailor who cooks for two, 2,700 kilometers from land, and whose nearest neighbor may be passing overhead: first in line behind the fifteen. Its final sound is still to come.

**The best fifteen, in the Gatekeeper's order:** V27, V32, V71, V82, V68, V126, V133, V156, V163, V153, V114, V161, V157, V149, V160. The reasons are at the end of [the ranking](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-02-gatekeeper/moody/sprint/work/02-gatekeeper/verdicts/ranking-2.md). **The best demos:** V153, V104, V158, V159, V152, and V131.

**If you watch only five:** V27 (a taxi and a dog), V32 (a night train), V71 (a portrait that steals a cake; on the page, where its new ending is), [V133](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-07-sound-designer/moody/sprint/work/07-sound-designer/media/V133.mp4) (a girl who pulls the plug out of the sea), and V156 (the bird).

**New in your feed since 17:20 UTC:** [V156](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-07-sound-designer/moody/sprint/work/07-sound-designer/media/V156.mp4), a girl with one arm in plaster and a cross old man, who make one shadow bird together, which the Gatekeeper calls the most moving film of the sprint; [V157](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-07-sound-designer/moody/sprint/work/07-sound-designer/media/V157.mp4), a cross man under too many balloons, who can only come down by giving them away; [V160](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-07-sound-designer/moody/sprint/work/07-sound-designer/media/V160.mp4), a girl who cannot carry a cake across a desert and a sea, and so folds the map; and [V144](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-07-sound-designer/moody/sprint/work/07-sound-designer/media/V144.mp4), a sculptor whose missing button spoils every statue he makes.

The launch film, [L19](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-08-editor/moody/sprint/work/08-editor/media/L19-launch.mp4), has passed too, with a [wide version](https://github.com/larvuz2/GPU-stream/blob/claude/sprint-08-editor/moody/sprint/work/08-editor/media/L19-wide.mp4). Watch it once with the sound on before it goes on a page. No post says that something is free.
