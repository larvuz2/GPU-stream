# Proposal: /ai-film-maker/

> **Before building (26 December, #155):** `main` rewrote this page's cost sentences. Keep the structure, examples,
> and questions below, but take every sentence about what is free or needs a plan from `site/content/free.ts`, not
> from here (`../free-account.md`).

File: `moody/web/src/site/content/film.ts`. "ai film maker": 2,900 a month, difficulty 5 (#146, not checked here). Gatekeeper: pass.
Exact text against `main` at c9e5402. Each "Old" block is the whole line as it stands there, indent aside.
Set the page's `updated` to the day it is built.

### Opening (`lede`)
Old:
```ts
lede: 'Moody is an AI film maker: you describe a film, and its agent writes the script with you, designs the characters and places as reference images, generates each shot as a video clip from those references, and cuts the takes together with voices, music, and sound in FilmCraft and the Cut Room. You decide the story, the look, the takes, and the cut; the agent does the making.',
```
New:
```ts
lede: `Moody is an AI film maker: you describe a film, and its agent writes the script with you, designs the characters and places as reference images, generates each shot as a video clip from those references, and cuts the takes together with voices, music, and sound in FilmCraft and the Cut Room. You decide the story, the look, the takes, and the cut; the agent does the making. You can start free: ${START_CREDITS} credits, no card, cover writing the script and making pictures. Generating video needs a plan or bought credits.`,
```

### "Is there a free AI film maker?" (`answer`)
Old:
```ts
answer: `Moody starts every account with ${START_CREDITS} free credits and no card, and FilmCraft in your own browser tab runs on no machine. Generated pictures, video, and sound are charged per result, so how far the free credits go depends on what you make. A finished film’s shots usually need a monthly plan or a top-up.`,
```
New:
```ts
answer: `Free to start, not free to finish. A new account gets ${START_CREDITS} credits with no card, which cover the conversation, the script, and pictures. Generating video needs a plan (from ${CHEAPEST_PLAN} a month) or bought credits.`,
```

### "What it costs to make a film with AI", second paragraph
Old:
```ts
`Most of a film’s money goes into its shots. Each one can be drafted cheaply at 480p, and the takes you like then made at 1080p. When the starting credits run out, monthly plans start at ${CHEAPEST_PLAN}; the [pricing](/pricing/) page lists them all.`,
```
New:
```ts
`Most of a film’s money goes into its shots. Each one can be drafted cheaply at 480p, and the takes you like then made at 1080p. The free starting credits do not make video. Monthly plans start at ${CHEAPEST_PLAN}; the [pricing](/pricing/) page lists them all.`,
```

## If the Product engineer's pull requests are merged first
- C already rewrote the free-film answer (it begins the same way). Replace C's answer with the new one above.
- With E's `startLine` field, add `startLine: '300 free credits, no card, for your script and first pictures.',`.
  Without it, leave the line under the box alone.

**Demo maker (request, not page text):** one real short, script to cut, with the credits each step used.
