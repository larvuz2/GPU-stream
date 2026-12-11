---
description: Design the look of a page, site, mockup, or app screen with a point of view: a palette, type, and layout chosen for its subject rather than templated defaults, planned before it is built. Open it before writing an artifact's page or a custom card's HTML.
disciplines: all
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

## In Moody

Below is Anthropic's `frontend-design` skill as its authors wrote it. Where it and this section
differ, this section holds.

- A page is published with `artifact`, and its rules bind the design: one self-contained page
  under 1 MB, scripts, style sheets, and fonts only from the hosts its description lists (Google
  Fonts among them), pictures as data: addresses or library files through `media`, and no
  requests, frames, or navigation, so a site of several pages is one page whose script switches
  its views. A card in the conversation is `show_ui` (the `cards` skill), which this skill's taste
  applies to as well.
- "The client" is the person. What the text calls your memory of them is the project: its state,
  its library, and what they said. Confirm a direction with `ask_user` only where the studio
  skill says a decision is theirs.
- You cannot screenshot a published page from the conversation. To see one, write it to the
  project's folder and render it with your workspace's Chrome
  (`/opt/hyperframes/chrome/chrome --headless=new --screenshot=previews/page.png --window-size=1280,800 file://$PWD/page.html`),
  then look with `preview` and `look`.
