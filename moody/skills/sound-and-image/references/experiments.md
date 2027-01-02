<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Experiments: one idea, seen and heard

Thirteen finished pages, each with one idea, knobs, its own sound, and a check of its numbers. They are on the workspace, and
they answer "what is a delay?" better than words do. Open the nearest one, look, say in two lines what to turn and what to
notice, and change it from there.

| They ask about | Page | Turn first |
|---|---|---|
| delay, echo, trails | `d-echo.html` | Comes back, then What goes in |
| why two copies get hollow, phase, moire | `a-cancel.html` | Copy late by |
| distortion, curves, contrast | `b-curve.html` | draw on the line |
| stereo, width, saturation | `c-width.html` | Width |
| side-chain, ducking, pumping | `e-duck.html` | Gives back in |
| a landscape from a song, a spectrum | `terrain.html` | the notes in `CHORDS` |
| granular sound, particles | `grains.html` | Each lasts |
| waveforms, timbre as a shape | `form.html` | `partial` |
| tension before a cut | `whiteout.html` | Rush |
| tape, wow, age | `tape.html` | Wow |
| words on a beat | `type.html` | `WORDS` |
| sequencers, rhythm | `grid.html` | press the lamps |
| overtones, strings | `strings.html` | Plucked at |

## Show one

```text
workspace(command="moody-sound inline /opt/moody-sound/experiments/d-echo.html --out echo.html && cutroom look echo.html --out echo.png", description="Opening the echo experiment")
preview("workspace", path="echo.png", look=true, step=true)
```

The start button is `#play` in all of them. Under it the person chooses `Hear and see`, `Hear only`, or `See only`. The
address sets the page for a picture of one state, by the names in its `knobs`, a named choice by its place from 0:
`cutroom look "echo.html?notes=1&back=0.5" --click "#play" --out phrase.png`, or `?sense=see`.

Publish `echo.html` with the `artifact` tool as its `path`. It makes its sound in the browser, so it needs no `media`.
`terrain.html` and `form.html` also load Three.js, and all of them a typeface, from a host a published page may use.

To hand over its sound, or a film of it (`film.py` is in [web.md](web.md#the-same-page-as-a-film)):

```text
workspace(command="/opt/studio/venv/bin/python /opt/moody-sound/experiments/wav.py echo.html echo.wav && /opt/studio/venv/bin/python film.py echo.html echo.wav echo.mp4 8 30 1280x720", description="Saving the echo's sound and a film of it")
```

Read a page before you change it. Everything between `<!-- bench` and `<!-- /bench -->` is the same in all of them (the
button, the knobs, the checks, and the loop), and the experiment itself is what follows.

## Begin one with the person

They bring a hunch ("what if the fog were the reverb?"). Make it small enough to be true or false:

1. **One question**, in their words: does fog read as distance when the echo says so too?
2. **One knob.** It turns the sound and the picture, both from one number. Two knobs are two experiments.
3. **Both senses, each alone.** Let them choose `Hear only` and `See only`: an idea that holds with only one of them is about
   that one.
4. **One number that proves it**, worked out before you look: at 0.5 the echo is 6 dB down, and the second block has half the
   light of the first. Print the two side by side on the page, in words first and then the number.
5. **Turn it all the way**, both ways, and say where it stops working. That edge is usually the finding.

Copy `starter.html` for it: seventy lines with a sound, a picture, a knob, and a film's two functions. Where you want the
button, the checks, and a seamless loop made already, copy the nearest page of the table.

```text
workspace(command="cp /opt/moody-sound/experiments/starter.html fog.html", description="Starting a page for the idea")
workspace(command="moody-sound inline fog.html --out fog.out.html && cutroom look fog.out.html --out fog.png", description="Opening it")
```

- Draw any moment from its second alone; what adds up from frame to frame comes out different in a film.
- Sound starts on a press. What flashes or shakes holds still where `calm` is true.
- Show the first version within a few minutes, ugly and right, and let them turn it before you make it beautiful.
- Tell them what it measured, and ask what they heard. Keep what was learned in a line under the page.

One page can hold an experiment that failed. Say that it did.
