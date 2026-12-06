<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Unreal Engine game

A bigger game, in Unreal Engine on a cloud machine. Where it starts decides the first step, so the
opening asks that; the `unreal` skill has everything after.

## The opening card

One line ("An Unreal game. Where does it start?"), then:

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
"A new project". Either starts a machine, priced by the minute: say so before you start it.
