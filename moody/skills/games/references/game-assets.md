<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Game assets

Characters, props, and textures for a game made elsewhere. What they need first decides the tool,
so the opening asks that.

## The opening card

A message that names the asset gets its first picture in this reply, with no card. Where it names
none, one line ("Assets for your game. What do you need first?"), then:

```json
{
  "title": "What do you need first?",
  "components": {"type": "pick", "id": "asset", "columns": 2, "options": [
    {"value": "character", "label": "A character", "note": "Modeled, rigged, and animated"},
    {"value": "prop", "label": "A prop", "note": "A thing to hold or place"},
    {"value": "texture", "label": "Textures or materials", "note": "Surfaces that tile"},
    {"value": "set", "label": "A set of pieces", "note": "Walls, rocks, trees that fit together"}]},
  "instant": true,
  "waits": true
}
```

It answers `{"asset": "character"}`, `"prop"`, `"texture"`, or `"set"`.

| The answer | Where it goes |
|---|---|
| `character` | A picture drawn to the rules in this skill's "The picture", then a 3D model from it (`fal_models` for image-to-3D, run with `fal_run`), finished in Blender (the `blender` skill). |
| `prop` | Pictures of it first, then a model from the one they pick, finished in Blender. |
| `texture` | TextureCraft for a surface from a picture, MaterialCraft for a full material. |
| `set` | One picture of the pieces together, then each piece as a prop, at one scale. |

Ask which engine the assets are for (Unity, Unreal, Godot, or the web) in one line before the
first export: it decides the file format and the scale.
