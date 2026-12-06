<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Three.js game

A game that plays in the person's browser from the moment the project exists. What makes it theirs
is the character, so the opening asks for it; the skill's "A Three.js game" has the rest.

## The opening card

One line ("It's already playable. Who do you want to play as?"), then:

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

It answers `{"who": "..."}` and the entry the upload made, if any. Either way, the next turn is
one picture drawn to the model's rules, from their words or redrawn from their picture, and
`game_character` on it right after.
