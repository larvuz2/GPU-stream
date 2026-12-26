<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Posing a character like a reference

"Pose my character like these pictures", "same camera, transparent render". The character is rigged (a
`.blend`, `.glb`, `.gltf`, or `.fbx`), and the reference is a picture, a turntable video, or both. Use
`selkies-modal-pose-tool` on your `workspace`, never your own Euler angles and never a random search on
a silhouette. Each command takes seconds to a minute or so, never writes the file it reads, prints one
line of JSON, and draws a picture (`picture`). Show each picture as it arrives: the person sees the work
get closer.

```text
preview("workspace", path=<picture>, caption="…", step: true, look: true)
```

## The order

1. **Put the files in the project's folder** and run every command from there. Results land in
   `renders/pose/`.
2. **Look for the pose in their files first.** Give every file that may hold it: the rigged file first,
   then GLBs and FBXs with animations.

```bash
selkies-modal-pose-tool poses hero.blend anim.glb --reference target.png
```

   It numbers every animation's first, last, and farthest frame, the rest pose, and the saved pose, seen
   from the file's camera. Show the sheet. If one is the pose or nearly, say which and start there
   (step 6 with `--start "<its label>"`). An animation's last frame is often the answer. A pose from
   another file needs that file named again to `solve` and `camera`: `--with anim.glb`.
3. **Read the rig and the reference.**

```bash
selkies-modal-pose-tool rig hero.blend
selkies-modal-pose-tool reference target.png
selkies-modal-pose-tool reference target.png --at head=1100,200 hand.L=1300,990 hand.R=760,260 foot.L=1310,1270 foot.R=850,1170
```

   `rig` says which bones are what, which are hair or cloth (never posed), and where the character's left
   falls in the picture. `.L` and `.R` are always the character's own sides. The first `reference` draws the
   picture under a grid in its own pixels; the second draws large crops of the head, hands, and feet. Look
   at them and read the coordinates off.
4. **Write the marks** (`marks.json`, in the reference's pixels): every joint you can see or place with
   confidence, the guessed ones in `hidden`, and the directions and hand shapes you see.

```json
{"points": {"head_top": [1105, 95], "nose": [1010, 260], "chin": [1040, 320], "neck": [1085, 360],
            "pelvis": [1150, 690], "shoulder.L": [1270, 390], "elbow.L": [1340, 700], "wrist.L": [1320, 960],
            "hand.L": [1300, 1010], "hip.L": [1240, 700], "knee.L": [1330, 1190], "ankle.L": [1340, 1225],
            "toe.L": [1290, 1320]},
 "hidden": ["knee.L"],
 "faces": {"palm.R": "camera", "palm.L": "down", "toe.R": "picture_left"},
 "in_front": [["hand.L", "shin.L"]],
 "fingers": {"L": "relaxed", "R": "open"},
 "views": [{"frame": 30, "of": 120, "same_as_reference": 0, "picture": "f30.png",
            "points": {"pelvis": [0, 0], "knee.L": [0, 0]}}]}
```

   Mark both sides. Directions are `camera`, `away`, `up`, `down`, `picture_left`, `picture_right`. Hands are
   `open`, `relaxed`, `fist`, `point`, `grip`, `peace`, or `thumbs_up`.
5. **Give it depth.** One camera cannot tell toward from away, and a solve from it can look right and be
   wrong. Where one part crosses another, say which is nearer in `in_front` (a hand with no mark in
   `hidden` is taken as fully in view). With a turntable, take the frame that looks like the reference and one a quarter turn on
   (`ffmpeg -i turn.mp4 -vf "select=eq(n\,30)" -frames:v 1 f30.png`), mark the same joints on it, and add it
   to `views`. With a depth picture, add `--depth depth.png` (`"depth_encoding": "srgb"` in the marks if it
   was saved as an ordinary picture, not raw data). Give both when both exist.
6. **Solve.**

```bash
selkies-modal-pose-tool solve hero.blend --reference target.png --points marks.json --depth depth.png
```

   It starts from the best pose the files hold, moves only what is marked, keeps every joint inside its
   limits and out of other parts, turns the head, hands, and feet to the reference's outline (a mark may
   give a few pixels for it), leaves hair and materials alone, mutes the animation that would override the pose (kept in the
   file), and writes `hero-pass-1.blend` with a sheet: reference, pose, overlay, the head, each hand, each
   foot, and the pose from another side. `progress` is the passes side by side.
7. **Look, then speak.** Look at the sheet yourself, every zoom and the side view. Read `per_part_px`,
   `silhouette_differs_percent`, `directions_off_degrees`, `clipping`, `hidden_in_pose`, `past_limits`, and `warnings`. A small
   pixel number with a zoom that looks wrong is wrong.
8. **Show the person after every pass** and say in a line which part is still off.
9. **At most three passes on your own**, the worst part first. Correct that part's marks and solve from the
   last pass with `--parts` (`torso`, `head`, `left_arm`, `right_arm`, `left_leg`, `right_leg`):

```bash
selkies-modal-pose-tool solve renders/pose/hero-pass-1.blend --reference target.png --points marks.json --parts right_arm
```

10. **When the person says a part is wrong, touch only that part.** Fix its marks, direction, or hand shape
    and solve with `--parts` for it alone. When words do not settle it, show the zooms as a card
    (`show_ui`) and ask them to pick the wrong one or point at where the joint belongs.
11. **Hand over** the last pass's `.blend` and the transparent PNG. Look at it before you say anything.

```bash
selkies-modal-pose-tool final renders/pose/hero-pass-2.blend
```

## Camera

The file's camera is used when it has one. Where the reference was taken from another, fit it from the
marks on the closest pose, before solving:

```bash
selkies-modal-pose-tool camera hero.blend --reference target.png --points marks.json --fit
```

It keeps the camera for the steps that follow and draws reference, pose, and blend. A fitted camera is an
estimate: say so, and check the overlay.

## Never

- Delete an animation, an action, or a constraint to make a pose stick: `solve` mutes them and keeps them.
- Replace a texture or a material to change a color: shift it in the shader (a Hue/Saturation node after
  the texture), which keeps its gradients and detail.
- Move hair, cloth, or face bones to chase an outline.
- Say the pose matches without having looked at the final render.

## When it cannot

A control rig (the JSON warns of constraints on body bones) is posed on its bones with those constraints
muted: check the mesh follows, and say so if it does not. A rig with no armature cannot be posed: say what
is missing and offer to add a skeleton (`animation.md`).
