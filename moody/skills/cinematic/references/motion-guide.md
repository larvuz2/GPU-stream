<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# A motion guide before a generated film

Use this loop for a cinematic production whose framing, movement, cuts, or reveal
benefits from a rehearsal. Start planning as soon as the brief is clear. The
first deliverable is a timed shot table, a silent C++ video of the blocking,
and a shot sheet for review. Use [directing](directing.md) for the shot language and
[WHITEOUT](whiteout.md) for example briefs, stills, prompts, and repair notes.

## Plan and render

1. Gather the story, any dialogue or text, requested duration and frame, and each
   attachment's role. Ask `media_route` to choose the production path. Summarize
   style references as the observed quality to borrow, such as a low camera,
   muted daylight, or a slow reveal at a named time. Keep people, objects, and
   places already established in the project.
2. Call `cinematic_guide(action="plan", name=..., brief=..., seconds=..., aspect_ratio=...)`.
   Include existing still tags with their roles. Planning uses the person's connected
   ChatGPT Astra model when available. If access is unavailable, explain the reason
   and offer to author the plan in the workspace with their explicit opt-in.
   Use the [sample plan](last-train.json) as a template, then pass your validated
   JSON as `plan` to the same action.
3. **Review the shot list.** Show a table with shot IDs, frame ranges, camera
   movement, lens, action, and what the viewer learns in each shot. Show any
   dialogue or on-screen text. Ask one focused question in plain language, such
   as “Should we see the figure as the snow clears, or hold the empty view a
   beat longer?” Wait for their answer before rendering. If they delegated the
   plan, requested a preview, or already asked you to proceed through the shot
   list, show the table and render in the same turn.
4. **Review the rendered guide.** Call `cinematic_guide(action="render", name=..., revision=...)`
   for the current revision. Show the draft MP4 and shot sheet from that revision.
   Check starts, middles, ends, and both sides of the cuts. Ask how the guide plays
   and give an example of a useful note, such as “In s04, hold the empty view for
   another half-second” or “In s02, keep the traveler on the right.” Wait for an
   answer without a countdown. For approval, invite “approve the guide” or
   “approve <revision>” to identify the rendered version. Use the handoff approval
   prompt when confirmation needs to be captured there.
5. Apply notes at the appropriate stage. Use
   `cinematic_guide(action="revise", name=..., revision=..., shot="s04", feedback=...)`
   for a scoped note. Preserve IDs, frame count, and surrounding shots. Preview the
   changed shot, then show the full current revision before asking for guide approval.
   If a cut moves, check both adjacent shots. Call `review` to find the current
   revision when resuming.
6. After approval of the full current guide, source appearance stills by role.
   Call `cinematic_guide` with `action="handoff"`, the approved `revision`, and
   `approved=true`. Use `reference_tags` to map roles to project tags and carry
   over the person's `model` and `audio` choices. The handoff prepares inputs.
   Generation uses the existing quote and approval workflow.

Keep the guide revision, shot IDs, durations, still tags, and generated take IDs
with the edit. Refer to revision and shot ID when discussing a note. Use the direct
route with the supplied roles and model when the person requests direct generation. Use the generic clip preset for a single shot that
needs no cinematic direction.

## Build the appearance separately

Use existing library stills where they already define the look. Otherwise use
the normal `generate_image` flow for the few references that answer different
questions. A character or object sheet provides identity and proportions. An
empty location defines lighting, distance, landmarks, and space for the action.
An insert defines a story-critical texture or mechanism. Include the approved
subject sheet when making its close-ups. Give each still a descriptive tag, and
keep the ordered role-to-tag mapping with the prompt. Use appearance references
for these stills and leave out the graybox.

A subject sheet can be one wide image with a full-body front view and a same-scale
side or back view, followed by a close view of an identifying detail. Identify
silhouette, proportions, consistent left/right markings, material, and light.
For an environment still, specify lens, camera height, empty screen space, light
direction, and two visible surface details.

Use only relevant, shareable references in a provider call. The OpenAI planning
step uses textual brief, timing, and role descriptions. Reserve media uploads
for the selected generation call and its normal approvals.

## Write the generation handoff

- **Goal** gives the subject, story turn, duration, and delivery frame.
- **References** bind the guide to cuts, framing, camera travel, distance, scale,
  and major beats. Explain any color-coded markers. Bind each still to its
  subject, texture, light, or location. Follow the active endpoint's reference
  capability, order, labels, duration limits, and quote. If a take exceeds its
  limit, split at guide cuts and keep each take's duration and local time ranges.
- **Continuity** preserves subject count, left/right placement, landmarks, scale
  relationships, and the state of any prop that changes during the story.
- **Timed shots** use the approved cut frames and describe what moves, what holds,
  and when the viewer gains new information. The performance can add weight,
  breath, parallax, and natural follow-through within the approved staging.
- **Visual style** describes light, color, material, weather, and camera behavior.
- **Audio** names cues and timing, including deliberate silence or a delayed
  arrival. Specify dialogue, effects-only, or absence of audio as requested.
- **Exclusions and consistency checks** specify the likely failures, such as
  early reveals, an extra cut, duplicate subjects, guide geometry, or watermarks.

Route the actual tags and constraints through the existing generation tools.
Preserve any exact model the person specified. When an endpoint cannot combine
the guide and stills, offer the compatible inputs it supports and explain the
tradeoff before spending. The Happy Wan draft path uses the `cinematic` video preset when available.
The preset accepts a supported native ratio and provider durations of 2–45
whole seconds. Follow the handoff's segment ranges for a longer guide and
its hold and trim instructions for a fractional duration. Check audio,
geometry, duration, and each repaired join in the export.

## Draft, repair, and deliver

Quote the smallest useful paid draft, commonly 480p if the chosen endpoint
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
