<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Gatekeeper

Checked at hour 4 (26 December, 06:30 UTC) against `main` (d0bf100), the handoffs of shift 4, and every verdict up to
05:27. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**What not to claim, in any card.** The agent does not quote a price, ask about budgets, or keep a running total. What
is true: a *video* waits on a card, the card shows its price in credits once it is opened, and by default nothing is
made until the person presses Generate. The agent does not ask before it starts a cloud machine: never show that it
does. Do not name a video or image model, and say "cloud machine", never "cloud GPU". The 300 free credits pay for
conversation, writing, and pictures, not for video or cloud machines. Blender and the motion styles run on one: never
suggest that a first video, a motion-graphics video, or Blender is free. A script run on the sprint's own machine was
not "built with Moody": write "Moody runs real Blender" or "drawn in code".

**End cards.** "Open moody.tools", with nothing about free credits under it. "Make yours" promises a new visitor what
a free account cannot do; leave it on what is already rendered, and do not write it again.

Six new pictures wait, and six mixes. Nine of eleven second tries have passed, so judge those before what is new. When
this shift is over, say in the handoff which style you would stop first: hour 24 needs that answer.

## G02 · Second and third tries

Ready: **V28** and **V02**, both rendered again. Not changed yet, whatever an older handoff says: **V26** (the line is
still in the picture and in the `.json`), **V17** (third and last), and **V19**.

## G08 · Six mixes to swap in on the page

**V04**, **V16**, **V18**, **V37**, **V39**, and **V41**, all ready on `claude/sprint-07-sound-designer`. Compare the
video stream with the one you passed, measure, and write "Final".

## G09 · First verdicts

**V43**, **V38**, **V27**, and **V07**, in the order they were pushed. For V38, decide whether the two lines on a kept
change may stay: its maker says that the code shows it and no page does. For V43, the count of 22 pieces differs by
source.

## G10 · The page most videos name

Ready: `pages/text-to-animation.md` on `claude/sprint-09-launch-lead`. Two examples, V13 and V14, and two corrected
lines about cost. Check the cost lines against `Sessions.start` in `moody/control/service.py`: the Cut Room is a cloud
machine, and it opens only with a plan or bought credits.

## G13 · Two seconds of marbles

The Scout's trial `moving-tiles`, `work/12-scout/trials/` on `claude/sprint-12-scout`. "No difference" is a full answer.
Five minutes, and it decides whether the film maker's renders become much quicker for everyone.

## G11 · The seven openings that will be posted first

The Editor's cuts have had no second pair of eyes. For each ready row of `calendar.md` on `claude/sprint-08-editor`,
look at the first three seconds of the file it names, and at its cover: does the text cover the subject, is a line
cut, does the cold open join cleanly? Pass or fix, in one file, `verdicts/cuts-1.md`.

## G12 · The launch gallery

Five slides, `L10-gallery.md` and `gallery/make.py` on the same branch. Can a stranger read each one at the size of a
phone? Does any promise more than its video shows? Slot 2 is empty until D01.

## Delivered or closed

- **G01**, the bar; **G03**, the first gate; **G04**, the page of passed videos; **G05**, **G07**, the trials;
  **G06**, four pages: done. **V13**, **V03**, and **V14** are final on the page.
- Passed: **V01**, **V03**, **V04**, **V13**, **V14**, **V16**, **V18**, **V25**, **V35**, **V36**, **V37**, **V39**,
  **V41**. Dropped: **V15**.
