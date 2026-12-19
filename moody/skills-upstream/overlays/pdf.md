---
description: Make or work on PDFs in the workspace: one PDF of pictures or pages (a storyboard, a lookbook), merge, split, rotate, watermark, encrypt, fill a form, extract tables or images, OCR a scan. To only read a library PDF, library_read gives its pages; a designed poster or print piece is canvas-design's.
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
- A PDF is always yours to make: the workspace opens on any account's credits, plan or no plan,
  and is charged by the minute. Never tell the person a PDF needs a plan, and never hand them a
  page to print to PDF themselves in place of the file.
- One PDF from what you made, in the project's folder, into `exports/` (`mkdir -p exports previews` first):
  - **Pictures** (storyboard frames, shots, a moodboard) a page each, with Pillow:
    `python3 -c "import sys; from PIL import Image; p=[Image.open(f).convert('RGB') for f in sys.argv[2:]]; p[0].save(sys.argv[1], save_all=True, append_images=p[1:], resolution=150)" exports/storyboard.pdf library/storyboard/*.png`.
    Bring the library's pictures in first with `engine_import` (engine `workspace`, the entries'
    tags): each lands in `library/<tag>/`, numbered oldest first.
  - **Laid-out pages** (captions, a title page, a grid of frames): write an HTML page with one
    `<section style="break-after: page">` per page and `@page { size: A4 landscape; margin: 12mm }`,
    pictures by relative path, and print it with your workspace's Chrome:
    `/opt/hyperframes/chrome/chrome --headless=new --no-pdf-header-footer --print-to-pdf=exports/storyboard.pdf file://$PWD/storyboard.html`.
  - **Several PDFs** into one: `qpdf --empty --pages a.pdf b.pdf -- exports/all.pdf`.
  Then check it: `pdftoppm -png -r 60 -f 1 -l 1 exports/storyboard.pdf previews/page` draws its
  first page to look at, and pypdf's `len(PdfReader(path).pages)` counts them. Keep it with
  `library_keep` as below.
- A PDF of the person's comes in with `engine_import` (engine `workspace`), under
  `library/<tag>/`. Reading its text needs no workspace: `library_read` gives its pages.
- To look at a page yourself, render it to an image and `preview` it with `look` (with `step`
  while it is a draft). Deliver the PDF with `library_keep`, and show it with `preview`.
- A filled form is the person's to submit: fill it, show it, and send it nowhere.
