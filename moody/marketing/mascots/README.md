# The Moodys · Mascot guide v1.0

A Moody is a little creative agent. You can tell what it’s doing by looking at its eyes. The front-center character on the landing page wears **Snow and headphones** and looks around with **searching** eyes. Use [this PNG](assets/wardrobe/headphones.png) when you need one recognizable lead.

## Give this to another agent

> Use the attached Moody PNG as the character reference and mascot.json for exact colors and pixel maps. Keep the single stepped body, dark outline, two pink cheeks, and block mittens. Preserve the two hollow pixel rings from the Moody wordmark. Only the happy pose swaps them for arcs and a tiny smile. Keep the coat and accessory fixed across shots. Render crisp pixel edges on transparency.

Attach [mascot.json](mascot.json), the closest character PNG, and the relevant reference sheet. Give the agent a specific job and a choice of coat, hat, mood, and pose. For example, “Welcome someone to a new project. Raise the mitten on the viewer’s right.”

```json
{"coat":"mint","hat":"sprout","mood":"curious","pose":"wave"}
```

See the [finished example](sheets/p09-handoff.png). Use the matching PNG directly whenever possible. For a different combination, open **Moody-Maker.html** from the downloaded kit in a browser. It works offline. Save the transparent PNG and its settings together. The settings describe the selection. The larger mascot.json file defines how to draw it.

## Pick a reference

| Need | Sheet | Reusable files |
| --- | --- | --- |
| See the character in context | [Cover](sheets/p01-cover.png) · [Applications](sheets/p08-use.png) | [Lead character](assets/wardrobe/headphones.png) |
| Draw a character | [Anatomy](sheets/p02-anatomy.png) · [Colors](sheets/p03-colors.png) | [Seven coats](assets/coats/) |
| Show an activity | [Eye grid](sheets/p04-eye-grid.png) · [Expressions](sheets/p05-expressions.png) | [Eyes alone](assets/eyes/) · [Full faces](assets/expressions/) |
| Cast a group | [Wardrobe](sheets/p06-wardrobe.png) | [Twelve examples](assets/wardrobe/) |
| Animate a greeting | [Motion](sheets/p07-motion.png) | [Five jump frames and a wave](assets/poses/) |

## Draw the silhouette

The head and body form one 20 × 18 cell shape. Place the origin at the center of the forehead’s top edge. Positive y runs down. The body spans x = −10 to +10 and y = 0 to 18. Keep the stepped corners, a continuous ink outline, and a small upper-left glint. Skip the neck, torso, fingers, and long limbs.

1. Place the 6 × 6 mittens behind the body, centered at (−9, 13) and (9, 13). A full wave moves one center to (±10.5, 3). Feet peek out only in the air.
2. Draw the body using `anatomy.cell_maps`. Add a single accessory or leave the head bare. The headphone cups are separate mirrored pieces.
3. Center the face at (0, 8.7). Put two 2.5 × 1.25 blush bars at (−7, 10.7) and (4.5, 10.7). Draw the eyes last. Move the face up to 1.1 body cells left or right to follow a pointer.

## Keep the four coat colors together

Use sRGB. Light comes from above left. Step from highlight through base and shade to the lower-right edge. Keep each area flat. Use **#211C39** for outlines and eyes and **#F26C87 at 66% opacity** for both cheeks.

| Coat | Highlight | Base | Shade | Edge |
| --- | --- | --- | --- | --- |
| Snow | #FFFFFF | #FFFCF4 | #DEDDEE | #AAA5CD |
| Lilac | #E1D4FF | #C8AEFF | #A482EE | #7356BD |
| Sky | #DCF8FF | #9DDAFF | #73B4F7 | #577DCC |
| Mint | #D3FFEC | #95EBC9 | #60CBB0 | #4588A0 |
| Sun | #FFF4B1 | #FFDB67 | #FFAE46 | #D47A53 |
| Peach | #FFE7BF | #FFBD89 | #FA936C | #CA6275 |
| Rose | #FFE3F4 | #FFAACC | #EF7CB2 | #BD568C |

Use `color.accessory_keys` for the accessory pixel maps. In a crowd, tint the body and headgear with #9584D8 at 10% opacity per row behind the front. Add the face afterward so the eyes stay sharp.

## Make the eyes do the acting

Each neutral eye has eight ink squares on a 4 × 4 grid. Centers sit five eye cells apart. Leave one empty column between the two rings and keep both holes open. Each eye cell spans 1.28 body cells. An X is ink and a dot shows the coat underneath.

```text
.XX...XX.
X..X.X..X
X..X.X..X
.XX...XX.
```

Use these ten IDs for studio activity. The included PNGs capture a single instant of each movement.

| Mood | What changes | Suggested use |
| --- | --- | --- |
| thinking | Brows angle inward | Weighing ideas |
| searching | Eyes glance left, right, then center | Finding a file |
| processing | Eyes pulse out of sync | Running a task |
| analyzing | One eye narrows | Inspecting details |
| creating | The rings lift and stretch | Making something |
| curious | One brow rises | Asking a question |
| confused | Eyes squeeze to different heights | Asking for clarification |
| focused | Both eyes narrow under angled brows | Concentrating |
| surprised | Rings stretch tall | Revealing a discovery |
| satisfied | Lids relax | Confirming completion |

**Neutral** is the open, centered reference. **Happy** is a separate celebration pose. Use two short arcs and the small four-cell-wide smile in `anatomy.happy_mouth`. The happy eyes-only file omits the smile. Keep other expressions mouthless. Avoid pupils, eyeball whites, lashes, and a nose. For animation, blink once every four seconds, fully closed at 3.75 seconds with 0.17 seconds on either side.

## Choose the cast and setting

The available hat IDs are `bare`, `headphones`, `sprout`, `bunny`, `crown`, `cap`, `flower`, `antenna`, `bow`, `beret`, `party`, and `tuft`. Any coat can wear any one accessory. For a story, change the eyes and gesture to show progress. For example, let the lead go from searching to focused to satisfied while keeping the same headphones.

These are recommended layout choices for new work.

- **Solo art.** Leave at least two body cells of clear space beyond the furthest visible pixel, including hats and raised hands. Add space around the image if needed. Test on light and dark backgrounds.
- **Groups.** Stagger the rows and vary the gestures. Let the back row overlap at the feet. Keep the main face, text, and controls clear through the highest jump.
- **Small UI.** If you lose the holes in the rings, use the eyes alone with a readable activity label. Use a contrasting foreground color for standalone eyes. Keep the official wordmark intact.
- **Voice.** Be curious and helpful. Say what’s happening in a few words, such as “Finding your clips” or “Preview ready.” Reserve the big smile for good news.

## Animate the jump

Use the five aligned PNGs in `assets/poses/` on one fixed canvas. Ready is at 0 seconds, squash at 0.09, jump at 0.405, land at 0.73, and settle at 0.85. The wave PNG is a separate greeting. Start the lift at 0.12 seconds and return to ground at 0.69. Raise the body nine cells at the peak of a crowd wave. Stretch it 5% taller in flight. Compress it 12% vertically and widen it 8% on contact.

The landing page targets 30 fps. A wave travels one screen width in 1.25 seconds, with an extra 0.09 seconds per row. Offset idle blinks and bounces. Pause offscreen. For reduced motion, show a still and offer a user-triggered pose change.

## Check the export

- Preserve square pixels with nearest-neighbor scaling. Check the result at its final size.
- Keep the cheeks visible and the open eyes hollow. Check the full accessory and the outermost mitten for clipping.
- Use a transparent background. Full characters are 1024 × 1024 on a 32-cell grid with the forehead at (16, 10). The five jump frames are 960 × 960 on a 40-cell grid with the resting forehead at (20, 18). Eyes alone are 768 × 512.
- Match the exact asset path and settings in `mascot.json`. The normalized pose references omit idle tilt and breathing for easier comparison.

The drawing and motion references come from Moody commit `567a8b7a7361`. See `moody/web/src/landing/crewArt.ts` for sprites, `moody/web/src/lib/moodyEyes.ts` for expressions, and `moody/web/src/landing/crew.ts` for motion. The download also includes the rendering source, a PDF, and a crowd video.
