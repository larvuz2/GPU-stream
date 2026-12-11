---
description: Make, read, or change a spreadsheet file (.xlsx, .xlsm, .csv, .tsv): a budget, schedule, shot list, or model with live formulas the person will open in Excel, recalculated and checked for errors, or messy tabular data cleaned into one. To only read one from the library, library_read does it.
disciplines: all
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

## In Moody

Below is Anthropic's `xlsx` skill as its authors wrote it. Where it and this section differ, this
section holds.

- Run every command with `workspace`, in the project's folder. The skill's own files are at
  `{skill_dir}` there: a script the text names relative to this skill's directory is
  `{skill_dir}/<path>` (`python {skill_dir}/scripts/recalc.py budget.xlsx`). The base directory
  the Skill tool names is only for reading the skill's text with the Read tool.
- openpyxl, pandas, markitdown, and LibreOffice (which `recalc.py` needs) may not all be in the
  workspace, whatever the text says is preinstalled: install what is missing as the text says
  where the workspace lets you, and otherwise tell the person that the workbook is not
  recalculated rather than shipping it as checked.
- A workbook of the person's comes in with `engine_import` (engine `workspace`), under
  `library/<tag>/`; to only read it, `library_read` does it without the workspace.
- Deliver the file with `library_keep`. A table only to read in the conversation is a Markdown
  table in the reply, not a file.
