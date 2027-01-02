# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Produced film sounds: braams, hits, risers, beds, and stings, made of recorded instruments, synthesizers, and rooms.

- `recipes/*.toml`: the sounds, one file a family, each a list of layers in plain words.
- `words`: how an effect, a path, a note, and a second of a recipe are read.
- `book`: the recipes as objects, the search through them, and the palettes.
- `sources`: what a layer begins as: notes an instrument plays, a recording, a tone, or noise.
- `effects`: what is done to it.
- `spaces`: the rooms it stands in.
- `make`: the layers put together, the bus, and the moment that lands on the cut.
- `quality`: what is measured of the result, and what fails it.
- `sheet`: waveforms and spectra to look at.
- `lay`: a sound on its second of a film, or a list of them as one track.
- `credits`: whose recordings and patches a sound is made of, and what they ask.

`make.make` is for other programs to build on. The Score Room gets the best
of them as files, which `moody/scoreroom/bank/build.py` makes.
"""
