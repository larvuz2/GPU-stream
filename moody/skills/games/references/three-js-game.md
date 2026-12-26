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

**Their message names a game** (hunting, a race, collecting, a quest): build it now, ask nothing
first. One line on what they will play, then one `game_world` call with the whole first version;
every action brings its sounds. Where they write in another language, give `play` its words in it
and each target a `label`. A hunting game, to fit to their words:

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
`game_character`.

## Other first versions

The same one call, with these in place of the targets and `play`. Targets are `animal` things,
`scenery` or shapes with `health`, or what a script adds.

| They say | `play` | Targets and place |
|---|---|---|
| Zombies, a survival shooter | `{"action": "pistol", "view": "shoulder", "goal": "clear"}` | `"species": "zombie"`, `"behavior": "chase"`; night sky, `cabin`, `fence` |
| Archery | `{"action": "bow", "goal": "clear"}` | Animals, or discs with `health` |
| A water fight, paintball | `{"action": "water"}` or `{"action": "ball", "color": "#ff3da0"}` | `crate` and `barrel` scenery; `blood` off |
| A wizard | `{"action": "wand", "view": "third"}` | Zombies or wolves |
| Photo safari | `{"action": "camera", "goal": "clear", "view": "first"}` | Animals with `"behavior": "wander"` |
| A race, a quest, collecting | none | Things to collect or reach, and a `game_script` |

## Growing it

One step at a time, each seen before the next. Offer the one that fits in a line.

| Step | How |
|---|---|
| Harder or easier targets | `change` their `health`, `pace`, or `behavior`: `{"id": ["deer-1", "deer-2"], "behavior": "flee"}` |
| The weapon's feel | `play`: `ammo`, `reload`, `cooldown`, `spread`, `damage`, `knockback`, `zoom` (a scope), `auto` |
| Time of day and weather | `look` (sky, sun, fog, ambient) and `play.ambience`: `night`, `wind`, or `rain` |
| Another viewpoint | `play.view`: `first`, `shoulder`, or `third` |
| A score, a timer, waves, a boss | One `game_script` with `onKill`, `every`, `hud`, and `banner` ([game-scripts.md](game-scripts.md)) |
| Blood lighter or gone | `play.gore`: `none`, `little`, `moderate`, or `much`; `play.blood` for its color |
| How they look | `play.outfit`: `hunter`, `soldier`, `explorer`, `villager`, `zombie`, `robot`; then `top`, `trousers`, `boots`, `hat`, `hair`, `skin`, `build` |
| People in the world | `animal` things with `"species": "person"`, an `outfit`, and `color` for the jacket |
| Another language | `play`'s words (`downText`, `scoreText`, `winText`, `fireText`, and the rest), and a `label` on each target |
| Their own creature or prop | A picture, then `game_prop` under the same id as the made one |
| Their own character | `game_character`, then `"view": "third"` to see it |

After a step that changes how it plays, run `game_play` again before saying it works.
