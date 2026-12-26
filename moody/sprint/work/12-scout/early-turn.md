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
