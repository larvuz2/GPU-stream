<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Unreal Engine game

A bigger game, in Unreal Engine on a cloud machine. The `unreal` skill has everything past the
opening.

## The opening card

A message that names a game and no repository or project of theirs starts it now, from the
template that fits (the `unreal` skill, "A new game"), saying in one line what they will see and
that a machine is starting. Only where their words leave open whether it is their own game, one
line ("An Unreal game. Where does it start?"), then:

```json
{
  "title": "Where does the game start?",
  "components": {"type": "pick", "id": "start", "columns": 2, "options": [
    {"value": "repository", "label": "Our repository", "note": "A game on GitHub already"},
    {"value": "template", "label": "A template", "note": "Third person, first person, and more"}]},
  "instant": true,
  "waits": true
}
```

It answers `{"start": "repository"}` or `"template"`. A repository is the `unreal` skill's
"Bringing in their game"; the project links it in the Environment panel first. A template is its
"A new game". Either starts a machine: say so before you start it.
