---
name: blood
description: Build a 3D scene, shader piece, or visual that moves to sound in the Blood programming language, compiled to WebAssembly and published as one page that runs live in the person's browser. A pure Blood scene, or Three.js with Blood, where Three.js draws any 3D web experience (models, a product, physics, a walk, a scroll story) and Blood does the simulation. Open it ONLY when the person names Blood in this conversation ("use Blood", "in Blood", "with the Blood language") or the project already has a scene under scenes/. Never choose it or suggest it otherwise - a 3D, shader, visualizer, particle, or Three.js request that does not name it goes to shaders, games, walkable-worlds, blender, or motion as always, and blood as a subject (gore, a horror picture, a blood cell, a blood moon) is not the language.
disciplines: all
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Blood scenes

A Blood scene is a web page: a module compiled from the [Blood](https://github.com/anomalyco/blood)
language to WebAssembly, drawn with WebGL2. You write it in the project's folder, and build and look
at it on your workspace with `moody-blood`. The person watches it live in Safari or Chrome, on a
computer or a phone, as a published page or, for a large Three.js piece, as a site on their own host.

Before the first line of a scene, read [references/scene.md](references/scene.md): where the kit's
guide is on the workspace and how a sound reaches a scene.

## When this applies

Only when the person asks for Blood by name, or the project already has a scene under `scenes/`
and they are changing it.

Tell the language from the word: "use Blood", "in Blood", "written in Blood lang", or a scene they
already have in it. "A blood moon", "covered in blood", "a red blood cell", or a horror picture is a
subject: the request goes where it would have gone. Where you cannot tell, take it as the subject
and say in a line that Blood the language is there if they meant it.

## Which of the two kinds

| Kind | Choose it when | Start from |
|---|---|---|
| A Blood scene: Blood draws and moves everything | one striking visual made of light, form, and shaders, or a visual that moves to sound | `pulse` (moves to sound), `product` (an object on a stage), `landscape` |
| Three.js with Blood: Three.js draws, a Blood module simulates | they name Three.js with Blood, or the piece needs what Three.js brings (models, physically based materials, a product with hotspots or switches, a walk, a scroll story, many combined parts) or things that collide, flock, or flow | `three` (the base for any 3D web experience); finished examples `three-particles`, `three-physics`, `three-product` |

Three.js asked for without Blood is not this skill's. For the second kind, read
`/opt/moody-blood/three/GUIDE.md` on the workspace first: the table that opens it says which parts
to combine. Say nothing about how fast it is beyond what that guide's measurements give.

## A video

A person who named Blood and wants a video file, not a live page, gets one made with a film tool:
open the `bloodshot` skill (2D, type, charts, any style, sound, and editing) or the `retina` skill
(3D character and object films with path-traced light), and say in a line which and why.

## A preview page, or a site

| | What it is | For |
|---|---|---|
| The artifact | one page of at most 1 MiB, its files inside it | a preview, or a small piece |
| A site (Three.js kind) | `moody-blood build NAME --site` writes `scenes/NAME/site/`: `index.html`, the script, the WebAssembly, the assets, and a `_headers` file saying what a server should send, with no size limit | large models, many levels, or an address of its own |

A site goes to a real host, the person's own; Moody does not serve it. Save it to the project's
linked GitHub repository with `github_save`: `from: "scenes/NAME/site"` and the folder it goes to
as `path`, WebAssembly and models included, in one commit on your own branch. Save the source files
you wrote the same way. Their host serves it from that branch, or from the default one once they
have you merge a pull request.

Adding Blood to a Three.js game that exists follows the page about that in
`/opt/moody-blood/three/GUIDE.md`, in the game's own repository (`github_read` to read it,
`github_save` for changed files, with `from` for the built module and other binary files), never as
a game rebuilt into an artifact.

## The collaboration loop

1. **Say the picture in a line**: the subject, the framing, the light, what moves, what answers the
   sound. A request that says this much is enough: start.
2. **Start from the nearest template** (below), rewrite the scene, check, build, and look.
3. **Judge every picture as an art director** and fix what you see before you show it.
4. **Publish** (or build the site) and deliver as the `studio` skill says. Changes go into the scene's files, are
   built and looked at, and are published again under the same `name`, which updates the page.

Ask with `ask_user` only what only the person can answer, one question a turn, after a first look:
which of two looks, which of their library sounds, or whether it is mostly for phones. Say what a
question is about in the reply before it, and recommend with `recommended`.

## The recipes

Every command runs with `workspace`, from the project's folder. `NAME` is lowercase letters, digits,
and hyphens, and is also the artifact's `name`.

1. `moody-blood new NAME --from TEMPLATE` makes `scenes/NAME/` with its own copy of what it builds on.
2. Rewrite what is in the picture and `scenes/NAME/scene.json` (title, background, sound): a Blood
   scene's `scene/scene.blood`, or a Three.js one's `scene.ts` and `scene/*.blood`. The kind's guide
   (`/opt/moody-blood/kit/GUIDE.md`, or `three/GUIDE.md`) gives the calls.
3. `moody-blood check NAME` compiles, lints, and runs the scene's tests without building. Fix what
   it prints, each with its file and line. Shaders are compiled only when `look` runs, so look after
   every change to one. Blood is young and may not read as the language you expect: `blood guide` and `blood show`
   on the workspace answer for the pinned version.
4. `moody-blood build NAME` writes `scenes/NAME/dist/index.html` and prints its size.
5. `moody-blood look NAME` builds, plays the page in Chrome at 1 and 3 seconds (`--at 2,8` for
   others) on a wide screen and a phone, with a test beat for sound, and writes the pictures to
   `scenes/NAME/dist/look/` (`landscape-1s.png`, `phone-1s.png`, and so on). Show them to yourself with
   `preview` (`engine_id: "workspace"`, `look: true`) and judge them: composition, light, scale,
   edges, the phone view, and any error it printed.
6. `artifact` with `title`, `path: "scenes/NAME/dist/index.html"`, `name: "NAME"`, and, for a sound
   from the library, `media`.

## Sound, and what the visitor can do

A visual that moves to sound needs a sound: the `studio` skill's `references/sound.md` says how to
plan and make it. Bring a library file to the page as [references/scene.md](references/scene.md)
says. On the page the visitor presses play (a browser starts no sound by itself), may drop a track
of their own on it, and drags to look around.

Phones: a Blood scene's page starts a phone at a lower quality and measures its way from there, and a scene looks
like itself at every level. It needs WebGL2, and Safari 16.4 or later. A page that is hidden or off
screen draws nothing.

## Taste

- **Light and environment first.** Choose what lights the scene and what it reflects before any
  material: a flat ambient makes any form look like plastic.
- **Vary roughness.** One value across a surface reads as computer graphics; wear, smudges, and grain
  read as a thing.
- **Break the edges.** A bevel that catches a highlight makes a box an object.
- **Give scale**: something whose size everyone knows, or depth of field and haze that agree with the
  size you mean.
- **Ground it.** A contact shadow under everything that stands on something.
- **Restraint.** Bloom only where something is bright, film grain barely seen, a slow camera that
  leaves time to look. Motion answers the sound with a few things that matter, not everything at once.

## Time

The workspace starts when first used, which can take a minute. A first build of a project compiles
the standard library for the browser and takes tens of seconds; later ones are quicker. A round of
change, check, build, and look is a few minutes at most. There is no engine to stop.

## What is not possible yet

- **Blood is before 1.0.** The workspace pins one release, and a scene keeps its own copy of the kit,
  so a published page keeps working whatever the language does later.
- **The artifact is one page of at most 1 MiB** that requests nothing: what it needs is in it or among
  its `media`, so large models and textures belong to a site.
- **WebGL2 only, and one thread.** No WebGPU and no workers.
- **A video file** of the scene is not written by these commands: see [A video](#a-video).
- **Speed on their device is not measured here.** The look runs without their graphics card; how it
  runs on their computer or phone is theirs to report. State no frame rate.

## Hand-offs

- **In.** A library sound through `artifact`'s `media`. A picture made with `generate_image` reaches
  the workspace with `engine_import` (`engine_id: "workspace"`).
- **Out.** The page, kept in the library under Artifacts, or a site and its source in the linked repository. A picture worth keeping goes there with
  `library_keep` (`engine_id: "workspace"`).

## Show your work

- The line saying the picture, before the first build.
- The first look, then a change as before and after with `compare: true`.
- The finished scene with `preview`, then the artifact. Tell the person: it runs live in their
  browser; press play; "Open in a new tab" shows it full size, and the same address opens on their
  phone while they are signed in.
