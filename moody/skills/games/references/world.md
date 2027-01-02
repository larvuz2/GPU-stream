<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# World

A place to explore, built as an Unreal level on a cloud machine. The place decides everything, so
the opening asks what it is, and pictures of it come before any machine.

## The opening card

A message that names the place gets the three pictures below in this reply, with no card. Where it
names none, one line ("A world to explore. What kind of place?"), then:

```json
{
  "title": "What kind of place?",
  "components": {"type": "pick", "id": "place", "columns": 2, "options": [
    {"value": "nature", "label": "Wild nature", "note": "Forest, coast, mountains"},
    {"value": "city", "label": "A city", "note": "Streets, rooftops, a town"},
    {"value": "inside", "label": "Indoors", "note": "A house, a castle, a station"},
    {"value": "fantasy", "label": "Somewhere unreal", "note": "Another planet, a dream"}]},
  "instant": true,
  "waits": true
}
```

It answers `{"place": "nature"}`, `"city"`, `"inside"`, or `"fantasy"`. Their own words in place
of a click are the brief.

Then three pictures of the place, each a different idea of it, made with `generate_image`, before
any machine starts. The one they pick is the reference the level is built to, by the `unreal`
skill's "A new game" from the `third-person` template, so they can walk the place, and shown with
its flythrough.
