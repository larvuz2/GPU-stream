<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Key: contact-sounds

A has the idea: time and loudness are read from the movement (`contacts.py`). B is without it: each sound starts on the
frame where the marble lands, and all are as loud. Chosen by a random draw.

Both use the same list of 25 hits, so B is kinder than hand work, which can miss one, and harsher than a careful editor, who would
vary the loudness. B's times are at most a frame late. Picture: V28 from 5 to 16 seconds. `truth.py` (which writes the places, and
needs V28's `run.py` beside it), then `pair.py`; `drops.py` is the test against physics.
