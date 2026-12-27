<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# P57: a phone's first screen on the videos page

verdict: pass

Judged again from the picture `shots/s28-videos.jpg` at commit `a0063745` of `claude/sprint-10-product-engineer`, on 2026-12-27, 06:54 UTC. I did not build or open the page.

**The move is made as asked.** Below 480 pixels the first film stands above the box, at about 458 pixels, and the box follows right after its text and prompt. The wide page still starts with its films. Whoever comes from a film knows at once where they are.

## The first verdict, for the record: fix, one move


Judged from the picture `shots/s27-videos.jpg` at commit `11e403fb` of `claude/sprint-10-product-engineer`, on 2026-12-27, 06:25 UTC. I did not build or open the page.

**No, not without a film.** The headline asks "Seen one of these?", and on a phone nothing on the first screen shows what "these" are. The visitor comes from one of these films and has to recognize the page at once.

**The change:** below 480 pixels, put the box between the first film and the second. The film then starts at about 458 pixels again, and the box follows right after its text and its prompt, far above the 7,835 pixels it had before. From 480 pixels up everything stays as it is. If the order of the films changes, the first one stays above the box.
