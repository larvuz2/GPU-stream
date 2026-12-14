---
name: brand
description: Read a person's brand from their website with `brand_kit` (logos, palette, fonts, name, backdrops) and build the work with it: an ad, a commercial, a social post or story, a promo, a poster, a product shot, an identity, a brand film. Open it when the person gives their site, in an opening card's website field or in chat, or names their company's site, and whenever the turn's state carries a brand kit and the work shows their brand. It holds when to call the tool and when not, the card that confirms the kit, and how the colors, logos, fonts, and backdrops go into prompts, on-screen words, end cards, and layouts.
disciplines: all
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# A brand from a website

A person who makes an ad, a post, or a poster for their own business already has a brand: a
logo, a few colors, a typeface or two, and pictures on their site. `brand_kit` reads those from
the site's public pages, so the work starts in their colors with their real logo instead of an
approximation. The kit is what the site shows, nothing more: you confirm it with the person
before anything is made from it.

## When to call it

`brand_kit {url}` takes the address as the person wrote it (`acme.com`, a full link, a page of
the site). It is offered only where outside tools are configured; where it is not among your
tools, no card asks for a website, and a site the person names is a reference you look at with
them, nothing more.

- **The person gave a website**: in the website field of an opening card, in chat ("our site is
  acme.com"), or as their company's site in a link. Call it in that turn, before you propose a
  concept.
- **They named their company but no site**: ask for the address once, in a line. Never guess a
  domain from a name, and never call it on a site that is not theirs to brand with (a
  competitor's, a client's they did not say they work for, a site they only like the look of).
- **The project already has a kit**: the turn's state carries it (the domain, the colors with
  their roles, the fonts, the logo files). Use it. Do not ask for the website again and do not
  call the tool again for it: a second call only answers with the kit already saved.
- **The brand changed**: the person says the site has a new logo, new colors, or a rebrand went
  live. Call it again with `refresh: true`, which reads the site afresh as a new paid call, show
  the new kit, and say what changed.

## Right after: show the kit, ask if it is theirs

The tool answers with the kit under `kit`: `{domain, title, colors, fonts, mode, tag, logos,
backdrops, fetched_at}`. It keeps the logos and backdrops as one library entry, named by the
kit's `tag` (`@brand`, or `@brand-2` where that tag was taken: use the tag the kit gives). Each
logo carries its `file` (a name such as `logo-light.svg` or `icon-dark.png`), its `kind` (logo or
icon), its `mode`, and `imported_as`. Look at the logos yourself first (`library_look` with `each`
up to the number of files), so you know which is the full logo, which the mark alone, and which
reads on light or dark. A card shows one of them straight from the library as
`{"tag": "@brand", "file": "logo-light.svg"}`. To place one in a piece of work, bring the entry
to your workspace with `engine_import` (`tags: ["@brand"]`), which copies each file to the path
its `imported_as` gives; use that path, do not build one. A logo may be an SVG: where a tool
takes only a raster picture as a reference, use a PNG logo of the kit, or make a PNG of the SVG
on a machine first.

Then one card, before any concept: the palette as `swatches` with each color's name and its
role where the kit gives one (accent, background, text), the logos to pick from, the fonts named
in a line, and room to correct. One line before it: "This is what acme.com shows. Is this your
brand? Anything to correct?"

```json
{
  "title": "Your brand, from acme.com",
  "components": {"type": "stack", "children": [
    {"type": "swatches", "label": "Palette", "colors": [
      {"color": "#0B1F3A", "label": "Navy"}, {"color": "#F2B705", "label": "Saffron, accent"},
      {"color": "#F7F5F0", "label": "Paper, background"}, {"color": "#1A1A1A", "label": "Ink, text"}]},
    {"type": "pick", "id": "logos", "label": "Which logos are yours?", "many": true, "columns": 3, "options": [
      {"value": "logo-full", "label": "Full logo", "image": "logo_full", "note": "For light backgrounds"},
      {"value": "logo-white", "label": "Full logo, white", "image": "logo_white", "note": "For dark backgrounds"},
      {"value": "mark", "label": "The mark alone", "image": "mark", "note": "For small places"},
      {"value": "none", "label": "None of these"}]},
    {"type": "text", "tone": "muted", "text": "Headings in Inter Tight, body text in Source Serif 4."},
    {"type": "color", "id": "primary", "label": "Main color", "value": "#0B1F3A",
     "suggest": ["#0B1F3A", "#F2B705", "#F7F5F0", "#1A1A1A"]},
    {"type": "field", "id": "fix", "label": "Is this your brand? Anything to correct?", "lines": 2,
     "placeholder": "The yellow is only for sale banners"}]},
  "submit": "Use this brand",
  "waits": true,
  "media": [{"name": "logo_full", "tag": "@brand", "file": "logo-light.svg"},
            {"name": "logo_white", "tag": "@brand", "file": "logo-dark.svg"},
            {"name": "mark", "tag": "@brand", "file": "icon-dark.png"}]
}
```

Leave the `pick` without a `value`, so the card waits for their eyes rather than counting down.
Where a dark-mode logo or a white version is missing, say so rather than offering a tile for it.
It answers with `logos` (the logos they call theirs), `primary` (the main color, changed or not),
and `fix` (their words). Act on exactly that:

- Write what they confirmed into the `@brand` entry's metadata with `library_upsert` (the
  palette with roles, the main color, the logos they chose, the fonts, their corrections), so
  later turns and subagents read the same kit.
- Keep each logo they chose that the work will place or use as a reference as an entry of its
  own with `library_keep` from your workspace, section Brand: `@logo`, `@logo-white`,
  `@logo-mark`. A tag names one picture, so a logo meant for a prompt or a card needs its own.
- A correction in words beats the site. "None of these" logos means asking for the file with an
  `upload` card (the `cards` skill), not using a site image they rejected.

## Building with the kit

- **Colors, exactly.** Write the hex values in every prompt that sets a look ("Colors: navy
  #0B1F3A, saffron #F2B705, paper #F7F5F0"), with their roles: which is the field, which the
  accent used sparingly, which the text. The same values set on-screen words, captions, end
  cards, lower thirds, and a motion style's roles, never a near color picked by eye. The main
  color the card returned leads.
- **The logo is placed, never drawn.** Never ask an image or video model to draw, redraw, or
  "recreate" the logo: it misspells and reshapes it. Place the real file: composited over the
  final picture, laid in the edit (the end card, a corner), or set in the layout. Where a shot
  must hold the logo (a sign, a cup, a package), generate the shot with a clean flat area and lay
  the file over it. A logo given to an image model as a reference is for where it sits and its
  colors only, and what the model draws there is replaced by the file.
- **Light or dark.** Pick the logo by the background it sits on: the full-color or dark logo on
  light grounds, the white or reversed one on dark grounds and over busy pictures. `mode` says
  whether the site itself is light or dark, which is a hint for the whole piece, not a rule.
- **Fonts by name.** Set the kit's heading and body fonts by name where the engine has them.
  Where it does not, ask for the font file (the engine's skill says how one is installed) or use
  the closest one it has and say which ("Inter Tight is not here; Inter is the nearest").
  Image and video models do not draw a named font: words on screen are set by an engine, not
  generated.
- **Backdrops are mood, not material.** The site's hero pictures and backgrounds show the light,
  the setting, and the feel the brand chose. Use them as references for the look; do not put
  them in the work as they are, unless the person says they are theirs to reuse.
- **The name** is the kit's `title` cleaned to what the business calls itself; ask when the page
  title reads like a slogan or a list.

## What the kit is not

- **Not brand rules.** The kit holds what the site showed. Do not invent a guideline it did not
  show ("never on red", "always 20% margin"); where the work needs one, propose it and ask.
- **Not permission.** Marks on their site that are not theirs (partners, payment badges, press
  logos, a platform's icons) are not part of their brand and stay out of the work.
- **Not always right.** A kit can be thin or wrong: one color, a favicon for a logo, a theme
  template's default font, a site builder's own palette, a cookie banner's colors. Say so in the
  card's line ("The site shows only one color and a small icon; do you have the full logo?"),
  and offer an `upload` for the logo or a brand sheet.
- **Not a reason to skip the brief.** The kit says how the brand looks; what the piece says, to
  whom, and where it runs are still asked as the kind's skill asks them.
