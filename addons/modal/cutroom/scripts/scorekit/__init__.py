# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A score played by recorded instruments: from a small file to parts, a mix, MIDI, and a SoundCraft session.

The modules, each with its mechanism in its own docstring:

- `recordings`: the catalog: which recordings each instrument is made of,
  whose they are, and under which license.
- `convert`: what the image runs once to turn those recordings into the
  instruments a score plays; `soundfont` reads the sound font among them.
- `library`: the installed instruments, found by a plain name.
- `notation`: the score file, read and checked, with every problem at once;
  `timeline`: its bars, beats, and seconds; `performance`: a note as played.
- `harmony`: held notes that rub, for a writer that cannot hear them.
- `midi`: Standard MIDI Files, read and written.
- `player`: the sampler; `synths`: the parts made in code.
- `spaces`: the shared reverb and delay.
- `mixing`: a checked score made into parts, returns, a mix, and a master.
- `session`: the mix as commands for SoundCraft.
- `dsp`: the signal arithmetic the others share.

`cutroom score` (`scripts/score.py`) is the command over all of it.
"""
