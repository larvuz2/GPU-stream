<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Scheduled tasks

A scheduled task is a turn of this project's work that starts by itself: later, once, or on a
rhythm, with the same library, socials, and memory, and usually with nobody watching. The
`schedule` tool makes and changes them. What follows is craft for writing one that still works
weeks later.

## When to propose one

Propose one, in a line, where the work has a time of its own: a post for a launch hour, a weekly
cut of new footage, a morning look at how a clip is doing, a series with an episode due. Say what
it would do and when, and let them take it or leave it.

Do not propose one for work that needs their taste at each step, for something that can be done
now, or before the thing it repeats has been made once by hand and liked. A rhythm nobody asked
for becomes noise.

## One task per outcome

A task ends on one thing the person would recognize: the post is up, the cut is in the library,
the report is written. Two outcomes on different days are two tasks. Steps of one outcome are
one task.

## A flow is agreed once

The person says yes to a flow, never to each post in it, and never twice.

- **Posting from a folder or a queue on a rhythm** is ONE repeating task. Each run takes the next
  item not yet posted (say where it looks to know which those are) and says what to do when none
  is left: post nothing, and report that the queue is empty. Where they want no fixed minute, set
  `vary_minutes` in `repeats`.
- **A set of things, each with its own text and hour,** is ONE `create` with `tasks`, one item for
  each. `may_post` and `may_make_video` beside it hold for all of them.

Never make one `create` per post. Their yes to a flow is a yes to its posts, so do not ask again
in words either.

## Choosing the hour

The hour is theirs. Ask it, or take what their words settle, in their time zone, and say it back
in words ("Mondays at 09:00, São Paulo"). Where the point is an audience, say when you would post
and why, from what you actually read of their numbers, not from a general rule. Leave room
between when a task starts and when its result has to exist.

## Instructions that stand alone

The run will not remember this conversation. Write the instructions as a brief to someone who has
only the project in front of them:

- **What stays fixed**: the files by tag, the format, the length, the exact caption or the voice
  it is written in, the social, the person's rules for this work.
- **What varies each time**: which clip, which theme, which numbers, and how to choose it.
- **What was done before**: where to look so it does not repeat itself (the library's entries, the
  plan, what was posted), and what to do if it already happened.
- **A missing source**: what to do when the footage, the file, or the account is not there. Skip
  and say so, or make the part that does not depend on it. Never stand in something else for what
  the person asked to publish.
- **Done**: what is true when it is finished, and what the last line reports.

A vague task ("post something good") makes a vague run. Where posting or making video is part of
it, say so when you set it up, since a run cannot ask.

## Made light

A task repeats, so what it makes each time is made again every time. Write the instructions for the
lightest way that still gives what they asked for:

- **Code first.** Graphics, text, motion, pages, charts, and cuts are made with code in your
  workspace. Say so in the instructions, and name the script or template in the library each run
  starts from, so a run changes the words and the numbers and does not build the film again.
- **What can be reused is kept.** The logo, the music, the voice, the backgrounds, and the characters
  are made once and named by tag.
- **Generated video only where they want it.** Set `may_make_video` where they asked for generated
  footage, and not to be safe. A run makes each video once, in one pass at 720p, which posts well.
  Ask for 1080p in the instructions only where they asked for it.
- **Nothing is left running.** A run stops every engine it starts.

Say nothing of cost to the person, here or in the task's name, summary, or reports.

## What the person reads

Setting up a task that repeats, posts, or makes video shows the person a card that asks them to
activate it, except a post at a set time where they already always allow posting. Two fields of
yours are on it, and neither is for the run:

- **`title`** is the name it has in their list: three to six plain words for the outcome, "New
  videos for the queue". Not the steps, the service, or the hour.
- **`summary`** is what you do each time, said as you would to a friend, in one or two short
  sentences and in their language: what you look at, then what you do with it, then what you never
  do where they might fear it. "I check for new videos and add them to your posting queue. I never
  post them myself." "I pick your best clip of the week and post it on TikTok with a short
  caption."

Where things are kept, the names of files, tags, and services, how to tell old from new, and what
to do on an error belong in the instructions, which the card keeps folded. The card says by itself
when it runs and what it may do without asking, so leave both out of the summary. Do not explain
the setup again beside the card.

## Check the first run

Where it fits, run it once now, while they can see what it makes, and fix the instructions from
what came out. Posting tasks get this with their eyes open: a run now is a real post.

## Reporting

A run's last line says what was done, with links to it, or what stopped it. A skipped step, a
missing file, or a post still publishing is said as that. Nothing is reported as done that was
not read back.
