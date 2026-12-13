<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# The starter kit

The kit is a small world that already walks, collides, uses one thing, sounds, pauses, and
publishes as one page, with a route test that walks its plan in Node and a browser check that
plays it inside the frame Moody shows a page in. The workspace holds it at
`/opt/moody-worlds/kit`: copy it into the project, run it, and then replace its example, Mill on
the Fen, with the person's place. The example is three spaces on flat ground: a plank causeway
over water, a walled yard, and a green with a tower mill, whose brake lever starts and stops the
sails.

## What is in it

The plan is the one source of truth: every size and position is in meters in `plan.mjs`, and the
walk code, the route test, the scene, and the check all read it. Y is up, X east, and −Z is ahead
at yaw 0; a positive yaw turns left. Floors and box blockers are given by center and size
(`x`, `z`, `w`, `d`), a round blocker by center and `r`.

| File | For a new world | What it holds |
|---|---|---|
| `plan.mjs` | Rewrite | Seed, title, one line on the place, spawn, body radius and eye height, floors, blockers, the route (waypoints with the view worth taking there), and the interactions. Data only: a prop's kind or pose is a field here, not a position in `scene.mjs`. |
| `scene.mjs` | Rewrite | `makeScene(canvas)`: the world drawn with Three.js from the plan. Returns `{ draw(state, dt), reset() }` and throws where WebGL cannot start. |
| `sound.mjs` | Rewrite | `makeSound()`: a synthesized bed and cues. Returns `{ pause(paused), mute(muted), set(id, on), cue(id, on) }`, and may add `hear(state)`, called on every frame of the walk with what `draw` gets, for a listener that follows and for footsteps. |
| `walk.mjs` | As written | Collision, movement with sliding, and whether an interaction can be used. No DOM, no Three.js. |
| `route.test.mjs` | As written | Walks any plan with `walk.mjs`. |
| `main.mjs` | As written | The loop, keyboard, mouse, touch, menus, pause, restart, the prompt and text line, the pose event. Its labels come from the plan. |
| `shell.html`, `style.css` | As written | The markup and look. Change the colors in `style.css` to suit the place if you want; keep every `id`, which `main.mjs` and the check use. |
| `build.cjs` | As written | Bundles everything with Three.js into `dist/index.html`. |
| `check.py` | As written | The browser check, for any world built on the kit. |

An interaction is a switch with two states, `off` (as the world starts) and `on`: `main.mjs`
flips it when the person presses E or taps the prompt, shows the prompt and `said` texts of the
plan, and passes the state to the scene (`state.on[id]`) and the sound (`set(id, on)`). Its
`facing` is the cosine of the widest angle off center it can be used at (0.7 is about 45°), and
`stance` is where a person stands and looks to use it.

Read the files you rewrite in your copy (`cat worlds/NAME/plan.mjs`, then `scene.mjs` and
`sound.mjs`), not in [kit.md](kit.md), which holds every file's text for a workspace without the kit.

## The commands

NAME is lowercase letters, digits, and hyphens. Every command runs from the project folder, the
one that holds `worlds/`. The build's packages, `three` and `esbuild`, are on the workspace's
`NODE_PATH`.

1. **Copy the kit** into a folder of its own, once a world:

   ```sh
   mkdir -p worlds && cp -r --no-preserve=mode /opt/moody-worlds/kit worlds/NAME
   ```

   It prints nothing, and the copy is yours to change. `worlds/NAME` must not exist yet, or the
   kit lands in `worlds/NAME/kit`. Where `cp` says `cannot stat '/opt/moody-worlds/kit'`, the
   workspace predates the kit: write the files and install the packages as [kit.md](kit.md) says.

2. **Route test**, after every change to the plan or `walk.mjs`. Pure Node, no packages:

   ```sh
   node worlds/NAME/route.test.mjs
   ```

   It prints one line and exits 0:

   ```text
   route ok: spawn clear; 41518 points reachable at 0.10 m; all 6 waypoints reached; interactions (1) work from their stances and are refused facing away, through a blocker, and out of reach; a 6 m step stops at 'lever-post' (0.26 m thick)
   ```

   A failure prints one `FAIL` line a problem, with the coordinates and what was expected, and
   exits 1. Here a stance was turned away from its lever:

   ```text
   FAIL interaction 'brake' cannot be used from its stance (1.30, -3.90) at yaw 1.2: expected it within 2 m, faced, and in sight
   route FAILED: 1 problem
   ```

   A waypoint nobody can walk to names the nearest point the flood reached. Fix the plan; do not
   build on a failing route test.

3. **Build**:

   ```sh
   node worlds/NAME/build.cjs
   ```

   It takes under a second and prints the page's size, here for the example copied to `worlds/mill/`:

   ```text
   built worlds/mill/dist/index.html: 522709 bytes, 50% of the 1048576-byte limit
   ```

   Without the packages it prints `build FAILED: esbuild and three are not on NODE_PATH.` and
   where to install them. Over the limit it writes nothing and prints
   `build FAILED: the page would be 1122709 bytes, over the 1048576 a published page may be. Nothing was written.`
   Both exit 1. An esbuild error (a typo, a missing export) prints esbuild's own message with the
   file and line.

4. **Browser check**, after every build you mean to show:

   ```sh
   python3 worlds/NAME/check.py worlds/NAME/dist/index.html previews/NAME
   ```

   It takes 30 to 75 seconds for the example and about two minutes for a richer scene, reads the plan from the `plan.mjs` beside `dist/` with Node, and
   drives Chrome at `/opt/hyperframes/chrome/chrome` (`CHROME` names another). It empties
   `previews/NAME/` of screenshots, writes new ones, and prints, for the example:

   ```text
   check worlds/mill/dist/index.html: 522709 bytes
   landscape 1280x720, keyboard and mouse
     ok    opening  00-opening.png
     ok    Enter starts
     ok    waypoint arrival  01-arrival.png
     ok    waypoint gate  02-gate.png
     ok    waypoint yard  03-yard.png
     ok    waypoint through-the-door  04-through-the-door.png
     ok    waypoint tower-side  05-tower-side.png
     ok    waypoint looking-back  06-looking-back.png
     ok    holding W walks  20% of the view changed
     ok    dragging the view turns it  72% of the view changed, without pointer lock
     ok    use brake from its stance, and undo it  6% of the view changed; 07-brake-before.png, 07-brake-after.png
     ok    brake is refused facing away
     ok    Esc pauses, Enter resumes
     ok    Restart returns to the spawn  0.0% of the view differs from the spawn's
   portrait 390x844, touch
     ok    opening  91-portrait-opening.png
     ok    tapping Enter starts
     ok    the stick walks  34% of the view changed
     ok    the pause button pauses
     ok    Restart returns to the spawn  0.0% of the view differs from the spawn's
   14 screenshots in previews/mill/ in 75 s
   check ok
   ```

   It shows the page as Moody does: in an `<iframe sandbox="allow-scripts">` by `srcdoc`, under
   the artifact frame's content security policy, with no network. A view "changed" when over 3%
   of it did, and is "the same" under 1%; an interaction is measured with the prompt and text line
   hidden. Any failed step, page error, console error, policy violation, or request prints a
   `FAIL` line, ends with `check FAILED: N problems`, and exits 1. Here the scene ignored the
   brake's state:

   ```text
     FAIL  use brake from its stance, and undo it  using it changed 0.0% of the view, not counting the prompt and text line
   check FAILED: 1 problem
   ```

   Passing is not looking: open every screenshot and judge it yourself.

5. **Publish** `worlds/NAME/dist/index.html` with `artifact`, only after the check printed
   `check ok` and you looked at its screenshots. Show the person the opening, a waypoint, and the
   interaction's before and after with `preview` from `previews/NAME/`.

## Adapt it to a new world, in this order

1. Copy the kit and run the route test, the build, and the check on it as it is, so you know the
   workspace works before anything of yours is in it.
2. Write `plan.mjs` for the person's place: floors that abut rather than overlap, blockers for
   everything a body cannot pass, the spawn, an interaction, and a route of four to eight
   waypoints that ends looking back. Run the route test until it passes. The plan is cheap to
   change now and expensive later.
3. Rewrite `scene.mjs` from the plan in boxes first: one box per blocker at its height, the
   floors, the sky, and the sun. Build and check, and look at every screenshot: the first view
   must show where to go, and the camera must stand at eye height everywhere. Then replace the
   boxes with the place's forms, keeping every visible thing a body would bump into in the plan.
   Read each thing's position from the plan (`plan.blockers.find((b) => b.id === ...)`), never a
   second copy of the number.
4. Make the interaction's consequence visible from its stance (the check fails unless at least
   3% of the view changes) and give it its sound in `sound.mjs`, through `set` and `cue`.
5. Rewrite `sound.mjs` for the place: a bed that says where the person is, quiet enough to leave
   on.
6. Build, check, and look at each screenshot for floating or sunken props, missing faces seen
   from behind, black or washed-out areas, and a prompt or text line covering what it describes.
   Change the cause, rebuild, and look at the same screenshot again.

## The pose event

The check places the camera with a custom event on the page's window, and needs no global:

```js
dispatchEvent(new CustomEvent('world:pose', { detail: { x: 0, z: 15.5, yaw: 0, pitch: 0.06 } }));
```

`x` and `z` in meters, `yaw` and `pitch` in radians (pitch up is positive, held to ±1.35). It
moves the eye without testing collision, so a pose inside a wall shows the wall's inside. It is
harmless in the published page: only script running in the page can send it.

## Its limits

- **Flat ground only.** The body is a disk on one level: `walk.mjs` knows no heights, so stairs,
  ramps, slopes, bridges over a path, and second floors are not walkable. Before any of them,
  give floors a height and `walk.mjs` a step-up, a slope limit, and head clearance, and make the
  route test's flood fill a graph of floors joined where a step or ramp allows.
- **Blockers are upright boxes and disks.** A wall at an angle is several boxes. Line of sight
  is tested in plan view, so a knee-high blocker hides an interaction as a wall does.
- **Mouse look is a drag in Moody's frame.** The frame refuses pointer lock and a refused request
  is a console error, so the page asks for the lock only where it is the top window or has an
  origin of its own; anywhere else, drag to look.
- **The check says nothing about speed.** It runs WebGL in software (about 7 frames a second at
  1280x720), not on the person's device. Keep the pixel ratio cap, the shadow drawn once, and the
  merged meshes.
- **Touch is emulated**, one touch in Chrome's mobile emulation: walking and looking at once, and
  real devices, are not tested.
- **Sound is not heard.** The check proves the sound starts without an error, not how it sounds.
- **Things that move cast no shadow.** The sun's shadow is drawn once; the sails and the lever
  are lit but leave none.
- **Nothing is kept between visits.** The frame has no storage; a reload starts at the spawn.
- **The page's size.** The example is about 520 KB, about 500 KB of it Three.js; a texture drawn
  on a canvas adds no bytes, and an image embedded as a `data:` address counts toward the
  1,048,576.
