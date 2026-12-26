# Proposal: /blender-ai/

> **Before building (26 December, #155):** `main` rewrote this page's cost sentences. Keep the structure, examples,
> and questions below, but take every sentence about what is free or needs a plan from `site/content/free.ts`, not
> from here (`../free-account.md`).

File: `moody/web/src/site/content/engines.ts`. "blender ai": 2,400 a month, difficulty 5 (#146, not checked here). Gatekeeper: pass, with "or bought credits" in the opening.
Exact text against `main` at c9e5402. Each "Old" block is the whole line as it stands there, indent aside.
Set the page's `updated` to the day it is built.

First add, beside the file's other constants, as `film.ts` does:
```ts
const CHEAPEST_PLAN = usd(Math.min(...catalog.plans.map((plan) => plan.usd)));
```

### Opening (`lede`)
Old:
```ts
lede: `${brand}’s agent is AI for Blender that works in Blender itself: it models at real size by running Python in the Blender you watch, lights and frames the scene, animates it, and renders, showing you a quick glimpse and asking before each decision that is yours. It can also generate images to use as references or textures, and you can take the controls at any moment.`,
```
New:
```ts
lede: `${brand}’s agent is AI for Blender that works in Blender itself: it models at real size by running Python in the Blender you watch, lights and frames the scene, animates it, and renders, showing you a quick glimpse and asking before each decision that is yours. It can also generate images to use as references or textures, and you can take the controls at any moment. It runs in Blender on ${brand}’s cloud machines, so it is not an add-on for your own copy, and it needs a plan (from ${CHEAPEST_PLAN} a month) or bought credits. The ${START_CREDITS} free credits for new accounts do not start Blender.`,
```

### "How much does Blender AI cost?" (`answer`)
Old:
```ts
answer: `The agent’s work, any images it generates, and the machine’s minutes are paid in credits. New accounts start with ${START_CREDITS} free credits, and a step that spends them, such as a larger machine, is asked about first.`,
```
New:
```ts
answer: `Blender runs on a cloud machine, which needs a plan, from ${CHEAPEST_PLAN} a month, or bought credits. The agent’s work, any images, and the machine’s minutes are paid in credits.`,
```

### "What the AI leaves to you in Blender"
Old:
```ts
'The decisions stay yours: sizes, the light, the views, materials, and every full render or larger machine, which the agent asks about first. Some work it does not do: sculpting and painting with brushes need a hand on the window, and it has no recipes for a character rig with a face or for animating a character by hand, which it says before trying. There is no library of people, trees, or furniture, so it uses quiet stand-ins and says so. Open the Screen and you can take over in Blender at any time.',
```
New:
```ts
'The decisions stay yours: sizes, the light, the views, materials, and every full render, which the agent asks about first. Some work it does not do: sculpting and painting with brushes need a hand on the window, and it has no recipes for a character rig with a face or for animating a character by hand, which it says before trying. There is no library of people, trees, or furniture, so it uses quiet stand-ins and says so. Open the Screen and you can take over in Blender at any time.',
```

## If the Product engineer's pull requests are merged first
- C already made the last change, and rewrote the cost answer. Replace C's answer with the new one above.
- With E's `startLine` field, add `startLine: '300 free credits, no card. Starting Blender needs a plan.',`.
