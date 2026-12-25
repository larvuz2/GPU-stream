<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# A camera rehearsal in gray shapes

A rehearsal is a silent video of gray shapes on a grid: where the camera stands and moves, where
each person and thing is, and when each cut and reveal falls. It is a production step, optional,
and never part of preproduction. Make one only when the person asks to rehearse the camera and
the timing, and for a film or a commercial only after the storyboard is approved (development.md),
before the takes; a single directed clip can be rehearsed whenever the person asks for a preview. Introduce it in plain
words before it appears: "Here is a quick camera rehearsal in gray shapes. It shows only where
the camera goes and when things happen, not how the film will look." Use
[directing](directing.md) for the shot language and [WHITEOUT](whiteout.md) for example briefs,
stills, prompts, and repair notes.

## Plan and render

1. Gather the agreed story, any dialogue or text, the duration and frame, `@style`, the locked
   cast and place tags, the approved storyboard panels, and each attachment's role. Call `media_route` with `preview=true` (and
   `developed=true` for a film or a commercial). Summarize style references as the observed
   quality to borrow, such as a low camera, muted daylight, or a slow reveal at a named time.
2. Call `cinematic_guide(action="plan", name=..., brief=..., seconds=..., aspect_ratio=...)`
   with the existing still tags and their roles. Where a planner account is connected, it
   writes the plan. Where none is, write the complete plan JSON yourself, from the
   [sample plan](last-train.json), and pass it as `plan` to the same action, without asking the
   person anything about it.
3. **Review the shot list.** Show a table with shot IDs, frame ranges, camera
   movement, lens, action, and what the viewer learns in each shot. Show any
   dialogue or on-screen text. Ask one focused question in plain language, such
   as "Should we see the figure as the snow clears, or hold the empty view a
   beat longer?" Wait for their answer before rendering. If they delegated the
   plan or already asked you to go on through the shot list, show the table and
   render in the same turn.
4. **Review the rendered rehearsal.** Call `cinematic_guide(action="render", name=..., revision=...)`
   for the current revision. Show the draft MP4 and shot sheet from that revision.
   Check starts, middles, ends, and both sides of the cuts. Ask how it plays
   and give an example of a useful note, such as "In s04, hold the empty view for
   another half-second" or "In s02, keep the traveler on the right." Wait for an
   answer without a countdown. For approval, invite "approved" or
   "approve <revision>" to identify the rendered version. Use the handoff approval
   prompt when confirmation needs to be captured there.
5. Apply notes at the appropriate stage. Use
   `cinematic_guide(action="revise", name=..., revision=..., shot="s04", feedback=...)`
   for a scoped note. Preserve IDs, frame count, and surrounding shots. Preview the
   changed shot, then show the full current revision before asking for approval.
   If a cut moves, check both adjacent shots. Call `review` to find the current
   revision when resuming.
6. After approval of the full current revision, call `cinematic_guide` with
   `action="handoff"`, the approved `revision`, and `approved=true`. Use
   `reference_tags` to map each role to the locked cast, place, and look tags, and carry
   over the person's `model` and `audio` choices. The handoff prepares inputs; the takes
   are then made with the usual generation tools.

Keep the revision, shot IDs, durations, still tags, and generated take IDs
with the edit, and name the revision and shot ID when you apply a note. With the person, say
the note in plain words.

## The appearance comes from the locked look

The cast sheets, faces, location plates, and storyboard panels the person approved are the
appearance references. Make a new still only for a role the rehearsal adds that preproduction has
not covered yet, such as an insert of a story-critical texture or mechanism, with the double
reference (`@style` attached, the look line in the prompt) and the subject's sheet attached for
its close-ups. Give each still a descriptive tag, keep the ordered
role-to-tag mapping with the prompt, and leave the gray shapes out of every appearance still.

Use only relevant, shareable references in a provider call. The planner receives text only:
the brief, the timing, and the role descriptions. Media goes only to the generation call.

## Write the generation handoff

- **Goal** gives the subject, story turn, duration, and delivery frame.
- **References** bind the guide to cuts, framing, camera travel, distance, scale,
  and major beats. Explain any color-coded markers. Bind each still to its
  subject, texture, light, or location. Follow the active endpoint's reference
  capability, order, labels, and duration limits. If a take exceeds its
  limit, split at guide cuts and keep each take's duration and local time ranges.
- **Continuity** preserves subject count, left/right placement, landmarks, scale
  relationships, and the state of any prop that changes during the story.
- **Timed shots** use the approved cut frames and describe what moves, what holds,
  and when the viewer gains new information. The performance can add weight,
  breath, parallax, and natural follow-through within the approved staging.
- **Visual style** describes light, color, material, weather, and camera behavior.
- **Audio** names each beat's lines, effects, and ambience with their timing,
  including a deliberate pause or a delayed arrival. The rehearsal has no sound;
  the take has none only where the person asked for silence.
- **Exclusions and consistency checks** specify the likely failures, such as
  early reveals, an extra cut, duplicate subjects, guide geometry, or watermarks.

Route the actual tags and constraints through the existing generation tools.
Preserve any exact model the person specified. When an endpoint cannot combine
the guide and stills, use the compatible inputs it supports and say in a line
what that changes. The rehearsal's video is a reference clip, so its takes are
made on Happy Wan (`happy-wan`; `model="cinematic"` with the clip goes there by
itself), which takes a supported native ratio and 2–45 whole seconds. Follow the handoff's segment ranges for a longer guide and
its hold and trim instructions for a fractional duration. Check audio,
geometry, duration, and each repaired join in the export.

## Draft, repair, and deliver

Make the smallest useful draft first, commonly 480p if the chosen endpoint
supports it. Check the result against the guide for beat timing, continuity,
silhouettes, and cut frames. Use `cutroom inspect` and listen or get the
person's audio judgment where audio matters. A single failed shot can usually
be replaced independently.

- For an early reveal, route a short first/last-frame generation if supported.
  Set a clean beginning and a revealed endpoint, hold the camera and foreground,
  and describe the order and timing of what emerges between them. Keep the
  approved soundtrack if the change is visual.
- For a blocked movement or timing change, revise the guide for that shot,
  export a shot-only motion reference, and carry its continuity stills into a
  short replacement. Rebase endpoint reference numbers for this call. Keep
  earlier takes so the failed revision can be compared and reverted.
- For an existing cut, use `shot_redo` for a new performance, `shot_dialogue`
  for a supported line change, or `cutroom edit` for the local replacement and
  track adjustments. Check both joins and recheck the final total duration.
  Grade, grain, captions, and sound can be finished in the edit.

Lock the edit and inspect the final export. Upscale an approved timeline if it
meets delivery needs. Review performance and continuity again after any fresh
high-resolution generation.
