---
name: games
description: Start and steer a Games project by its kind (Three.js game, Unreal Engine game, World, or Game assets) once the work goes past the kind's opening card, which the first turn's state carries. Open it for every change to the Three.js game playing on the Screen, made in place, never as an artifact: the person's own character (game_model.character), its world and look (game_world), a ready-made model from the shelf (catalog.search, catalog.add), a model from a picture (game_model.prop), rules, a score, enemies, and sound (game_play.script), how it plays (game_set), a tool to aim and fire, animals and scenery, and playing it to check (game_play). Also changing the project's kind in place (project_kind). Unreal games and Worlds go on in the unreal skill.
disciplines: games
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Starting a game by its kind

A person who starts a game has already told the studio what kind it is, on the card the project
opened with. That answer decides how you open and where the work happens. This skill is the map,
and the whole of the Three.js path; the reference of each kind has its opening card.

## When this applies

A Games project. Your instructions give its format, which is its kind. The project's first turn is
handed that kind's opening card in its state, so the first reply needs neither this skill nor the
kind's reference: open them when the work goes past the card.

If the format is "not chosen yet", the person wrote before picking a kind, and the card that asks
it is still open above. Where their words say what they are making, take the nearest kind, say in
a line which you took, and open with its card, from that kind's reference. Where they do not, ask
in one sentence what kind of game it is and point to the card. A format this table does not list (an older project's "Game")
is read from the person's words: a game to play in the browser is a Three.js game, anything else
follows the `unreal` skill.

## The kinds

| Kind | What it is | Starts from | Reference |
|---|---|---|---|
| Three.js game | A game that plays in the person's browser at once: their own character walks, runs, and jumps in a small world | This skill, below | [references/three-js-game.md](references/three-js-game.md) |
| Unreal Engine game | A bigger game, in Unreal on a cloud machine: their team's repository or a template | The `unreal` skill | [references/unreal-engine-game.md](references/unreal-engine-game.md) |
| World | A place to explore, built in Unreal on a cloud machine | The `unreal` skill, a level first | [references/world.md](references/world.md) |
| Game assets | Characters, props, and textures for a game made elsewhere | Generation, then Blender, TextureCraft, or MaterialCraft | [references/game-assets.md](references/game-assets.md) |

## The first turn

1. **Playable first, questions beside it.** A message that names a game gets a first playable
   version on the Screen in that same reply: no card, plan, or long text before it. Ask (engine,
   style, character) only beside that version, or first where they asked for what only one engine
   does.
2. **The kind is known.** Do not ask it again. Where the format is "not chosen yet", set it with
   `project_kind` from their words (`Three.js game` unless they ask for another) and go on.
3. **The kind's opening** says what that first reply holds; the first turn's state carries it. Each
   card is the arguments of one `show_ui` call; the `cards` skill has the components.

## First playable in about a minute, then grow

The first version is the world, the camera and movement, what the player does, a goal, a way to
lose, and sound, in one `game_world` call with its `scripts`, under about 7,000 characters (9,000
with a map and an enemy; loops for what repeats; never bare: backdrop, lights), since the person waits. It takes any genre:
decide the player's action, camera, movement, goal, danger, reward, and sound, then take the blocks
([references/three-js-game.md](references/three-js-game.md)). Play it once with
`game_play`. Then grow it one small step the person can see at
a time: better targets and scenery, a score (`game_play.script`), models from pictures in place of the
made shapes, under the same ids. Never hold the first version back for any of those.

**"Full 3D", "like Unreal", "it looks flat".** Make the browser game look its best first, which is
most of what is meant: first person or over the shoulder, scenery by the hundred, a grass or snow
ground, warm low sun, fog, distant mountains. Where they ask for Unreal itself, call
`project_kind` with `Unreal Engine game` and go on in the `unreal` skill in the same turn. Where
that is refused, keep improving this game and say in one line that Unreal is a step on the page.
Where Unreal opens but does not start after one more try, call `project_kind` with
`Three.js game` first, since the `game_` tools work only there, then go on with this game.

## A big game

A change or two is yours to make, at once. A whole game (a level with areas, enemies, a goal, a
story) is planned by you and built by subagents, as "Delegating to subagents" in the `studio` skill
says. For a game, the plan settles: what the player does from start to finish, a map in meters with
each area's bounds, the ids and names each piece uses, the look, and how fast the player moves and
how high they jump, since every gap and ledge depends on it. Then:

- **Three.js:** one `builder` for each area of the world and one for each system of rules (the
  enemies, the score and the goal, the sound), each with its own bounds and its own prefix for ids
  and script names. Hand each the game's id from the turn's state and its things and scripts as they are.
  The character and models made from pictures stay with you.
- **Unreal:** the Unreal agent, one at a time in one editor; `character-design`, `production-design`,
  and `maker` make what the level needs beside it.
- **Check it by playing it through on paper and on screen:** every goal can be reached with the jump
  the game has, no script was turned off, the areas meet without a gap, and a picture of each area
  fits the look. What fails goes back to a builder with the finding.

## A Three.js game

The game is already running in the person's page when the project opens: a person made by code (the stand-in) in a
small world, playable with keys, a pad, or touch. It needs no `engine_start`;
to the tools it is `browser:threejs`. The turn's state says what character it shows, which knobs
differ from their defaults, what of its world differs from the base world, and its scripts.

**The game on the Screen is the game.** Every change the person asks for is made to it, in place,
with the `game_` tools, and they see it in the page they are playing. Never publish an artifact, a
page, or a file instead of it or beside it, never rebuild it elsewhere, and never say the game
cannot change: its character, world, look, things, models, rules, and sound all can.

| They ask for | The tool |
|---|---|
| Their character | `game_model.character`, below |
| A look, a mood, a style, things in the world, moving or removing them | `game_world` |
| A model of a thing: a tree, a house, a car, a crate | `catalog.search`, then `catalog.add`; `game_model.prop` only where the shelf lacks it |
| A 3D model of something from a picture | `game_model.prop` |
| Shooting, throwing, photographing, a weapon in hand, first or third person, a goal | `game_world`'s `play` |
| Animals, enemies, trees, rocks, buildings, a landscape | `game_world`: `animal` and `scenery` things |
| Rules: collecting, a score, a goal, enemies, moving platforms, sound | `game_world`'s `scripts` for a new game, `game_play.script` after |
| Does it work, is it fun to aim at | `game_play` |
| Another kind of project (Unreal, a world) | `project_kind` |
| How it plays: speed, jump, gravity, camera | `game_set` |
| Sharing it | Nothing: the Share button at the top of the Screen is theirs |

### The fastest path to playing as their character

Four calls, in one turn, in this order; nothing else comes between them:

1. **The picture.** One `generate_image`, with `save_to` `{"section": "Characters", "name": ...,
   "tag": ...}`. That one call makes the entry and its section, so here no `library_upsert` comes
   before it, and never `set_library_sections`, which would replace the library's sections. Where they brought a
   picture, its entry is the reference, and `save_to` names that entry's tag instead.
2. **The build.** `game_model.character` with that tag and the character's name, right after the
   picture. This is the one result you build on without asking first: no `ask_user` comes
   between the picture and the build.
3. **One look.** When it ends, one `engine_screenshot` with `engine_id` `browser:threejs`. Where no
   page answers it, say so in a few words and go on; do not try again.
4. **One message.** One line on what happened (in the game, how long it took, whether it walks on
   its own skeleton), and two or three next moves in plain words in the same message, such as
   "faster and floatier", "a higher jump", or "the camera closer". No card, and no `engine_call`
   of `game.state` unless the picture looks wrong.

While it builds, the game shows the picture standing in the world, and the person can already
play: say so in one line between the picture and the build's end.

### The picture's rules

The 3D model is built from the picture, and the picture decides how good it is. Draw it to
these rules, whatever they named, described, or brought:

- **One character.** The model is made of everything in the picture; a second figure becomes part
  of the first.
- **The whole body, head to feet.** What is cut off is guessed, and the feet carry the walk.
- **From the front.** The back is inferred from the front, so the front has to be all there.
- **A relaxed A-pose, arms away from the body.** The skeleton is fitted to the limbs it can tell
  apart; arms against the sides fuse to the body and cannot swing.
- **A plain, light background.** It is cut away cleanly; a busy one leaves pieces on the model.
- **Holding nothing.** A sword or a bag fuses to the hand and spoils the run.

A person's own photo, a drawing with a scene behind it, or a busy picture is never built as it is:
it is redrawn as that clean picture, with theirs as the reference.

### When a build does not end in a model

A build that failed or was stopped leaves the picture in the game: say so in a line and offer to
try again. A model that came without its skeleton plays as a figure that slides: say it, and
offer a cleaner picture.

### Tuning

`game_set` changes how the game plays: speeds, jump, gravity, dash, size, camera, and which way
the model faces. Change only the knobs that are what the person asked for ("jump higher and run
faster" is `jumpHeight` and `runSpeed`, nothing else), then answer in one line, speaking of the
feel, never the knob. No screenshot, since how it plays does not show in a still picture; only a
change of size, facing, or camera may deserve one. No card. `null` puts a knob back.

### The world and its look

`game_world` changes the world in one call: the look (sky, light, fog, floor, glow), and things
added, changed (by one id, several, or `all`), or removed; `reset` goes back to the base world.
Base blocks go with a `play` action or own ground.
A restyle ("make it cyberpunk", "night time", "a beach") is one call that sets the look and
recolors what it needs. The message after it is one or two plain sentences on what they will see
and play, with no list and no colors named one by one, such as "It's a neon night now, with a
disco ball spinning over the start. Want neon signs or a synth soundtrack next?" Its tool description lists
every shape and field; the turn's state lists what differs.

- **Change only what was asked.** "Add a disco ball" adds one; it does not recolor the world. A
  world change never touches the character or the tuning.
- **Shapes first.** A disco ball is a mirrored sphere that spins, a neon sign a glowing box, a
  lamp a light, a road or river one `path`; build what shapes can make, at once. A thing given no
  place lands in front of the player. A thing's `at` is the middle of its bottom; near the player
  (within about 6 m) the camera shows about 3 m of height, so hang something overhead at about 2.5
  to 3.5 m, or put it 10 m or more away to go higher. The returned picture is the check.
- The call answers with what the page made of it and a picture of the game: that is your check,
  so take no screenshot and no `game.state` of your own unless it reports a problem, and fix what
  it reports. Where the page saw it, the message says what they will find, not how you checked.

### Animals and scenery, made by the game

A thing with `shape` `animal` is a low-poly creature that walks, runs, and can be brought down:
`species` deer, boar, wolf, fox, rabbit, bear, bird, cat, dog, or zombie; `behavior` wander, stand, flee, or
chase. One with `shape` `scenery` is a tree, pine, rock, bush, grass, flowers, log, stump, fence,
cabin, cactus, mountain, tent, crate, or barrel; `count` and `spread` make a forest of one thing.
Both are instant, so use them before the shelf and before any model. A later model takes a
creature's place under the same id.

### A ready-made model from the shelf

The shelf holds ready-made models from open packs: buildings, trees, rocks, furniture, vehicles,
props. Before building a model of a thing, look on the shelf with `catalog.search` and a word or
two ("oak tree", "crate"), and where a piece fits, put it in with `catalog.add` and its id, giving
it a place and a size where the person said one. It is in the game at once, with its picture in the
library under Ready-made; the call answers with a picture of the game, which is the check.

- **Say it is ready-made.** One line names it as a ready-made piece from its pack, never as
  something you made.
- **Make only what the shelf lacks.** A particular thing (their cat, a car from their photo) or a
  piece the search did not find is built with `game_model.prop`, below. Never build what the shelf had.
- **Its size is its own.** A piece arrives at its model's size in meters, scaled evenly only when it
  would be far too large or too small; a `size` given in the call replaces it.

### A model from a picture

Where shapes cannot make it and the shelf has nothing that fits (a statue of a cat, a particular car),
make one picture of it (`generate_image` to the character picture's rules: one object, whole, from
the front, plain light background) and call `game_model.prop` with its tag, giving it a place and a size
where the person said one ("next to the stairs" is beside the steps `game_world`'s description lists). The picture
stands in the world while the model builds, as with `game_model.character`.

### Rules, behavior, and sound

`game_play.script` writes, replaces, or removes one script by name: plain JavaScript run in the game,
with what it may call and worked examples in
[references/game-scripts.md](references/game-scripts.md). Read it before the first script. Put
what is simply there in the world with `game_world` first; a script is for what reacts or changes
(coins to collect and a score, a goal, a moving platform). The call answers with the problems the
page found in that script: fix the line and write it again.

**A game asked for with music, ambience, or effects has them when it is shown.** Make them with
`generate_audio` (the `studio` skill's `references/sound.md`), keep each in the library, and hand them
to the script in `files` ([game-scripts.md](references/game-scripts.md), "Music from a file"). A game
that is a page of its own rather than this one plays them as the `studio` skill's
`references/page-sound.md` says.

### Sharing

The person shares the game with the Share button at the top of the Screen (a link anyone plays
without signing in, stopped there too). You do not share it; where they ask, point to the button.

## Time

Cards, words, tuning, the world, scripts, and pieces from the shelf take effect at once, and the game runs in the person's tab.
A character usually builds in under three minutes, a model in about one. An Unreal machine runs until stopped (`unreal`, `studio`).

## Where the blocks end

A large scrolling 2D world, pages of menus, or players on other machines: write it as its own page
or program, with the same look, sound, and touch rules, and play it; keep what was made. Two players
share a keyboard here (`game.control`). Never a plain no.
