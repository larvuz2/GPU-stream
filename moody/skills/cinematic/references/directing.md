<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Direct the rehearsal

Start with what the viewer learns and when. Give the reveal time to establish
the ordinary view, change it, and let the viewer register the discovery. A
silent rehearsal should communicate this with shapes and cuts alone.

## Brief to shot table

Give the planner one or two sentences for the idea, time and place, weather,
the real dimensions of key subjects, requested duration, frame, and desired
shot count. Describe staging or pacing references in concrete terms. Request
a whole-frame start and end, camera location and target, lens, movement,
action, and the new information in each shot. At 24 fps, a 25-second plan is
exactly 600 frames. Write ranges with an exclusive end and give the first
frame of the following shot the same number as that end.

| Shot | Frames | Lens and move | Screen action | Viewer learns |
|---|---:|---|---|---|
| s01 | 0–48 | 34 mm gentle push | Traveler and bag on screen right, open platform on left | She is alone |
| s02 | 48–72 | 65 mm locked, near the bag | Her hand closes on the strap as a light crosses behind her | Something has arrived |

The plan settles geometry and timing with simple shapes, so its cells are short. The take made
from it is written in full, each shot with its frame in planes and its living world
([shot writing](shot-writing.md)).

Check that a crew could put the camera where the plan places it. Keep screen
direction and eyelines consistent. Add a familiar prop at a known size when
a subject needs scale. Leave clear space for motion to enter. Use contrast and
color to distinguish overlapping forms at thumbnail size. In a tight shot,
keep a stable edge in frame so the eye understands how far the camera moves.

## Translate actions into the plan

Use simple objects and sparse keyframes. Position is in meters, Y points up,
and an object's position is its bottom center. Give objects stable IDs and
full dimensions. Camera keys have an eye, a target, a lens in millimeters,
and roll in degrees. The lens range is 12–150 mm on a 36 mm gate along
the frame's long dimension. Keep the camera apart from its target. Review
the shot after a lens change while keeping the
camera path fixed, then adjust camera position separately if parallax or
coverage also needs work. A static object can use one key. For a moving one,
estimate where it is at the start, on the beat, and at the end. Include a
hold by repeating its pose and position at both ends of the hold.

Keep the main mass of a subject and fast details independent. A smaller
contrasting marker can track the direction of a glance while the head holds,
then the head can follow. Use separate keys for visibility when the timing
of an appearance matters. State the intended gradual reveal in the shot's
action and handoff when the final weather, reflection, surface, or performance
calls for more than the rehearsal can express. Bake neither captions nor
reference sheets into the guide.

A local plan uses the same strict JSON as the planner. See the
[three-second traveler example](last-train.json). It contains the
title, `fps` (24), `aspect_ratio`, `shots`, `references`, `style`,
`continuity`, `audio`, and `exclusions`. A shot contains its `id`,
`frames`, `action`, `reveal`, `movement`, `camera`, and `objects`.
Camera keys use `frame`, `eye`, `target`, `lens`, and `roll`.
Objects contain `id`, `shape`, `color` (`#RRGGBB`), `size`, and
`keys` with `frame`, `position`, `rotation`, `pose`, and `visible`.
Keyframe indices are shot-local, start at 0, and increase within the shot.
A shot can have up to 32 objects and each track can have up to 16 keys.
Supported shapes are `person`, `box`, `ball`, `cylinder`, `tree`,
`car`, and `plane`. Pose names are `stand`, `walk`, `run`, `reach`,
`point`, `crouch`, `turn`, `sit`, and `idle`. Each reference has a
`role`, `description`, and `tag`. An empty tag leaves a still to source.
Use 1–48 shots and a total of 1–4,320 frames. Choose 9:16, 16:9, 1:1,
4:5, or 21:9 for the guide's aspect ratio. The validation errors give
the path of any field that needs correction.

## Review one thing at a time

Save the baseline revision. Preview the hardest shot, inspect its beginning,
middle, and end, and compare both sides of its surrounding cuts. Watch for a
clipped subject, ambiguous silhouette, unclear travel direction, or an early
reveal. Give a note in terms the frame can prove.

> In s02, double the traveler's screen height, keep her low on the right, and
> let the left half stay empty after the train light passes. Keep the cut frames.

A camera note may change angle and lens together to preserve perspective or
scale. A silhouette note may need a brighter marker, more space between two
objects, or a camera that briefly sees both. Review the new render against
the baseline, then export the full guide. Preserve the shot table, MP4, sheet,
and revision together, and distinguish time spent planning and reviewing
from time spent exporting when reporting performance.

Use the shot sheet first. If the rendering available in the conversation
leaves a question open, the workspace's optional `cutroom guide render`
passes can isolate it. Use `--pass wire` to see overlapping edges,
`--pass clean` to see the set without people, `--pass depth` for near-far
separation, and `--pass ids` for occlusion and silhouette. Use the standard
guide pass for the stage review and generation handoff.
