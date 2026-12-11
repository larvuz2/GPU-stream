---
description: Give a deck, document, report, or page one of ten ready palette and font themes, or a new one made for it, shown to the person to choose before it is applied. Use when the person wants a look for a file or page; a brand identity designed from scratch is vectorcraft's.
disciplines: all
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

## In Moody

Below is Anthropic's `theme-factory` skill as its authors wrote it. Where it and this section
differ, this section holds.

- To show the showcase, copy it into the project's folder with `workspace`
  (`cp {skill_dir}/theme-showcase.pdf previews/themes.pdf`) and show it with `preview`; it is
  never changed. Each theme's colors and fonts are in `themes/<name>.md`, read with the Read
  tool under the base directory the Skill tool names.
- Ask for the choice as the studio skill says: a card of the themes that suit the work (the
  `cards` skill), or `ask_user` with up to five of them. A theme the person already named is
  used without asking.
- A font a theme names reaches the result only where the file's reader or the page has it: a
  page loads it from Google Fonts, and a deck or document names fonts the person's own
  application renders, as the `pptx` and `docx` skills say.
