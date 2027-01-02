<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# From an intention to a mapping

There are 78 pairs of a sound tool and a picture tool that do the same thing, and the machine knows them all:

```text
workspace(command="moody-sound maps echo", description="Looking up the pairs for an echo")
workspace(command="moody-sound maps 39", description="One pair with its knobs, its limits, and its code")
workspace(command="moody-sound maps --looks", description="The 28 finished looks")
```

One pair prints its formula, its knobs with ranges that work, where the likeness breaks, the command that runs it on a
file, and its line for a page and for a shader. This file is for choosing: start from what the person wants felt.

## What they say, and what to take

The number is the pair's. Use the sound column to change a sound, the picture column to change a picture, and both, from
one number, where the person should feel them as one thing.

| They want | In the sound | In the picture | Pair |
|---|---|---|---|
| heavier | more under 60 Hz, a slower fall, less top | larger and darker shapes, a move that settles over 0.4 s or more, the camera lower | 58, 66 |
| closer | drier, brighter, louder, toward the middle | larger, sharper, less haze | 15, 36 |
| farther | low-pass, more room than source, narrower | blur, haze, less color, smaller | 15, 13 |
| older | wow, a little saturation, fewer highs | gate weave, faded blacks, two colors apart | 52, 30, 26 |
| broken, digital | fewer bits, held samples | blocks, few colors, held frames | 1, 3, 5 |
| a memory, a dream | the attack taken off, a long room, a reversed note into it | trails, a slow dissolve, highlights that roll off | 50, 45, 30 |
| tension before a cut | a riser, a filter that opens, then half a second of nothing | exposure and size climb, then hold still | 15, 56, 48 |
| release | the sub comes in, everything opens wide | a cut, full color, one wide move | 36, 65 |
| a punch | fast attack, half gone in 50 ms, over in a beat | up in a frame or two, back over a beat | 58 |
| to breathe | a swell over 4 to 16 beats | size or light on the same cycle | 57 |
| speed | a whoosh, a pitch that bends past | motion blur tied to the move, 180 degrees of shutter | 47 |
| slow motion | the pitch falls with the speed, or is held | the time of the shot, from the same curve | 43, 46 |
| wide, open | more side than middle | more color | 36 |
| space around it | echoes, a hall | trails, copies that fade | 49, 50, 13 |
| to make room for words | music ducks under the voice | the ground dims behind the title | 39 |
| calm where nothing is hit | no drums | movement on beats and bars, not on hits | 57, 61 |
| a crowd of small things | grains | particles, one to a grain | 12 |
| an edge, a threat | saturation, a beating pair of tones | contrast, a pattern that shimmers against itself | 29, 7, 11 |
| one world for many parts | one room on a send | one glow, one grain, one grade over all | 68, 69 |

## Which sound to which thing

A large thing takes a slow sound, a small thing a quick one. That is how weight reads.

| The thing | Good sources | `release` | How far |
|---|---|---|---|
| The whole picture's size | `kick`, `sub`, `bar` | 0.25 to 0.5 s | 1 to 1.04, at most 1.1 |
| One object's size | `kick`, a stem | 0.15 to 0.35 s | 1 to 1.2, a small dot to 1.6 |
| Light, a glow | `bass`, `snare` | 0.3 to 0.8 s | up to 1 stop over the whole, 2 on one lamp |
| Color | `bright`, `width`, `level` | 0.4 to 1 s | saturation 0.8 to 1.35, hue 8 to 20 degrees |
| The camera | `beat` with `every: 8` or more, a section | none | a slow path; shake 0 to 0.01 of the width |
| Grain, sparkle, fine lines | `hat`, `high`, `air` | 0.05 to 0.15 s | many, small, and faint |
| Blur | `until:drop`, 1 less `bright` | 0.2 to 0.5 s | 0 to 0.01 of the width |
| A cut | `bar:2`, a cue, a snare | none | no shot under 0.4 s but for a fill |

An `attack` above 0.05 s on a drum looks late. On a pad, 0.3 to 0.6 s looks like breath. `curve: "ease-in"` keeps quiet
things quiet, and `"smooth"` has no corner at either end.

## The numbers behind them

| To | Use |
|---|---|
| give a picture the fade a sound has | 6.02 dB is one stop: gain = 10^(dB / 20) = 2^stops |
| dim a ground under a drum | gain = 1 - 0.75 x clamp((loudness - 0.02) / 0.18), loudness as RMS from 0 to 1: a quarter is left under a full hit |
| fall the same at any frame rate | keep 0.5^(seconds a frame / half-life) of the last frame: for half a second 0.94387 at 24 a second, 0.97716 at 60 |
| smooth a level | keep e^(-seconds a frame / tau); it has covered 90 % after 2.3 tau |
| put a beat on a frame | frame = round(60 x rate x beat / tempo), from the beat's own number each time. At 128 a minute and 24 frames a beat is 11.25: adding 11 each time is 16 frames off after 64 beats |
| set an echo to the tempo | an eighth at 120 a minute is 0.25 s: 6 frames at 24 |
| tie blur to speed | the blur covers shutter degrees / 360 of a frame |
| open color with the stereo | gray + w x (color - gray), with w from `width` |
| hear and see a cancellation | a copy late by D seconds takes out 1 / (2D) hertz, and a stripe of that spacing |
| add lights | in linear light: half the light is 0.735 on the screen's scale, and 0.5 on the screen's scale is 0.214 of the light |
| hold down what is too bright | light / (1 + light), once, last, in place of a clamp |

## Put them in this order

Place and size, then blur and split colors, then light (glow, exposure), then color, and last, on the screen's values,
grain, a flash, and an inversion. In sound: the source, its filter, its distortion, its echoes, its room, its level.

## Run one on a file

Where a pair says `here`, the machine does it to a sound and to a picture with the same knobs:

```text
workspace(command="moody-sound apply 36 pad.wav wide.wav && moody-sound apply 36 still.png color.png", description="Width and saturation, one number")
workspace(command="moody-sound apply 39 pad.wav ducked.wav --with drums.wav", description="The pad making room for the drums")
```

## Take it against the sound, or leave it

- A quiet scene under loud music may stay still. A cut against the beat, once, is a stronger accent than ten on it.
- Where sound and picture say two different things (a music box over a wreck), map nothing but time.
- A person's face is not scaled, shaken, or turned another color by a drum. Move what is around it.
- The likeness of a pair has limits, and `maps NUMBER` names them under `breaks`: a voice turned upside down sounds the
  same, and a picture does not look it. Say a pair is "one formula" only where the command prints `same`.
