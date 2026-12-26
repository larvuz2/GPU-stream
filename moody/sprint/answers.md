<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Gus's answers

Every shift reads this first, on `origin/claude/epic-wozniak-o4tvfa`. It wins over a brief, a queue, or a handoff.

- **The invented numbers are off the site.** Merged as #151 and checked live on both pages, 26 December, 03:36 UTC.
  P07 is done: nobody works on it or asks about it again. No seat repeats those numbers.
- **No video models.** Nothing is spent on them, Kling included. Every video is drawn with code.
- **Gus loves the videos.** Keep every style of the first gate, and all those since; the question is closed. The passed
  videos go to Gus's own feed of vertical videos, and Gus posts them. No seat posts or uploads.
- **No dollar cap.** The sprint runs on Gus's Claude subscription alone. Keep it running.

# Reading the other branches

Never `git fetch` many branches in the checkout you start in: it can take many minutes. Use a light clone, which takes
seconds and holds every branch: `git clone --filter=blob:none --no-checkout "$(git remote get-url origin)" /tmp/sprint`,
then `git -C /tmp/sprint show origin/<branch>:<path>`, and `git -C /tmp/sprint fetch -q origin` to bring it up to date.

# While this repository is public

Anyone can read what is pushed here. Until this section is gone, do not write in a pushed file, a commit message, or a
branch name: an account's balance or status, revenue or customer details, a person's name or address, a security weakness
that is not fixed yet, or anything Gus should decide in private. In the handoff's "Only Gus" part, say in general words that there is
something to look at and which part of the code it is in. Do not rewrite or delete what is already pushed.

## From Gus, 2026-12-26, 18:00 UTC: how a new film ends, and how it sounds

This holds for films begun from now on; films that passed stay as they are.

- **Just before "moody.tools", one line of its own invites the viewer to make a video like this by chatting.** Written new
  for each film, out of its own subject, never a fixed phrase. `moody/sprint/factory/README.md` has the angles and the
  rules, and `moody/sprint/factory/tools/ledger.py check "<line>"` says whether a line is really new. Put it in the film's `.json` as
  `cta`: `angle`, `words`, `at`.
- **The film gives the viewer something**: a thing to do, a wonder to retell, or a story that says something true.
- **Music must not sound computerized.** Recorded instruments in place of synthesis: `moody/sprint/factory/tools/band.py`, with
  `setup.sh` beside it for the sounds. Where that setup cannot reach the network, use the soundfonts the system offers, and say so.
- **People, animals, and places are designed**: `moody/sprint/factory/roles/maker.md` says what that means.
- The factory in Gus's own session makes two films an hour beside you. Its films are named `moody-factory-`; leave them to it.
