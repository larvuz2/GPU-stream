<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# The draft

The draft is a guide plan: the same plan `cinematic`'s rehearsal renders. It shows where the camera
goes and when things happen, in gray shapes, and nothing about how the film looks. Say that before
it plays.

A plan is JSON in exactly this form. Every field is there in every shot, camera key, object, and
object key, and no other field is:

```json
{
  "title": "The gardener", "fps": 24, "aspect_ratio": "16:9",
  "shots": [{
    "id": "s01", "frames": 96, "action": "The gardener waits at the table, then looks up.",
    "reveal": "Who is there.", "movement": "push in",
    "camera": [
      {"frame": 0, "eye": [0, 1.6, 6], "target": [0, 1.2, 0], "lens": 35, "roll": 0},
      {"frame": 95, "eye": [0, 1.6, 4.5], "target": [0, 1.2, 0], "lens": 35, "roll": 0}
    ],
    "objects": [
      {"id": "gardener", "shape": "person", "color": "#c9a227", "size": [0.5, 1.75, 0.4], "keys": [
        {"frame": 0, "position": [0, 0, 0], "rotation": [0, 0, 0], "pose": "idle", "visible": true},
        {"frame": 60, "position": [0, 0, 0], "rotation": [0, 20, 0], "pose": "turn", "visible": true}
      ]},
      {"id": "potting_table", "shape": "box", "color": "#8a8f98", "size": [1.4, 0.9, 0.7], "keys": [
        {"frame": 0, "position": [0.9, 0, -0.6], "rotation": [0, 0, 0], "pose": "stand", "visible": true}
      ]}
    ]
  }],
  "references": [], "style": "", "continuity": "", "audio": "", "exclusions": ""
}
```

- `frames` is 24 for each second. Keys count from the shot's own start: the first is frame 0, and a
  96-frame shot ends at frame 95.
- `eye`, `target`, `position`, and `size` [width, height, depth] are in meters, `rotation` and `roll`
  in degrees, `lens` 12 to 150 mm, and `color` `#` and six hex digits.
- `shape` is person, box, ball, cylinder, tree, car, or plane. `pose` is stand, walk, run, reach,
  point, crouch, turn, sit, or idle. A thing that is no person has `stand`.
- `action`, `reveal`, and `movement` are never empty. `movement` is a word or two.

- Ground is y 0, the camera looks toward negative z from positive z, so +x is the viewer's right.
- A person is 1.6 to 1.85 tall. A camera 1.5 to 1.6 high is eye level; 0.5 is low.
- Framing comes from distance and lens: on a 35 mm lens in 16:9 a person fills the frame height
  at about 2.9 m and half of it at about 5.8 m.
- Name each object by what it is (`gardener`, `potting_table`); the written camera uses that name,
  and a picture tagged with the same role, or the role followed by a word ("gardener body"), is
  tied to it.
- One or two people and at most a prop or two a shot. Boxes are enough for furniture.
- Keep shots 3 to 6 seconds, one move each, and let the last key be the move's last frame.

Check the shot sheet shot by shot: is the person whole when you meant it, is the entrance from the
side you meant, is the last frame of a move the framing you want to end on?
