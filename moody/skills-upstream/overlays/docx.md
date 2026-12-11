---
description: Make, read, or change a Word file (.docx, .dotx): a report, letter, script, treatment, or template the person will send or print as a file, with headings, tables, a contents page, tracked changes, or comments, checked by rendering it. To only read one from the library, library_read does it.
disciplines: all
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

## In Moody

Below is Anthropic's `docx` skill as its authors wrote it. Where it and this section differ, this
section holds.

- Run every command with `workspace`, in the project's folder. The skill's own files are at
  `{skill_dir}` there: a script the text names relative to this skill's directory is
  `{skill_dir}/<path>` (`python {skill_dir}/scripts/office/validate.py out.docx`). The base
  directory the Skill tool names is only for reading the skill's text with the Read tool.
- docx (npm, on `NODE_PATH`: `require('docx')` from a script in the project's folder, never
  `npm install`), LibreOffice, Poppler, defusedxml, and lxml are installed. pandoc is not: read a
  document as Markdown with `markitdown file.docx`, and accept tracked changes with
  `accept_changes.py`. The skill's folder is read-only, so run scripts from the project's folder.
- A document of the person's comes in with `engine_import` (engine `workspace`), under
  `library/<tag>/`; to only read its text, `library_read` does it without the workspace.
- To look at the rendered pages yourself, `preview` them with `look` (with `step` while it is a
  draft): that is how you "Read the images".
- Deliver the .docx with `library_keep`, and show its rendered pages with `preview`. Tracked
  changes go under the person's name only where they give it; otherwise ask what name to use.
