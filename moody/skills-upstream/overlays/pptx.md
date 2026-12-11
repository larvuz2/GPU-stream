---
description: Make, read, or change a PowerPoint file (.pptx, .potx): a deck the person will present or send as a file, built with pptxgenjs and checked by rendering it, or the slides, notes, and template of one they have. A deck only shown in the chat is a slides reply, and one to open beside it an artifact.
disciplines: all
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

## In Moody

Below is Anthropic's `pptx` skill as its authors wrote it. Where it and this section differ, this
section holds.

- Run every command with `workspace`, in the project's folder. The skill's own files are at
  `{skill_dir}` there: a script the text names relative to this skill's directory is
  `{skill_dir}/<path>` (`python {skill_dir}/scripts/office/validate.py deck.pptx`,
  `require("{skill_dir}/scripts/apply_theme.js")`). The base directory the Skill tool names is only
  for reading the skill's text with the Read tool.
- What the text calls preinstalled is: pptxgenjs, react, react-dom, react-icons, and sharp for
  Node (on `NODE_PATH`, so a script in the project's folder `require`s them; never `npm install`
  them), python-pptx, Pillow, defusedxml, and lxml, LibreOffice with Carlito and Caladea (which
  render Calibri and Cambria at their widths), and Poppler's `pdftoppm`.
- The skill's folder is read-only: run each script from the project's folder, so what it writes
  (a thumbnail grid, a PDF) lands there.
- A deck of the person's comes in with `engine_import` (engine `workspace`), under
  `library/<tag>/`; to only read its text, `library_read` does it without the workspace.
- Visual QA: render as the text says (`soffice.py`, then `pdftoppm`), and look at the pages with
  `preview` and `look` (with `step` while it is a draft). That is the view tool the text means.
- Deliver the .pptx with `library_keep`, and show the rendered pages with `preview`. A deck the
  person only wants to see in the conversation is a ```slides reply, never a file.
