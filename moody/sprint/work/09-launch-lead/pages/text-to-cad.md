# Proposal: /text-to-cad/

> **Before building (26 December, #155):** `main` rewrote this page's cost sentences. Keep the structure, examples,
> and questions below, but take every sentence about what is free or needs a plan from `site/content/free.ts`, not
> from here (`../free-account.md`).

File: `moody/web/src/site/content/design.ts`. "text to cad": 1,000 a month, difficulty 17 (#146, not checked here). Gatekeeper: pass. The two sibling links asked for before are already in `related`.
Exact text against `main` at c9e5402. Each "Old" block is the whole line as it stands there, indent aside.
Set the page's `updated` to the day it is built.

### `title`
Old:
```ts
title: `Text to CAD: From a Description to a Drawing | ${brand} AI`,
```
New:
```ts
title: `Text to CAD: a dimensioned PDF or DXF from a description | ${brand} AI`,
```

### `description`
Old:
```ts
description: `Describe a part and ${brand}’s agent drafts it in CADCraft: dimensioned, toleranced, and checked, then exported as a PDF drawing, a DXF cutting file, or an STL.`,
```
New:
```ts
description: `Describe a part and ${brand}’s agent drafts it in CADCraft: dimensioned and checked, then exported as a PDF drawing or a DXF cutting file.`,
```

### Opening (`lede`)
Old:
```ts
lede: `Text to CAD in ${brand} turns a written description into a dimensioned drawing in CADCraft: the agent asks for the sizes and the process your words leave open, draws at 1:1 with the tolerances that matter, checks it against how it will be made, and hands you a PDF, a DXF cutting file, or, through Blender, an STL. It does not produce STEP solids or replace an engineer’s check of loads and fits.`,
```
New:
```ts
lede: `Text to CAD in ${brand} turns a written description into a dimensioned drawing in CADCraft: the agent asks for the sizes and the process your words leave open, draws at 1:1 with the tolerances that matter, checks it against how it will be made, and hands you a PDF, a DXF cutting file, or an STL for a flat-profile part (made in Blender, which needs a plan). It does not produce STEP solids or replace an engineer’s check of loads and fits. CADCraft runs in your browser tab; new accounts get ${FREE_CREDITS} for the agent’s work, with no card.`,
```

### New section, first in `sections`, before "How text to CAD works"
```ts
{
  heading: 'What you get, and what you don’t',
  paragraphs: [
    'You get a PDF drawing or a DXF cutting file, and an STL for a flat-profile part (made in Blender, which needs a plan). You don’t get STEP or IGES, a parametric solid, or any load or stress calculation.',
  ],
},
```

### "What text to CAD does not replace", the paragraph
Old:
```ts
'Nothing is simulated. No load, stress, or fit under tolerance is computed, so the agent tells you what a hook or a bracket was sized by (a rule of thumb, a stock section) and that it is untested until someone builds one. If a part carries a load that matters to anyone’s safety, an engineer checks it before it is used.',
```
New:
```ts
'The agent tells you what a hook or a bracket was sized by (a rule of thumb, a stock section) and that it is untested until someone builds one. If a part carries a load that matters to anyone’s safety, an engineer checks it before it is used.',
```

### Same section, delete this bullet
```ts
'No STEP or IGES files and no parametric solid: a shop that asks for STEP gets a dimensioned drawing instead.',
```

### "Is there a free text to CAD tool?" (`answer`)
Old:
```ts
answer: `${brand} starts every account with ${FREE_CREDITS}, no card needed, and CADCraft runs in your browser tab at no cost. The agent’s work and any cloud machine come out of credits, and plans start at ${PLANS_FROM} a month when the free credits run out.`,
```
New:
```ts
answer: `Partly. New accounts get ${FREE_CREDITS} with no card, and CADCraft runs in your browser tab, so a drawing needs no cloud machine. An STL does: it needs a plan (from ${PLANS_FROM} a month) or bought credits.`,
```

### New question, after the free one
```ts
{
  question: 'Can I open the file in my CAD program?',
  answer: 'DXF opens in most CAD and cutting programs. DWG saved by CADCraft has not yet been confirmed in AutoCAD, so send DXF.',
},
```
