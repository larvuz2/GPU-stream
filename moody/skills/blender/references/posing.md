<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Posing a figure

Two routes, both `selkies-modal-pose-tool` on your `workspace`, never your own Euler angles: from
words (below), and like a reference picture or video (the rest of this page).

## From words or a name

"Sitting on the floor hugging one knee", "mid-sprint", "a wave", "make the dog sit". Works on any
humanoid or four-legged model, whatever its bones are called; a model with no rig is given one (no
fingers): from the joints its script named (`k.joints`, [assets.md](assets.md)), else guessed from its
parts. Hard parts stay rigid, and the posed copy holds them as plain meshes. Seconds a step.

Loose clothes, capes, long hair, and beards drape: a skirt lies over the thighs when it sits, a cape
streams back in a sprint, a beard rests on the chest. `k.hard(part)` keeps one rigid, `k.soft(part)`
loosens one. A free hand that a skirt would cover rests on the cloth instead.

Look at the sheet. `broken` in the answer means a part came away, stretched, or stands far off: do what `fix` says and
pose again, never hand that over. A kit model is shown in its own materials.

```bash
selkies-modal-pose-tool pose hero.blend wave sit_chair          # several poses: one sheet
selkies-modal-pose-tool pose hero.glb '{"pose": "wave", "head": {"look": "up left"}}'
selkies-modal-pose-tool pose hero.blend walk step2.json --loop 1.2    # a loop, also a .glb
```

Names (two legs): stand, t_pose, relaxed, wave, point, hands_on_hips, arms_crossed, cheer, walk,
sprint, jump, crouch, kneel, sit_chair, sit_floor_hug_knee, bow, think, fight, hold, carry, read,
drink, play, curtsy, guard. Four legs: stand, sit,
lie, walk, run, play_bow, beg, leap. A name is a place to start: write the words as a table over the
nearest one, saying only what differs.

```json
{"pose": "stand",
 "hips": {"height": 0.6, "forward": 0, "side": 0, "lean": 20, "roll": 0, "turn": 0},
 "torso": {"bend": 15, "side": 0, "twist": 30},
 "head": {"look": "up left"},
 "weight": "left",
 "left_hand": {"to": "right_shoulder", "shape": "fist", "palm": "down", "elbow": "out"},
 "right_hand": {"at": [0.4, 0.2, 0.5], "shape": "open"},
 "right_foot": {"at": [0.1, 0.3, 0], "turn": 15, "point": 20, "knee": "out"}}
```

`hips.height` is a share of standing height. A hand's `at` is `[out, forward, up]` from its shoulder in
arm lengths, a foot's from the floor under its hip in leg lengths. `to` takes head, face, chin,
forehead, ear, chest, belly, shoulder, elbow, hand, hip, thigh, knee, ankle (with `left_` or `right_`),
or floor. Shapes: relaxed, open, fist, point, hold, grip, peace, thumbs_up. Angles are degrees; bend,
lean, and nod go forward, the rest to the character's left. `"air": true` leaves it off the floor,
`"seat": true` says something holds it. A four-legged pose has `body` (height, pitch, roll), `head`,
`tail` (lift, sway), and `front_left` and its three like (`at`, `fold`).

### Sitting on things and holding them

`--seat` sets the figure on a thing, `--hold` puts one in its hands (once per thing). Each is a file
of its own or a part's or group's name in the figure's file. Both count for every pose of a call, so
pose the standing picture in its own.

```bash
selkies-modal-blender-tool run scripts/wizard.py   # the figure, with k.joints and k.finish("wizard")
selkies-modal-blender-tool run scripts/stump.py    # its own script, on the floor, k.finish("stump")
selkies-modal-blender-tool run scripts/book.py     # k.finish("book")
selkies-modal-pose-tool pose wizard.blend read --seat stump.blend --hold book.blend
```

The posed `renders/pose/wizard-read.blend` holds figure, seat, and book; deliver it, and for a game
`selkies-modal-blender-tool convert renders/pose/wizard-read.blend wizard.glb`.

Build a thing as it is used, facing -Y. A seat is its largest level surface; `seat_fits_m` in the
answer is the height at which the feet rest flat, `seat_m` the one it has. Name the part a hand takes
`Grip` or `Handle`. A sword, staff, or torch stands upright, grip low; a book lies open and flat; a
guitar stands on its end, front -Y. A shield takes the left arm, else the first thing the right hand:
`--hold sword.blend:right`, `:left`, `:both`. `hands_m` says where the hands are, in meters, to build
a thing to them. A held thing is moved to the hands, never scaled.

The answer gives each pose's checks in words (clipping, joints, reach, balance, floor) and a sheet from
the front and three quarters. Look at it, change the table where it reads wrong, and show it. It writes a
posed `.blend` in `renders/pose/`, never the file it read.

# Posing like a reference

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
muted: check the mesh follows, and say so if it does not. A file with no armature is rigged by `pose` alone;
the reference route needs a rig, so run `pose FILE stand` first and give it the file that writes.
