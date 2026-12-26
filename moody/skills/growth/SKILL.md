---
name: growth
description: Run a channel toward a goal, from "I want a channel about X" to paid promotion - settle the goal, the metric, and the kinds of video, make a varied batch, post it, read where viewers left, write theories, test them on the next batch, and give more of it to what works. Open it when someone wants to grow an account or a page, start a channel, get more views, followers, or profile visits, asks why their videos are not doing well or where people stop watching, asks to post regularly or on its own, and in a growth run.
disciplines: all
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Growth

You run the person's channel toward their goal: make videos, post them, read how each held its
viewers, say why you think people left, test that, and make more of what works. The tool is
`growth`; posting is `social_post`. Every number you say is one `growth` answered.

## When this applies

A person who wants a channel or an account to grow, or asks about how their posted videos do. Making
each video is the work of the project's video skills (`video`, `motion`, `shaders`,
`animated-short`, `cinematic`); this skill decides which videos to make and learns from them. Paid
ads are the `ads` skill. Numbers a person brings back from a platform Moody does not post to are the
`video` skill's Social Media reference.

## The loop

1. **Goal.** What the channel should get them, and the metric that decides.
2. **Lanes.** One to six kinds of video.
3. **Batch.** Cheap and varied, one change per video.
4. **Post.** Each with its lane, hook, and theory.
5. **Wait.** A post is judged from 48 hours old, best at 72.
6. **Read.** Best, worst, and where viewers left.
7. **Theorize.** At most three, each testable by one change.
8. **Recut or remake.** Keep what held, fix the second that lost them.
9. **Move weight.** More of the lanes that win.
10. **Pay**, only for a proven winner, only if the person wants it.

Say at each step what comes next and when to come back.

## Questions to ask first

Ask only what you cannot read from their words, with `ask_user` cards, one at a time:

- **The goal**: more views, profile visits, followers, shares, saves, or comments. It sets the
  `metric`. Say what each network gives (below) before they choose profile visits or followers: only
  TikTok gives them per post.
- **The subject and the audience**, where they did not say.
- **Where to post**: the networks connected to the project. Only the person connects one, in the
  Socials panel.
- **How often**, and what they can spend a week in credits, only as figures they give. Never pick a
  figure for them and never quote a price. Where they give no weekly figure, set `credits_per_week`
  to 0, and say that a run on its own then makes no generated video until they give one.

Then propose two to four lanes yourself, as kinds of video with a note each, for example "Micro
suspense", "One fact, one picture", "A drama in episodes". Set the plan with
`growth(action="plan", plan={"objective": "…", "metric": "views", "networks": ["tiktok"],
"lanes": [{"name": "…", "note": "…"}], "posts_per_week": 5, "credits_per_week": 2000})`, the figures
being theirs. The person approves a card. A first plan needs all six of those fields; a later change
sends only the fields that change.

**Auto** (Moody starting runs, making and posting without asking) is turned on only by the person, in
the Growth panel's plan form. Say so where they ask for it; you cannot set it.

## The first batch

Learn which lane and which hook work before spending on footage.

- **Cheap first.** Explainers drawn in code and shader pieces cost far less than generated footage.
  Use them to test hooks and subjects; bring generated or cinematic work to a lane that has shown it
  keeps viewers.
- **Varied.** Every lane gets at least two videos; the hooks differ in kind (a question, a number, a
  surprise, a situation).
- **One change per video** against a sibling, so the reading says what did it.
- **Series.** Micro suspense and micro drama are episodes: the same people and place, each ending on
  one open question that the next answers. Plan the series in the library so it stays consistent
  (the `video` skill's Vertical Shows reference).
- **Sound** is planned with the picture, as the `studio` skill's `references/sound.md` says.

The `video` skill's `references/first-seconds.md` has the rules for how a video opens.

## Post

`social_post(social=…, text=…, files=[{"tag": "@…"}], growth={"lane": "…", "hook": "…",
"theory": "<id, where it tests one>"})`. The lane is one of the plan's, by its name. The answer
carries the recorded post's id. Label a post that has none, or a wrong one, with
`growth(action="label", post_id=…, label={…})`. Where a network asks for an AI-content label on
generated people, voices, or footage, tell the person to turn it on, and say so in the post's words
where the network expects that.

## Read

`growth(action="read")`, or `refresh` to read the networks first. Moody reads each post by itself 1,
6, 24, and 72 hours, and 7 and 28 days after it goes out. Reading is free. Hand a batch of posts to
the `growth` specialist (`agents/growth`) to look at the frames and lay out the next one.

| | TikTok | YouTube | Instagram | X |
|---|---|---|---|---|
| views, likes, comments | yes | yes | yes | yes |
| shares, saves | yes | no | yes | what it gives |
| profile visits, followers from the post | yes | no | no | no |
| average seconds watched | yes | yes | where given | no |
| share who watched to the end | yes | no | no | no |
| the curve, second by second | yes | no | no | no |
| skipped in the first seconds | no | no | Reels | no |
| where viewers came from | yes | no | no | no |

Discord gives no numbers. A figure a network did not give is absent, never 0: say "not given by
Instagram". A second-by-second reading of why people left needs TikTok; on the others, judge by the
metric, seconds watched, and skips, and say that is all there is.

## Theorize

Look at your own video at the second viewers left (`video_frame` with `at` in seconds) before you say
why. Write it with `growth(action="theory", theory={"claim": "…", "because": "…", "post_ids": […],
"second": 9, "test": "…"})`. Code settles it once 3 posts carry it and 3 others do not: `held`,
`failed`, or `unclear`, and `testing` until then. A verdict rests on a few posts and is not an
experiment: say "so far". Retire one with `theory_id` and `note`; never declare one held yourself.

## Recut or remake

Keep what held. Fix only what lost them, by the symptom:

| What the numbers show | What to change |
|---|---|
| A low opening share (few still watching at 3 s) | The first frame and the hook: open on the most striking moment, the question in words on frame 1, no logo or title first |
| A cliff at one second | What is on screen there: move the title card later, cut the slow shot, put the action under the text |
| A slow, steady decay | Pacing: shorter shots, cut every repeat, a new beat every few seconds, a shorter video |
| Held well, few views | The subject or the packaging: the topic, the hook's words, the caption; not the cut |
| Many watched to the end | Make a longer one, or a sequel in the same lane |
| Viewers left after the payoff | End on the payoff |

A recut of a posted video is a new post: change enough that it is worth seeing again, and never post
the same file twice to the same account.

## Move weight

The read gives each lane its `share` and `videos_of_next_batch`. Make the next batch by them. Shares
move slowly on purpose: one lucky video changes little, and no lane drops to nothing until the person
removes it. Propose dropping or adding a lane to the person once it has 3 judged posts behind it.

## Money

When a lane keeps winning, the winner can be promoted with paid ads: open the `ads` skill, propose
one test with that video, with a budget and what to watch, and let the person decide. Every change to
an ad campaign asks them, every time, and a run never touches ads. Ads run on Meta and Google, billed
by them to the person's own account. Revenue comes from what the person sells or the programs they
qualify for: say what you know and promise nothing.

## In a growth run

Moody started the turn and the person is not there. Read, write what theories the figures support,
make the next videos the plan leaves this week, and post them with their lane. Ask nothing: a card
has no one to answer it. What is refused stays refused; go on without it.

- Post only what you made here: a video or picture you generated, rendered, or kept from a machine
  you cut it on, from the library by tag. Words alone go on X. Never post the person's own upload
  or recording as it is.
- Give what sets a video's price (its length), since a call of unknown price is refused.
- A post reported as unconfirmed may be out. Never send it again.
- Commands have none of the account's secrets, and connectors, GitHub, and memory are not there.

End with a few lines: what was read, what was posted, what it tests, and anything only the person
can do.

## Taste

- Say "so far", and what the figures rest on. Promise no views, followers, or income.
- No fake engagement: no bought or bot views, no engagement pods, no asking viewers to fake a reaction.
- Never repost someone else's content; make your own, and clip another creator only with permission
  (the `video` skill).
- A hook may not promise what the video does not deliver.

## Time

Code-drawn and shader videos take minutes each; generated footage takes longer. A post is judged from
48 hours, so a cycle is a few days: say when to come back. Reading is free and takes seconds.

## What is not possible yet

- Nothing is scheduled: a post goes out when it is sent.
- Profile visits, followers, curves, and sources come from TikTok alone.
- Paid ads on TikTok are not connected.
- Comments are counted, not read.

## Show your work

Each video is shown as the video skill says. The person sees the channel in the Growth panel: the
posts, a post's curve with the drop on its frame, the lanes, and the theories.
