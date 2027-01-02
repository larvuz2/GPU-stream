<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Three.js game

A game that plays in the person's browser from the moment the project exists. The first reply
leaves a first playable version of what they asked for on the Screen; anything to ask comes beside
it.

## The opening card

**Their message names a game** (any game): build it now, ask nothing first. One line on what they
will play, then one `game_world` call with the whole first version: world, `play`, things, and
`scripts`, pretty from the start (a backdrop, lights, one detail). Where they write in another language, give words in it.

**Turn any game into blocks:** name what the player does every few seconds, the camera
(`play.view`), the movement (`play.move`), the goal, the danger, the reward, and the sound. Then take
each verb's blocks:

cast or fish (`action: "cast"`, `water`, `fish`); drive or race (`move: "drive"`, `ride: "car"`,
a `path` road, rivals that `follow` it); jump and climb (`view: "side"`, boxes, `onCollide`); match, stack,
or solve (`view: "top"`, `move: "none"`, `tile`, `onDrag`, `onTap`); defend (a `path`, `follow`, `onTap`
to build); grow or trade (`onTap`, `after`, `button`, `stat`); dodge and shoot (`view: "fixed"`,
`move: "fly"`, `fling`); talk (`dialog`); take turns or share a keyboard (`dialog`, `control(2)`);
keep a beat (tiles that `slide`, `onKey`).

Anything with rules needs a script: read [game-scripts.md](game-scripts.md) first. A hunt needs none
(below), and every action brings its sounds. A hunting game, to fit to their words:

```json
{"remove": ["all"],
 "look": {"ground": "grass", "floor": "#5e7d34", "floorSize": [160, 160], "sky": "#5f93d6", "fog": 130},
 "play": {"action": "rifle", "view": "first", "goal": "clear", "ambience": "forest", "gore": "much"},
 "add": [
  {"id": "pines", "shape": "scenery", "kind": "pine", "at": [0, 0, 40], "count": 60, "spread": [150, 90]},
  {"id": "trees", "shape": "scenery", "kind": "tree", "at": [0, 0, 20], "count": 45, "spread": [120, 110]},
  {"id": "grass", "shape": "scenery", "kind": "grass", "at": [0, 0, 14], "count": 240, "spread": [55, 55]},
  {"id": "rocks", "shape": "scenery", "kind": "rock", "at": [0, 0, 20], "count": 18, "spread": [70, 60]},
  {"id": "hills", "shape": "scenery", "kind": "mountain", "at": [-20, 0, 96], "size": [80, 24, 34]},
  {"id": "deer-1", "shape": "animal", "species": "deer", "at": [-2.5, 0, 14]},
  {"id": "deer-2", "shape": "animal", "species": "deer", "at": [5, 0, 22]},
  {"id": "boar-1", "shape": "animal", "species": "boar", "at": [8, 0, 16]},
  {"id": "rabbit-1", "shape": "animal", "species": "rabbit", "at": [1.5, 0, 9]}]}
```

Then one `game_play`, fix what it reports, and say in a line how to play it and the next step.

**Their message names no game** ("a game", a character, a look): do what it does say; the stand-in
is already playable. Then one line ("It's already playable. Who do you want to play as?") and:

```json
{
  "title": "Who is your character?",
  "components": {"type": "stack", "children": [
    {"type": "field", "id": "who", "label": "Name them or describe them",
     "placeholder": "A fox in a red scarf, a tin robot, my dog Biscuit", "lines": 2},
    {"type": "upload", "id": "picture", "label": "Or a picture of them", "accept": "image", "section": "Characters"}]},
  "submit": "Make them",
  "waits": true
}
```

It answers `{"who": "..."}` and any upload's entry: draw one picture to the model's rules, then
`game_model.character`.

## Other first versions

A pairs game is a different world and the same call: `look` with a plain floor, `play`
`{"view": "top", "move": "none", "span": 10}`, no things, and one script that adds 16 face-down
`tile` things with icons, turns two with `onTap`, counts turns with `stat`, ends with `win` or
`lose`, and has a `solve`.

**A game the blocks do not fit** (a large scrolling 2D world, a text adventure, a board mostly
of menus, players on other machines): write it as its own page or program with the same look, sound,
and touch rules, check it by playing it, and keep what was made. Never refuse it, and never bend the
blocks until they break.

The same one call, with these in place of the targets and `play`. Targets are `animal` things,
`scenery` or shapes with `health`, or what a script adds.

| They say | `play` | Targets and place |
|---|---|---|
| Zombies, a survival shooter | `{"action": "pistol", "view": "shoulder", "goal": "clear"}` | `"species": "zombie"`, `"behavior": "chase"`; night sky, `cabin`, `fence` |
| Archery | `{"action": "bow", "goal": "clear"}` | Animals, or discs with `health` |
| A water fight, paintball | `{"action": "water"}` or `{"action": "ball", "color": "#ff3da0"}` | `crate` and `barrel` scenery; `blood` off |
| A wizard | `{"action": "wand", "view": "third"}` | Zombies or wolves |
| Photo safari | `{"action": "camera", "goal": "clear", "view": "first"}` | Animals with `"behavior": "wander"` |
| A race, a board, a platformer, a farm | by the verb table above | Things and one script |

## Growing it

One step at a time, each seen before the next. Offer the one that fits in a line.

| Step | How |
|---|---|
| Harder or easier targets | `change` their `health`, `pace`, or `behavior`: `{"id": ["deer-1", "deer-2"], "behavior": "flee"}` |
| The weapon's feel | `play`: `ammo`, `reload`, `cooldown`, `spread`, `damage`, `knockback`, `zoom` (a scope), `auto` |
| Time of day and weather | `look` (sky, sun, fog, ambient) and `play.ambience`: `night`, `wind`, or `rain` |
| Another viewpoint | `play.view`: `first`, `shoulder`, `third`, `top`, `side`, or `fixed` |
| A score, a timer, waves, a boss | One `game_play.script` with `onKill`, `every`, `hud`, and `banner` ([game-scripts.md](game-scripts.md)) |
| Blood lighter or gone | `play.gore`: `none`, `little`, `moderate`, or `much`; `play.blood` for its color |
| How they look | `play.outfit`: `hunter`, `soldier`, `explorer`, `villager`, `zombie`, `robot`; then `top`, `trousers`, `boots`, `hat`, `hair`, `skin`, `build` |
| People in the world | `animal` things with `"species": "person"`, an `outfit`, and `color` for the jacket |
| Another language | `play`'s words (`downText`, `scoreText`, `winText`, `fireText`, and the rest), and a `label` on each target |
| Their own creature or prop | A picture, then `game_model.prop` under the same id as the made one |
| Their own character | `game_model.character`, then `"view": "third"` to see it |

After a step that changes how it plays, run `game_play` again before saying it works.
