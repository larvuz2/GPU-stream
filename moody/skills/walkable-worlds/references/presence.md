<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Movement, interaction, sound, and performance

The kit's input loop and collision are in [starter.md](starter.md); this is what to build on them.

## Simulation apart from rendering

Input states an intent, the simulation resolves it against space, the camera rides on the body
where it ended up, and the renderer draws a snapshot, all in meters and seconds. Use a fixed step for anything
physically simulated; for walking, clamp the frame's delta (after a pause it can be seconds) and
split moves longer than the body radius. Keep animation time, play time, and time of day as
separate clocks, and resume from a fresh timestamp.

## Movement math

At yaw θ, forward on the ground is (−sin θ, −cos θ) in XZ and right is (cos θ, −sin θ): at θ = 0,
−Z and +X. Sum the inputs and normalize when the length passes one, so diagonals are not faster.
Multiply movement and key turning by seconds; drag deltas are already a distance, so scale them by
a sensitivity and never by frame time. Clamp pitch near ±85° and use rotation order `YXZ`.

Walk at 1.7 to 2.5 m/s, ignoring tiny stick deflections, speeding up briefly, and stopping a little faster than you start:
approach the target velocity by 1 − exp(−k × dt) each frame, which behaves the same at 30 and 120
frames a second. Running, crouching, or jumping only where the place uses them; test standing up
under a low ceiling.

### Collision by kind of ground

| Ground | Method | In the kit |
|---|---|---|
| Flat floors, walls, objects | A disk of the body radius against rectangles grown by it; push out to the nearest point of the real rectangle for clean corners; split large moves; slide along the contact | Yes, on one level |
| Slopes, terrain, stairs | Height and normal sampled from the surface the mesh is built from; slope limit, step-up (about 0.2 m), grounding tolerance, head clearance; never snap up to a walkway overhead | No: extend `walk.mjs` and its test |
| Several levels, rough rock, moving platforms | A swept capsule against a spatial index: earliest hit, slide, a bounded number of repeats; add the platform's velocity while on it; keep the last safe position | No |
| Swimming, flying | A 3D volume with buoyancy, drag, and up and down controls; a level horizon; test crossing the surface both ways | No |
| Very large land | Cells loaded with overlap, collision before the body enters; move the origin when far coordinates lose precision | No, and rarely within 1 MB |

## Lens and comfort

Start the vertical field of view at 58° to 72°. Horizontal is 2 atan(tan(vertical / 2) × aspect):
65° is 97° across 16:9 and 39° on a phone held upright, so check the landmark in both, and never
widen the lens to make a small room feel big. Near plane 0.05 to 0.1 m, far plane modest.

Drive head bob from distance traveled: phase += distance × 2π / stride; tiny vertical motion,
smaller sideways, roll optional, faded to zero when standing or blocked. Direction responds at
once. Reduced motion, from `prefers-reduced-motion` and an in-page switch, turns off bob, shake,
roll, automatic panning, and distortion.

## Input and interface in Moody's frame

The page runs in `<iframe sandbox="allow-scripts">` under a policy that allows inline script and
refuses every request a script makes (fetch, sockets, workers). The kit goes further and loads
nothing from elsewhere at all, which its check enforces:

- **No pointer lock or fullscreen.** Look by dragging, with `setPointerCapture`, released on
  `pointerup`, `pointercancel`, and `lostpointercapture`; arrow keys turn too.
- **Focus.** The frame gets keys only after a click into it: make that click the way in and show
  that keys are live. On `blur` or `visibilitychange`, pause and release every held key; after
  resuming, ignore movement until a fresh press.
- **Nothing persists.** No storage: settings and progress last for the visit.
- **No requests, workers, dialogs, or navigation.** Even `fetch` of a `data:` URL is refused:
  decode embedded bytes with `atob`. Draw messages in the page.
- **Touch.** Left half a virtual stick, right half look, each on its own pointer id so both work
  at once; `touch-action: none` on the canvas; buttons in the safe area and outside the look
  gesture; one tap never both closes a message and uses what is behind it.
- **Pause.** A visible button on touch, Escape or P on a keyboard, a visible focus ring, a way
  back from every screen. Reading a message pauses the world.
- **The world before an overlay.** Light, layout, a placed sound, a sign; a hint goes once learned.
- **Legible failure.** No WebGL, a lost context, or blocked audio each get a plain message that
  still shows the controls; never an endless loading screen.

## A cause and effect

An interactive object needs an id, a place to stand, a target point, a reach radius, a facing test
(dot of view and direction to target above the cosine of the allowed angle), line of sight against
the current doors and walls, an input, a prompt, a prerequisite, and a result. Choose among those
in range by angle, then distance, and keep the current choice until another is clearly better.

States run unnoticed → noticed → understood → done → revisitable. Arriving at the last device first
should teach how to proceed; repeating an action gives the same result; completion opens a shortcut
or a reason to look back. Example: in a lock keeper's cottage, a counterweight lifts a sluice, the
channel drains in view through the window before the lever, and the gravel bar it uncovers is the
way on, with a grinding sound and a line of text for anyone without sound. Put the result in the
control's line of sight rather than turning the camera.

## Sound as spatial evidence

Synthesize it with Web Audio; a recorded sample takes page bytes. Create one `AudioContext` on the
entry gesture, `resume()` it on later gestures if suspended, and route everything through a master
gain: bed, emitters, movement, cues, and a reverb return (a `ConvolverNode` fed a decaying noise
buffer you generate). Never pretend to record from the microphone.

1. **Bed.** Looped noise through band filters for wind, water, or room tone; a low oscillator with
   quieter partials for a machine.
2. **Emitters.** A few `PannerNode`s with `refDistance`, `maxDistance`, and `rolloffFactor` per
   source, the listener moved with the camera each frame (the kit calls the sound's `hear(state)`
   for this), seeded timing far slower than footsteps.
3. **Zones.** The plan's zones set room tone and reverb; crossfade across a doorway's depth. A
   source behind a wall loses gain and highs through a low-pass. No sound rays while nothing moves.
4. **Footsteps.** By distance walked (summed in `hear`; a jump of over a meter is the check
   placing the eye, not a walk) and floor material: a filtered noise impact, a low thump, a
   short high tail, pitch and timing varied a few percent. Pushing into a wall walks no distance,
   so it is silent.
5. **Hierarchy.** Dip the bed under a cue; a cue that carries meaning has a text equivalent.
6. **No clicks, no stacking.** Ramp every gain over 10 to 30 ms (`setTargetAtTime`), fade before
   `stop()`, track live nodes, and build emitters once, so pause and restart never double them.

## Performance

The workspace renders WebGL in software: its frame rate means nothing. Plan to a frame time instead: 60 frames a
second leaves 16.7 ms a frame, 30 leaves 33.3 ms, and input, audio, simulation, and the browser take
a share. Count draw calls, triangles, texture memory ([construction.md](construction.md)), and pixels: a pixel ratio
capped at 2 on a phone of ratio 3 draws 4/9 of the pixels.

| Bound by | Sign | Change |
|---|---|---|
| Pixels | A lower pixel ratio helps a lot | Smaller reflection targets, fewer full-screen passes and steps, less transparent overlap; text stays sharp |
| CPU | Many draw calls, objects made per frame | Merge static geometry by area; reuse vectors, buffers, and audio nodes |
| Memory | Targets, geometry copies, kept canvases | Dispose what is replaced; page size says little about memory |
| Stalls | Hitches on first sight of something | `renderer.compile(scene, camera)` before the cover lifts; no `readPixels` in play |

Adaptive quality reads a rolling window of frame times, steps back up on a stricter threshold than
it steps down, and rarely reallocates; offer a manual switch too. It lowers effects, never doors,
clues, path light, or collision.

Never state a frame rate you did not measure on the person's device. State the counts you took,
and where it matters, add a key that shows frame time so the person can report theirs.
