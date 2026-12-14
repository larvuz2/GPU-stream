<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Checking and delivering

Prove the walk works in Node, see the page as Moody's frame shows it, look at the views that break
first, and publish one file whose claims you can back. The kit's route test and browser check, and
how to run them, are in [starter.md](starter.md).

## A route test that covers the world

The kit's test is a start: reachability on flat floors and a few movement cases. Extend it with the
world, in the same file:

1. **Freeze the inputs.** Seed, plan, body radius, eye height. List the events the walk needs in
   order, the way back included.
2. **Reach from the real code.** Flood-fill a grid of positions using the same move function the
   page uses, at a spacing well under the narrowest passage, with no diagonal steps that cut a
   corner. With several levels, search a graph of connected surfaces under step and slope limits.
3. **Assert what must hold.** The spawn is clear; each waypoint is reachable; each interaction has
   a stance in reach and facing it. Assert what must fail too: using it from behind a wall, from
   under a low ceiling, from the wrong height, from beyond reach.
4. **Search with state.** A door can be reachable and still never open. A search node is position
   plus the state bits that matter, so the test proves the story can be finished, then left,
   re-entered, and reset.
5. **Hard cases.** A fast step into a thin rail, sliding along a corner, all four directions held,
   focus lost with a key held, pause during a prompt, a resize mid-walk. A failure prints the
   coordinates and what should have happened.

## The browser check

The kit's check loads the built page in the workspace's Chrome as Moody's frame does, with WebGL
in software. It proves the page starts without errors, makes no requests, and draws the poses it
was given; it writes screenshots you then look at. It does not prove frame rate, the look on a real
GPU, how touch feels, or how anything sounds. Its screenshots are evidence only once you have
looked: open them with `preview`, engine `workspace`, with `look: true`, which returns each picture
to you, and `step: true`, which shows the person the same pictures small among your steps.

How it measures, which a scene has to meet:

- **An effect shows early.** The after picture is taken 2.5 seconds after E, and in software a rich
  scene draws only a few frames in that time, each moving the world on by at most 0.1 s. Make the
  change visible within its first half second, and let the rest unfold after.
- **The spawn's view holds still enough.** Restart must come back under 1% different from the first
  look from the spawn, so what always moves (steam, water, leaves) stays a small part of that view.
- **The phone pass is a phone's layout.** The page is 390 px wide there, so its narrow styles apply,
  and each tap is a real touch at the middle of its button. A tap that times out
  (`Timeout 30000ms exceeded`) is the page: something covers the button, or it is off the screen.
  Look at the portrait pictures (`91-` on).

Show the person work in progress with `preview` too: a draft view with `step: true`, a finished
build's poses with a `version` label, and before and after of one pose with `compare: true`.

## The views to inspect

Shoot every row at a named test pose ([direction.md](direction.md)) and keep the pose fixed across edits.

| View | Look for |
|---|---|
| The first frame after entering | A composition, a way forward, the camera at eye height, how soon something meaningful shows |
| A threshold | Clearance, wall thickness, the exposure change, the prompt |
| Floor and wall at arm's length | Texel density, stretching, decal edges, objects passing through each other |
| Looking toward the brightest light | Clipped highlights, where the sun sits, jagged shadows, banding in haze |
| The darkest place you can walk | Whether the way still reads, how light falls off |
| The interaction, before and after | The change, the reach, the feedback with sound off |
| Reversed, and at the world's edge | Missing faces, gaps in the sky, floating props, the limit made visible |
| Phone upright and landscape | Safe areas, overflow, both thumbs at once, a readable pause screen |

## Judging a screenshot

Compare the same pose before and after a change, never two different views. Name the symptom,
change its cause, and look again at that pose and one neighbor. Keep one line a fix: "the skylight
blew out the table; lowered the haze density, sun unchanged; checked the table and the next door
from the same pose." That record is worth more than a verdict of "looks better". Every switch the
page offers (quality, shadows, reduced motion, sound) is shot on and off at one pose and must change
what it says it changes.

## What only the person can check

Software WebGL shows the picture, not the motion, the speed, or the sound. When the world is ready,
ask the person, in a short list, to:

- walk slowly, run into a corner, look straight up and down, and walk the route back;
- on a phone, move and look at the same time, then turn the phone;
- pause by key and by button, leave the tab and come back, and listen for loops or footsteps that
  go on while standing;
- turn audio off and finish the route;
- say whether it ever stuttered, and where.

Record what they report as theirs and on their device.

## Diagnosis

| Symptom | First check | First change to compare |
|---|---|---|
| A black frame | Context created, shader errors in the console, camera inside geometry | A clear color and one unlit box in front of the camera |
| Stuck on the cover | A rejected promise, an error during setup, the order of setup | Log the step that failed and show a message |
| Vertical bands | A repeat on the wrong face, or volumetric steps aliasing | A checker texture, then scattering off |
| Sky in an indoor reflection | Clip plane, flipped winding, layers | Distortion off, the reflection target drawn on screen |
| Light leaks through a wall | Probes inside or across the wall, or shadow bias | A slice of the grid, then a smaller offset |
| Flicker in motion | Near-to-far ratio, coplanar faces, a shadow camera not snapped | Separate decals, tighten near and far, snap the shadow |
| Slows near plants | Overlapping alpha cards, double-sided fragments | Fewer layered cards, cutouts tested, culling by distance |
| A prompt shows through a shut door | Reach tested by radius only | A line-of-sight test against current collision |
| Pause opens and closes at once | One key press handled twice | One pause handler that consumes the event |
| Sound grows after a restart | A new context or new emitters each time | One bus, emitters built once, old ones stopped |
| Keys do nothing | The frame never got focus | The first click focuses the page and says so |

## Before publishing

- **Size.** The built file is at most 1 MB (`wc -c`); leave margin for the next change.
- **No requests.** The browser check reports none. Searching the file for `http` is not proof:
  Three.js carries addresses in its license and comments. The check's request log is.
- **Nothing left from testing.** Probe spheres and cards removed, debug switches off, no console
  output per frame, no globals added for the check, no test-pose keys the person was not told of.
- **The license notice stays.** Three.js's MIT notice is in the page; the kit's build puts it
  there. Keep it, and any notice an embedded asset carries.
- **Frame rules.** No storage, dialogs, pointer lock, fullscreen, or links that leave the page.

Publish the built file with `artifact`; giving the same `name` again updates that page in place.

## Saying what was verified

Say each claim at the level it was checked:

| Claim | Backed by |
|---|---|
| The route can be finished and walked back | The route test passed in Node |
| The page starts, makes no requests, and shows these views | The browser check, software WebGL, the screenshots shown |
| It holds X draw calls, Y triangles, Z MiB of textures at its busiest pose | Counts you took |
| It runs smoothly on a phone | Only the person's report; otherwise say it was not measured |
| The sound works | Only the person's ears; say you could not hear it |

Hand over with the page first, then one line of controls, one hint that spoils nothing, and the
limits that matter.
