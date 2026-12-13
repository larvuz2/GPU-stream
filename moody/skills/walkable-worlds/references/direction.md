<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Directing a world

Decide what the place is, in decisions you can test, before any geometry exists. Everything here
is settled on paper or in `plan.mjs`; nothing needs a browser yet.

## A reference the person brought

Look at it as it is: every picture in a PDF, not only its text; in a video, the height the camera
is carried at, how fast it moves, and what changes over time. Keep apart what you see, what its
author says about it, and what you are guessing.

Then write three short lists:

| List | What goes on it | Example, from a photo of a disused glasshouse |
|---|---|---|
| Carry over | Qualities a visitor perceives: light, scale, condition, sound | Light diffused through dirty panes, rust bleeding down white paint, a cold drip |
| Try | Methods worth testing in the build | A canvas texture of grime that thickens toward the ground, a fog that tints with height |
| Keep original | Identities, artwork, logos, text, and any layout the person did not ask to keep | Its owner's signage, its exact plan, its plants' labels |

A specific real place the person wants walked keeps its scale, its landmarks, and the identity they
asked for. A mood board is not that: build new forms that deliver its qualities. Style is a
separate decision. Realism depends on light and matter behaving correctly together; a graphic
or faceted style on a short value scale, flat color, and hard edges chosen on purpose.

## The brief, one page

Commit to each row in words a screenshot or a walk can prove or disprove. Keep it in the project's
notes; show it to the person only where a choice is theirs.

| Decision | A testable answer names |
|---|---|
| Visitor | Who they are, their eye height, what they can do, what they do not know yet |
| Place | Where and when, how it was built, its condition, its footprint in meters |
| Moment | Time of day, weather, the main light, one thing that happened recently |
| Verb | One: explore, find, mend, listen, follow, leave |
| Key view | A near silhouette, a subject at middle distance, a far depth cue |
| Route | Spawn, invitation, threshold, reveal, discovery, return (below) |
| Materials | Five families, each answering light and wear differently |
| Sound | A bed, one nearby source, the cue an action makes, one sound that stops |
| State | What changes, what stays changed during the visit, how a visitor undoes it |
| Limits | Phone and desktop, the 1 MB page, nothing remembered after the visit, how long a walk lasts |

Teach scale in the first 10 to 20 meters with something whose size everyone knows: a door, a
chair, a step. An alien place repeats one familiar proportion or behavior so expectations can form.
A dream place states its rule clearly before it breaks it.

## A sequence in space

Six functions, in order along the route. A single room can carry all six if its middle is screened
from view and the light varies around its walls; a landscape does it with a ridge, a line of trees, and a
clearing.

1. **Arrival.** A readable shape set slightly to one side, and an opening that asks to be
   walked through. Frame one edge with something close, so the first sideways step shows depth. Never open facing a blank wall or
   straight at a sun disk cut by the frame edge.
2. **Invitation.** Past the first choice, a bright patch, a sound, or a shape that repeats.
   Hide every hint and check that the way is still readable.
3. **Compression.** Lower the ceiling, change the floor underfoot, narrow the view, or quiet the
   sound. Keep it physically comfortable: clearance stays above the body's needs.
4. **Release.** Open into deeper space or unexpected light, with something at middle distance so
   the view does not read as a painted backdrop.
5. **Discovery.** An object worth stopping at, which joins two things seen earlier. Make it
   seen from two or more directions of approach.
6. **Return.** Familiar pieces in a new alignment, a shortcut, or a change visible from the spawn.
   In a quiet place it can be the landmark seen from behind.

## Plan to scale

Use the convention the kit uses ([starter.md](starter.md)): Y up, one unit a meter, X east, and
−Z forward at yaw 0. Draw in meters: wall center lines and thicknesses, openings, floor heights,
blockers, door swings, and which side of a control a visitor stands on.

| Body and building | Starting value |
|---|---|
| Eye height | 1.6 m |
| Body radius | 0.3 m |
| Door width | 1.0 to 1.4 m |
| Ceiling | 2.7 to 4 m |
| Table or counter | 0.8 to 1.0 m |
| Reach to use something | 1.6 to 2.2 m from the eye |

Change them when the visitor is not an adult human, and say so in the brief. A passage only twice
the radius wide (0.6 m) admits the body in theory and traps it in practice; leave room to turn and
to steer badly.

Traversal time is route length over walking speed, plus the time spent stopping: a 72 m route at
2 m/s takes 36 s before any stop. A compact first world is a route of 60 to 120 m through three
distinct spaces with a way back.

Name test poses in the plan, each with position, yaw, pitch, field of view, time of day, weather,
and state. Include one that looks away from every reveal. The same poses are reused for every
lighting change, every door, and every count of draw calls, so comparisons stay honest.

## Art direction that survives a moving camera

- **Three value groups, checked in grayscale.** The darkest group still separates a doorway from
  its wall and one floor height from the next. The main highlight keeps texture unless glare is
  the point.
- **One shape at three scales.** A hexagon in a floor tile, a window, and a lantern; the eye reads
  the family as one place.
- **Ranked color.** The large surfaces set the world's palette, a second hue tells zones apart, and one
  scarce accent marks what matters. A glow on every usable object is a choice the fiction has to
  earn.
- **Props in purposeful groups with quiet between.** Density follows a cause: shelter, water flow,
  sunlight, foot traffic, wind. A trace means something when its source can be found.
- **Both orientations.** A phone held upright sees about 30° across with the kit's lens and can
  lose the landmark: the kit has one spawn for both, so choose the yaw that keeps the landmark and
  the way on inside the narrow view, rather than widening the lens.
- **The cover screen is honest.** Where one is needed (audio starts on a gesture), show a real
  frame of the world, one clear way in, and a quiet way to the controls.

## Pictures from `generate_image`

A picture helps in two places: a concept frame to agree on the look with the person, and a
tileable surface to design a canvas texture from or, scaled down, to embed ([construction.md](construction.md), "The
surface pipeline"). Bring a picture you will use in the build to the workspace with
`engine_import` and engine `workspace`. Large sets of images and imported 3D models do not fit a
1 MB page and are not this skill's: the place is built in code.

An image model cannot be trusted for measured geometry, correct normal maps, or lettering that
must be read in the world. Draw signs and labels yourself on a canvas.

**Concept frame**, fill the brackets and cut what does not apply:

> An original place: [place, era, condition]. Seen from eye height [m] at the [threshold], looking
> toward [subject]. Foreground [form framing one side], middle [subject], far [depth cue]. [Time,
> weather]. Light comes from [source] at [direction]. Main materials: [three]. Signs of [recent
> event]. The way forward is visible. No text, people, interface, or border.

**Tileable surface:**

> A flat square sample of [material], [width] m across, seen straight on with even shadowless
> light. Wear from [cause] gathers [where]. Tiles seamlessly left to right and top to bottom.
> Only the surface, edge to edge: no perspective, objects, lettering, frame, or shine.

Check each result before using it: crop it to the true sample, measure the scale against the width
you asked for, and test the seam by tiling it twice. Ask again, or use it only as a loose guide,
when views of one object disagree. For anything that ships in the page, note where it came from and
its pixel size.
