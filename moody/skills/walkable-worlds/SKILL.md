---
name: walkable-worlds
description: Build a small first-person 3D place a person walks through in their browser (a room, a yard, a ruin, a rooftop at dusk) as one self-contained Three.js page published as an artifact: a plan in meters, collision and reachability tested in Node before anything is drawn, the page built on your workspace, checked in Chrome as Moody's frame shows it, then published. Open it when a person asks for a place, a scene, or a world to walk around or explore on a page or a link, a first-person walkthrough in the browser, or an explorable mood piece. Not the Games project's Three.js game on the Screen, which is changed in place with the game_ tools and never published as an artifact (the games skill), and not an Unreal level, a World, or a walkable scene built in Unreal (the unreal skill).
disciplines: games, experiences, architecture, art
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Walkable worlds

A walkable world is one HTML page under 1 MiB that puts the visitor at eye height in a place
they walk with keys and a drag, or a stick and a thumb on a phone, and that does one thing when
they reach for it. It is built on your workspace from a starter kit: a plan in meters that
everything reads, a route test that walks it in Node, a Three.js scene and synthesized sound drawn
from it, a build that inlines Three.js, and a browser check that plays the page in the frame Moody
shows an artifact in. You rewrite three of the kit's files; the other seven stay as they are.

The craft is in the references. Read each at the stage it names:

| Reference | Read it before |
|---|---|
| [references/starter.md](references/starter.md) | the first world in a project: the kit's files, its conventions, and what each command prints |
| [references/kit.md](references/kit.md) | only when you need a fixed file's text, or the workspace lacks `/opt/moody-worlds/kit`: the kit's ten files |
| [references/direction.md](references/direction.md) | the brief, the route, and the plan in meters; prompts for `generate_image` |
| [references/construction.md](references/construction.md) | rewriting `scene.mjs`: passes, construction methods, canvas surfaces, the page's limits, and steam, water, and animals worked through |
| [references/lighting.md](references/lighting.md) | choosing the light, and before any layer beyond the kit's |
| [references/presence.md](references/presence.md) | movement, an interaction, `sound.mjs`, input in the frame, and performance |
| [references/verification.md](references/verification.md) | extending the route test, judging screenshots, and handing over |
| [references/recipes.md](references/recipes.md) | a new setting: six worlds worked through, each saying whether the kit carries it |

## When this applies

A Games, Experiences, Architecture, or Art project, when the person wants a place to walk through
in the browser: a mood piece, a remembered room, an imagined building, a small exploration with one
discovery.

Not here:

- **The Games project's Three.js game.** The game on the Screen is the game: every change to it is
  made in place with the `game_` tools (the `games` skill), never rebuilt as a page or published
  as an artifact beside it.
- **Unreal.** A Games project of the World or Unreal Engine game kind, and an Architecture
  project's walkable scene, are built in Unreal (the `unreal` skill); take this skill there only
  when the person asks for a page to walk in the browser, and say so in a line.
- **A shader or a render.** The `shaders` and `blender` skills.

## The collaboration loop

Each step goes the same way: propose with a recommendation and a reason, ask where the choice is
the person's, make exactly what was chosen, show it, and keep the plan current. Write what a
question is about (the brief, the route) in the reply before you ask it: the card shows only the
question and its options. Recommend with `ask_user`'s `recommended`, never in an option's text.

1. **The place and the feeling.** Learn what the place is, what the visitor should feel, and
   what they do (below); decide the rest from [direction.md](references/direction.md) and say it.
2. **The route, in one paragraph, before any geometry.** Where they arrive and what they see
   first, what invites them on, the threshold, the reveal, the one thing they can set going, and
   the way back, with the walk's length in meters and seconds. Say it, and build the first look without waiting.
3. **A first look early.** Build the plan in plain boxes, check, and show the opening and one
   waypoint, so a wrong scale or a blind first view is caught before any detail goes on.
4. **Forms, light, and sound** (the `studio` skill's `references/sound.md`), checked after each, every
   screenshot looked at before it is shown.
5. **Publish when the check passes**, then deliver as the `studio` skill says.
6. **Changes** go into the world's files, are built and checked, and are published again with the
   same `name` and `path`, which updates the page in place.

Checkpoint, asked after the first look is shown: the route, and a concept frame from
`generate_image` when the person wants to agree on a look before you build it. Everything else,
decide and say.

Keep `update_plan` current with one item a stage: Brief, Route, Blockout, Forms and light, Sound,
Check, Publish.

## The questions to ask first

Show first: build the plain boxes from what they said, then ask. Skip what they already said, and ask with `ask_user`,
one question a turn, your recommendation already built:

1. **What should the visitor feel?** Options from their words, such as "Calm", "Wonder",
   "Unease", "Comfort". Recommend the one their words lean to.
2. **What do they do there?** "Explore", "Find something", "Set something going", "Listen".
   Recommend "Set something going" where the place has a machine, a door, or a lamp: one cause
   and its effect is what the kit does best.
3. **A real place, or a new one?** Only when they brought a reference: a real place keeps its
   scale and landmarks; a mood board becomes new forms with its qualities.

Decide yourself and report: the size and the route, the time of day and the light, the materials,
the sound, the controls, phone and desktop both, the world's `NAME`, and the page's title.

## Recipes

Every command runs with `workspace`, from the project's folder. `NAME` is lowercase letters,
digits, and hyphens, and is also the artifact's `name`.

1. **Start from the kit** the workspace image carries:

   ```sh
   mkdir -p worlds && cp -r --no-preserve=mode /opt/moody-worlds/kit worlds/NAME
   ```

   `worlds/NAME` must not exist yet, or the kit lands inside it as `worlds/NAME/kit`. Where `cp`
   cannot find the kit, write the files from [kit.md](references/kit.md) and build as
   [starter.md](references/starter.md) says for such a workspace. In a project's first world, run
   steps 3 to 5 on the kit's example first, so you know the workspace builds and checks.
2. **Rewrite three files, in this order**, after reading them on the workspace (`cat`):
   `worlds/NAME/plan.mjs` (floors, blockers, spawn, waypoints, and interactions, in meters), then
   `scene.mjs` (every position read from the plan), then `sound.mjs`. The rest is fixed, but for
   the colors in `style.css`.
3. **Route test**, after every change to the plan:

   ```sh
   node worlds/NAME/route.test.mjs
   ```

   One `route ok: ...` line and exit 0, or a `FAIL` line a problem with its coordinates, then
   `route FAILED: N problems` and exit 1. Never build on a failing route test.
4. **Build** (`three` and `esbuild` are on the image; install nothing):

   ```sh
   node worlds/NAME/build.cjs
   ```

   It writes `worlds/NAME/dist/index.html` and prints its size against the 1,048,576-byte limit.
   Over the limit it writes nothing and says so; a mistake in your code prints esbuild's message
   with the file and line. Both exit 1.
5. **Check it as Moody's frame shows it**:

   ```sh
   python3 worlds/NAME/check.py worlds/NAME/dist/index.html previews/NAME
   ```

   It empties `previews/NAME/` of screenshots, plays the page landscape with keyboard and mouse and
   portrait with touch, and writes `00-opening.png`, one a waypoint (`01-LABEL.png` on), each
   interaction's `-before.png` and `-after.png`, the pause, and the portrait views (`91-` to
   `94-`). It ends `check ok`, or `FAIL` lines and `check FAILED: N problems` with exit 1. Using an
   interaction must change at least 3% of the view from its stance.
6. **Look**: `preview` with `engine_id: "workspace"`, the screenshots in `paths`, `look: true`,
   and `step: true`. Passing the check is not looking: judge every picture against the views of
   [verification.md](references/verification.md) and fix what you see before you show it.
7. **Publish**: `artifact` with `title`, `path: "worlds/NAME/dist/index.html"`, and
   `name: "NAME"`. It answers `published`, or `updated` for a name already published.

## Taste

- **The plan is the one source of truth.** A size typed twice drifts: the scene, the collision,
  and the sound read the plan's numbers, so what is drawn is what the body bumps into.
- **Teach scale in the first 10 to 20 meters** with something everyone knows the size of: a
  door, a chair, a rail. A world without one reads as a model on a table.
- **The first view shows the way on.** An opening onto a blank wall, or straight into the sun,
  loses the visitor before they move.
- **A cause shows its effect from where it was used.** The result is in the line of sight of the
  stance, with a line of text for anyone without sound; the camera is never turned for them.
- **Name what you built as what it is.** A hemisphere fill is not global illumination and fog is
  not volumetric light; a frame rate you did not measure on the person's device is not stated.

## Time

The workspace starts when first used, which can take a minute. A route test runs in under a
second, and a build in under a second. A check takes 25 to 60 seconds for its 19 steps and 14
screenshots. The kit's example page is about 520 KB of the 1 MiB an artifact may be, most of it
Three.js, so the world's own code, sound, and any embedded picture share roughly half a megabyte.
A round of change, build, check, and look takes a minute or two. There is no engine to stop: the
workspace stops itself when left unused.

## What is not possible yet

- **The frame allows scripts and nothing else.** The page runs in a sandboxed frame with scripts
  only: no pointer lock (inside Moody the visitor looks by dragging or touch; pointer lock works
  when the page is opened on its own), no fullscreen, no storage (nothing is remembered between
  visits), no requests from script (fetch, sockets), no workers, no dialogs, and no links that
  leave the page.
- **Flat ground only, in the kit.** The body walks one level: no stairs, ramps, slopes, terrain,
  or upper floors until `walk.mjs` and its route test are extended for heights
  ([presence.md](references/presence.md)). Say so before promising a place that climbs.
- **One page under 1 MiB.** Textures are drawn in code on a canvas or kept as a few tiny embedded
  images; imported 3D models and large sets of pictures do not fit, so the place is built in code.
- **Interactions are two-state switches**: off as the world starts, on when used, and back.
- **The check does not measure speed, real touch, or sound.** It renders WebGL in software and
  emulates one touch; how smoothly the page runs and how it sounds are the person's to report.
- **One visitor.** No other players.

## Hand-offs

- **In.** A concept frame or a tileable surface from `generate_image` comes to the workspace
  with `engine_import` (`engine_id: "workspace"`) and is scaled down and embedded as
  [construction.md](references/construction.md) says. Sizes from the person's drawing, or an
  Architecture project's sizes, go into `plan.mjs` in meters.
- **Out.** The page, kept in the library under Artifacts by its tag, where the person downloads
  it. A screenshot worth keeping goes there with `library_keep` (`engine_id: "workspace"`, its
  path under `previews/NAME/`). No other engine opens a world, so nothing goes to `handoff/`.

## Show your work

- The route paragraph in the reply, before the question that approves it.
- After the blockout's first check: `00-opening.png` and one waypoint with `step: true`, the
  caption saying these are boxes for scale.
- After a change to one view: that screenshot before and after, with `compare: true`.
- The finished world: the opening, a waypoint, and the interaction's before and after with
  `preview` and a `version` label, then the artifact.
- Close as the `studio` skill's "A delivery ends the same way every time" says: a short paragraph
  with one line of controls, a hint that spoils nothing, and the limits that matter, then the
  checks only the person can make ([verification.md](references/verification.md), "What only the
  person can check") among the next steps as `ask_user` options with no `recommended`.
