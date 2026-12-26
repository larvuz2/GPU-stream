<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# D01: four pictures of the studio

Twice the density, 3200 pixels wide. No plan or billing dialog, no balance figure, and no question before a machine
starts. `you@example.com` and every project are the demo's own.

| File | What it is | Say it as |
| --- | --- | --- |
| `editor.png` | Demo mode, `?demo=timeline`: a movie's timeline beside the chat | "The studio, demo mode" |
| `directions.png` | Demo mode, `?demo=movie`: the agent offers three art styles on a card | "The studio, demo mode" |
| `storyboard.png` | Demo mode, `?demo=viewer`: three storyboard panels on a card, side panel closed | "The studio, demo mode" |
| `filmcraft.png` | The real FilmCraft 0.20.1, the release the studio installs, with FilmCraft's own demo project, on this sprint's machine | "FilmCraft, with its demo project" |

- The three demo pictures show scripted fixtures: the agent's words and the artwork are the site's, not a run.
- `filmcraft.png` is not the demo studio: the demo only draws a stand-in for FilmCraft, so this is the program itself
  in a 1600 by 1000 window, where its menu fits on one line. It has a Discord button in its top bar.
- `storyboard.png` is cropped by the window's height to leave out the card above it, whose demo picture does not match
  its caption.

Again: serve `moody/web` with `npm run dev`, then `node ../../src/stills/shoot.ts <folder> <app url>`, and
`sh ../../src/stills/filmcraft.sh <scratch folder> <png>`.
