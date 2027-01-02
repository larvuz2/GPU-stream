<!--
This Source Code Form is subject to the terms of the Mozilla Public
License, v. 2.0. If a copy of the MPL was not distributed with this
file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Experiments

Pages where one number moves a sound and a picture. Each makes its sound in the browser, shows a check of its numbers
that passes, and draws any moment on its own, so that it plays in a browser and renders to a film alike. Open one, turn
its knobs, then change what the last column names. The numbers in the second column are those of the 78 mappings.

| Page | What it shows | Mappings | Change first |
|---|---|---|---|
| `a-cancel.html` | A copy of a tone and of its stripes slides until both vanish | 7, 20, 21, 32 | `Copy late by`, then the tone |
| `b-curve.html` | One drawn line distorts a chord and sets a cloth's contrast | 29, 30 | the line itself: draw on it |
| `c-width.html` | Seven voices spread to the sides as their colors come out of gray | 36 | `Width`, then the seven places and colors |
| `d-echo.html` | A note returns, echo by echo, each as much dimmer as it is softer | 49, 50, 51 | `Comes back`, then `What goes in`: a phrase |
| `e-duck.html` | Every drum pushes down a chord and the light on a wall | 39, 40, 61, 75 | `Gives back in`, then `duck` |
| `terrain.html` | The spectrum as hills, the next eight seconds ahead of you (Three.js) | 19, 23, 66 | the notes in `CHORDS`, then the camera |
| `grains.html` | A bell cut into grains, each of them a burst of dust | 12, 58 | `Each lasts`, then `bellAt` |
| `form.html` | A wavetable as a turned vessel, the heard wave in lime (Three.js) | 9, 32 | `partial`, which shapes every wave |
| `whiteout.html` | Doorways rush by, one tick each, to white and a cut to black | 59, 65 | `Rush`, then the cue `drop` |
| `tape.html` | A worn tape bends the pitch and a field of stripes | 43, 52 | `Wow`, then `WAVES` |
| `type.html` | A sentence cut on beats, heavy on the kick, apart on the snare | 58, 59, 65 | `WORDS`, with the beat of each |
| `grid.html` | A sequencer as a wall of lamps, pressed by hand or keys | 58, 59, 61 | the lamps, then `NOTES` |
| `strings.html` | Plucked strings drawn from the overtones they sound with | 7, 31, 58 | `Plucked at`, then `NOTES` |

## On every page

`#play` starts and pauses, and so does the space bar; the sound is made before the press. Under it, **Hear and see**,
**Hear only**, and **See only** take one sense away while the other goes on, which tells whether an idea holds in both.
The checks say what they check in plain words, and then the number. A control is a slider, or a row of named choices.

The address sets any of it: `d-echo.html?notes=1&back=0.5&sense=hear` opens on the phrase, at 50 %, unseen. A control goes
by its name in `knobs`, a choice by its place among its options, from 0, and the sense by `both`, `hear`, or `see`.

## A page of your own

Copy `starter.html`: seventy lines with a sound, a picture, one knob, and the film's two functions, on the kit alone. For
the button, the knobs, the checks, and a loop with no seam already made, copy the experiment nearest to the idea instead.
What stands between `<!-- bench` and `<!-- /bench -->` is the same in every one of them; its docblock says what
`bench.open` takes.

- Draw a moment from its second alone. What adds up from frame to frame comes out different in a film.
- Let one number reach both the sound and the picture, and check it against a value worked out by hand.
- Start sound on a press. Where `calm` is true, hold still what travels, shakes, or strikes, and let light alone tell it.
- Let no more than a quarter of the picture flash more than three times a second, at the ends of the knobs too: what comes
  faster loses its contrast, as the doorways of `whiteout.html` do.

## Running one

```bash
moody-sound inline terrain.html --out page.html             # the kit inside; Three.js and Inter from jsDelivr
node --experimental-strip-types pack.ts out/ terrain.html   # everything inside: no network at all
python wav.py page.html sound.wav bright=0.3                # its sound as a file, with any knobs: a film's other half
moody-sound check page.html sound.wav                       # does the picture move with the sound?
```

`wav.py` needs Playwright and a Chrome, whose path `CHROME` gives: on the workspace, `/opt/studio/venv/bin/python` has both.

`pack.ts` needs a checkout with `moody/web` installed, and the kit built there by `scripts/soundmap.ts`. After a change to
`bench.html`, `node --experimental-strip-types pack.ts --bench` writes it into every page. In a page, `frame(n, fps)` draws
one frame of a film with no sound playing, and `wav()` answers the sound beside it as a `data:` address, for `wav.py`.
