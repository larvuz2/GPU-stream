# L23 · L19 in 16:9

For the Showrunner to decide. Read from the render sources; nothing was rendered wide.

**Recommendation: the framed version now, a true wide one only if Gus asks.** Put the upright film, unchanged, at
607x1080 on the left of a 1920x1080 frame, and beside it four lines that light up with their parts: "Pick the look first",
"Blender, in a browser tab", "A floor plan you keep as DXF", "Drawn in code", with "Open moody.tools" under them. One seat
(Editor), one new script beside `tools/launch.py`, no new renders, same sound. The "studio chat is an illustration" line
stays under the film.

## A true wide cut, the chat beside the picture

| Part | What exists | What a wide one needs | Seat |
| --- | --- | --- | --- |
| Chat layout (V35, V37, V41) | `marketing/ads/split-chat`, one frame fixed at 432x768 (`config.ts`), picture over chat | A frame size per ad, and a stylesheet that puts the chat in a right column | Demo maker |
| V35's picture | A shader, so it draws at any size | Render again and check the lighthouse's framing | Demo maker |
| V37's picture | A Blender scene (`src/scenes/table.py`) | Camera framed again, all frames rendered again | Demo maker |
| V41's picture | A page drawn at 1080x1920 (`src/floorplan/shoot.ts`) | New page size and new positions for the plan and its zoom | Demo maker |
| V25 | C++ renderer (`v25/street.cpp`); its camera already follows the frame's shape | Size set in `v25/make.py`, captions placed again, and every look checked: a wide frame shows street that was never composed | Film maker |
| The cut and sound | `work/08-editor/tools/launch.py` | Wide inputs and the note's new place; the sound is made from the same sources | Editor |

That is three seats and most of a shift each, by my guess. The framed version is under one.

Whether Product Hunt's video slot takes 16:9 or anything else was not checked: the form is behind a sign-in.
