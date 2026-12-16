<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# WHITEOUT worked example

Chase AI's WHITEOUT uses empty space, weather, and scale to turn a quiet view
into a discovery. Apply its decisions to the person's own subject. The complete
original 12-shot benchmark brief, revision, nine still prompts, video prompt,
and both repair prompts are in the pinned example. [Original WHITEOUT prompt library](https://github.com/cth9191/cpp-motion-guide/blob/59217c675c8528a8ebcd5c2c71b4d9f5f5cad00d/WHITEOUT.md)

## Plan the scene

> Rehearse a silent 25-second, 16:9 film at 24 fps. A solitary figure sits beside
> a dark wreck on a frozen lake and looks into the storm. Establish the wreck
> on screen right and leave open snow on the left. Use the wreck as a fixed scale
> marker. As the weather clears, reveal a distant eye that dwarfs the wreck.
> Keep the camera low and locked through the reveal, then return to the same
> view for the first movement of the eye. End across the lake, holding on
> the widest view.

Use distinct graybox colors for ice, wreck, subject, eye, iris, and small warm
light. Give the iris separate keys so it can dart before the head turns. Keep
the landmark fixed and show the immense subject in pieces until the shore
view. The following are whole-frame ranges for the final 11-shot edit, with
the end of each range exclusive. Use those ranges for the final edit. The separate benchmark and repair
examples have their own timing.

| Shot | Frames | Lens | Rehearsal action |
|---|---:|---:|---|
| s01 | 0–68 | 100 mm | Hold close on the amber visor as a silhouette crosses its reflected light |
| s02 | 68–128 | 70 mm | Creep along the ice with figure and wreck right, snow open left |
| s03 | 128–160 | 20 mm | One metal link drops and comes to rest |
| s04 | 160–211 | 40 mm | Locked low view, empty snow first, then edge, red fibers, and pupil |
| s05 | 211–231 | 100 mm | Tight profile, chin lifts and holds |
| s06 | 231–286 | 40 mm | Match s04 framing, a silhouette crosses, gaze leads the head |
| s07 | 286–339 | 22 mm | Low tilted view as snow falls away and a limb emerges |
| s08 | 339–392 | 24 mm | Travel behind the aircraft, keep the outline and gap visible |
| s09 | 392–413 | 38 mm | Track beside the nearest vehicle through the haze |
| s10 | 413–471 | 38 mm | Tilt up as the column comes into view and the gaze turns |
| s11 | 471–600 | 85–74 mm | Slow shore pullback, then hold on the final widest frame |

To tighten the establishing and shore shots, protect the wreck's placement
and retain the open left side while increasing the traveler or creature's
screen height. To sharpen an aircraft's silhouette, increase contrast and
keep recognizable wing and tail shapes visible. Check the gap in the chase
shot. Review changed shots before the whole sequence. Keep later cut points
unchanged unless the user's note changes their timing.

## Build the stills in a deliberate order

| Role | What the still establishes |
|---|---|
| Creature sheet | Same body in full front and side views at equal scale, plus an eye close-up. Pale, folded skin and one dark red iris. |
| Figure sheet | Same costume from front and back and in a close portrait, with ivory mask, asymmetric shoulder marks, and consistent materials. |
| Visor insert | Use the figure sheet to match the mask and amber glass. Preserve the left-facing profile, frost, chipped paint, and a tiny warm reflection. |
| Wreck and empty snow | Low 40 mm view across the ice, fixed wreck on the right and empty space on the left for the reveal. |
| Loose link | Same wreck steel at boot level, with a single hanging link and room to see it fall. |
| Far shore | One specific wide frame, with the distant subject, tiny orange light, dark vehicles, and a break in the sky. Use an approved draft frame when it already has the desired view. |
| Low wreck view | Tilted near foreground with enough separation for a distant form to emerge. |
| Near vehicle | Low side view with dark edges, tracks, snow, and the agreed material palette. |
| Vehicle column | Repeat the vehicle design at diminishing scale, with haze preserving depth. |

Reuse the minimum continuity stills per take. Tag them in the project library
and bind each to its role at handoff. Keep the guide separate from the reference
still prompts.

## Prompt and repair

Use the guide for cuts, lens changes, camera placement, movement, scale, and the
timed appearance of the eye. Use the stills for identity and snowy daylight.
Specify natural movement within that staging. Pair the cut timings with sparse
audio cues such as wind, a delayed engine sound, the single metallic clink, and
a wide-view perspective where the sound recedes. Preserve one figure and one
creature, the fixed wreck, and the same landmark through repeated angles.

If the eye appears too soon, generate a short replacement with the empty view
as first frame and the revealed view as last frame, on an endpoint with both
inputs. For a three-second take, hold empty snow for a second, reveal the rim,
iris, and pupil over the next second and a half, and hold for the final half
second. Lock the foreground and camera. Fit the approved segment into s04
and keep the approved audio. Check both cut joins for jumps in framing or light.

If the ending needs a different performance, use a standalone six-second
guide for a continuous pullback, plus the approved shore still in that call's
first image slot. For example, a glance at 1.75 seconds, another at 3.25,
and eye contact at 5.00. Each glance can move over three or four frames with
stillness between them, while the head holds and the camera eases to rest.
Review the replacement separately, fit it to the approved edit, then watch
the entire ending in context.

The upstream timing comparison measured a prepared Windows C++ workflow against
specific Three.js and Blender setups. The totals included authoring and revision
and excluded video generation. Treat them as results for that setup when
choosing where to spend iteration time. [Upstream benchmark and method](https://github.com/cth9191/cpp-motion-guide/blob/59217c675c8528a8ebcd5c2c71b4d9f5f5cad00d/BENCHMARK.md)
