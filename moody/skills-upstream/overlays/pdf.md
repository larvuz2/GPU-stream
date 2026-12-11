---
description: Work on PDF files in the workspace: merge, split, rotate, watermark, encrypt, fill a form, extract tables or images, OCR a scan, or make a new PDF in code. To only read a PDF from the library, library_read reads its pages; a designed poster or print piece is canvas-design's.
disciplines: all
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

## In Moody

Below is Anthropic's `pdf` skill as its authors wrote it. Where it and this section differ, this
section holds.

- Run every command with `workspace`, in the project's folder. The skill's own files are at
  `{skill_dir}` there: a script the text names is `{skill_dir}/scripts/<name>`
  (`python {skill_dir}/scripts/check_fillable_fields.py form.pdf`), run from the project's folder,
  never from the skill's, which is read-only. Make an output folder before a script writes into
  it (`mkdir -p images`). FORMS.md and REFERENCE.md are read with the Read tool, under the base
  directory the Skill tool names.
- Installed: pypdf, pdfplumber, reportlab, pypdfium2, pdf2image, pytesseract with Tesseract's
  English model, qpdf, Poppler (`pdftotext`, `pdftoppm`, `pdfimages`), ImageMagick (`magick`),
  and pdf-lib for Node. Not installed: pdftk (qpdf does the same), pdfjs-dist (use pdfplumber or
  pypdfium2), and Tesseract's other languages.
- A PDF of the person's comes in with `engine_import` (engine `workspace`), under
  `library/<tag>/`. Reading its text needs no workspace: `library_read` gives its pages.
- To look at a page yourself, render it to an image and `preview` it with `look` (with `step`
  while it is a draft). Deliver the PDF with `library_keep`, and show it with `preview`.
- A filled form is the person's to submit: fill it, show it, and send it nowhere.
