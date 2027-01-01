# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The sound libraries: plug-ins, patches, and recorded instruments, found by what they sound like and played without a screen.

- `catalog`: each library, what it is for, and how it meets a picture.
- `places`: where everything is on the machine.
- `index`: every preset there is, with what was measured of it, and the search.
- `notes`: notes in the words of `cutroom score`, and `moves`: a parameter's
  path over time, from points or from a picture's or a sound's control track.
- `presets`: a plug-in's state as the file any VST3 host loads.
- `host`: the process a plug-in runs in; `render` starts it.
- `stretch` and `grain`: PaulStretch and a granulator of our own.
- `measure`: what is said of a sound in numbers, and `survey`: many patches
  measured in one process.
- `words`: what the commands ask and say alike.
- `prepare`: what the image's build makes of the downloads.

`render.play`, `render.effect`, `stretch.stretch`, and `grain.grain` are what
other commands build on. Each takes and gives sound as a float32 array of
channels by samples at 48 kHz.
"""
