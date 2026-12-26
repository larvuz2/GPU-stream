<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Does an earlier turn hold people? (K25)

## The two versions

`trials/early-turn/cut.py` takes waiting out of the films with their final sound, and adds nothing.

| Film | Left out | First turn, before and after | Length, before and after |
| --- | --- | --- | --- |
| V55, the robot | 2.6 to 5.9 s, looking left and right, with "Not a car. Not a soul." | The bird lands: 7.0, 3.6 s | 19.5, 16.2 s |
| V29, the paper bird | 1.4 to 5.0 s and 6.2 to 7.0 s, pulling at the frame | It breaks free: 7.9, 3.5 s | 20.0, 15.6 s |
| V30, the pancakes | 1.4 to 8.5 s, tossing, stacking, butter | The mouse: 10.9, 3.8 s | 18.0, 10.9 s |

## The rule, written before any reader was asked

Eight fresh agents (`sonnet`) each see all three films in changing order, one version of each, so each version has four readers. They get stills, two a second, in parts of four seconds, decide after each part, and say when
they leave and what the film was about. They are not told that there are two versions.

A shorter film reaches its end more easily, so neither seconds nor "to the end" is the measure. The measure is the **payoff**: the light turns green (13.6, 10.2 s), the other birds come out too (13.5, 9.1 s), the pancake
lands on the mouse (14.0, 6.9 s). The earlier turn wins a film if more of its four readers reach the payoff and at least three can tell the story. It holds as a rule if it wins two films of three and loses none.
If nearly everybody stays for everything, the test says nothing.

## Round 1: the rule does not hold as it is written

Second at which each reader left; "end" is the end. Everyone who stayed for the payoff could tell the story, in both versions.

| Film | Whole film, four readers | Reached the payoff | Short film, four readers | Reached the payoff |
| --- | --- | --- | --- | --- |
| V55 | 17, end, end, 17.5 | 4 of 4 | 13, 14, 13.5, 14 | 4 of 4 |
| V30 | 16, 16, end, 16 | 4 of 4 | 9.5, 10, 9.5, 9.5 | 4 of 4 |
| V29 | 3, 11, 3.5, 3 | 0 of 4 | 7.5, 7, 7, 7.5 | 0 of 4 |

- **No film is won**, so by the rule above an earlier turn is not shown to hold people. In V55 and V30 everybody stays either way, and most leave when the end card comes.
- **V55 has a slow place**: all four who saw the whole film named the stretch between 4 and 9 s, and stayed. The short one was understood without "Not a car. Not a soul."
- **V30 loses something**: its readers called the stack and the syrup "satisfying", the very part that was cut. Leave it whole.
- **V29 is the one that changed**: three of four left the whole film by 3.5 s, because the caption promises and nothing moves. All four of the short film saw the escape. Then all four left in the same place, the flight after it, with
  "nothing new to wait for", before the other birds come out.

## Round 2, its rule written before any reader was asked

`V29-shorter` also leaves out the flight, 10.0 to 13.0 s, so that the other birds come out at 6.0 s; it is 12.6 s long. Four fresh agents see it with V55 and V30 whole, as before. The payoff is again the other birds. It helps if
at least three of four are still there after 6.1 s and name the other birds, against none of eight in round 1. This is a second try at one film, and cannot save the general rule.

### Result: it helps this film

| Reader | V29-shorter | V55, whole | V30, whole |
| --- | --- | --- | --- |
| 9 | left at 10, saw the other birds | 17.5 | **4** |
| 10 | left at 10, saw them | 17 | **4** |
| 11 | left at 10.5, saw them | 17.5 | 16.5 |
| 12 | left at 10, saw them | 17 | end |

All four stayed for the other birds, named them, and left at the end card, against none of eight before. `media/V29-shorter.mp4` is that cut.

V30 whole lost two of these four at 4 s, for "the same flip over and over". Over both rounds six of eight reached its mouse, and all four of its short cut did. That was not the question of round 2, but it is a reason to try
a V30 that loses only the second and third flip, 1.4 to 4.3 s, and keeps the stack and the syrup.

## Round 3 (K26): V30 without its second flip, its rule written before any reader was asked

`V30-fewer` leaves out 1.4 to 4.0 s: the flip at 2.0 s and the wait after it. The toss to the plate at 4.3 s stays, with the tilt of the pan before it, for without it the stack would come from nowhere; the queue's cut ended at
4.3 s, when the pancake is already leaving. The stack and the syrup stay whole. It is 15.4 s long; the pancake lands on the mouse at 11.6 s, before at 14.2.

Eight fresh agents (`sonnet`), four for each version, each see one V30 with V55 whole and `V29-shorter`, as stills in parts of four seconds. The words they get are in `trials/early-turn/reader.md`. V30 stands first, second, and last
equally often in both versions. The payoff is the landing on the mouse.

- **The cut wins** if more of its readers than of the whole film's reach the payoff, and at least three of its four can tell the story. Then it goes to the Editor as a second opening.
- **The whole film wins** if more of its readers reach the payoff. Then it stays as it is.
- **A tie says nothing**, and the film stays as it is, whatever the readers say they liked. What they say of the flips is written down, and decides nothing.

Four against four is small: only three or four readers of difference would be hard to get by luck.

### Result: a tie, so V30 stays whole

| Version | Readers left at, in seconds | Reached the landing | Told the story | Called the second flip slow |
| --- | --- | --- | --- | --- |
| V30, whole | end, 16, 16, 16 | 4 of 4 | 4 of 4 | 3 of 4 |
| V30-fewer | end, end, 14, 14 | 4 of 4 | 4 of 4 | cut out |

Everybody left at the end card or stayed to the end. The flip at 2 s is felt as slow, and nobody left for it: the two who did in round 2 are not repeated. By the rule the cut is not delivered. `cut.py` makes it again in a minute (round 3).

Seen on the side, and not what was asked: all eight again saw the other birds in `V29-shorter`, twelve of twelve with round 2; all eight named the same slow place in V55, about 4 to 6 s ("Not a car. Not a soul."), and stayed.

With this the question is closed. This test cannot tell apart films that nearly everybody finishes, and these readers finish almost everything.

## What I would write in the makers' queues instead

"A first turn before second 4" is not shown, and V55 is the counterexample: its turn comes at 7 s, and eight of eight stayed, because its caption asks a question they want answered. Better, and closer to what the readers said:

> By second 4 the viewer has a question, and has seen someone try. The same movement twice is once too often. When the question is answered, the next one comes within two seconds, or the film ends.

This is my reading of three films, found after the fact and tested on one. It is not in a skill, and there is no patch for one.

## Weak points

- Machines looking at stills, two a second, all of one model; no sound, no motion. A sheet shows four seconds at once, so the seconds are estimates, and a reader who opens a sheet has seen all of it.
- They were told that they are a little bored and flick away most videos, and still nearly all stayed for V55 and V30: a real feed is harsher.
- The tester's readers (`t18.md`) left V55 at 5 to 7 s, and mine stayed. Theirs compared fifteen films, mine saw three. Neither number is a prediction.
- In round 3 a reader sometimes opened a video's last part before saying that it had left, so "left at" is softer than it looks.
- `V29-shorter` lasts 12.6 s, under the sprint's 15, and V30's short cut 10.9 s.
