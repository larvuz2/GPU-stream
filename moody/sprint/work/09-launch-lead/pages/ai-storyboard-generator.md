# Proposal: /ai-storyboard-generator/

> **Before building (26 December, #155):** `main` rewrote this page's cost sentences. Keep the structure, examples,
> and questions below, but take every sentence about what is free or needs a plan from `site/content/free.ts`, not
> from here (`../free-account.md`).

File: `moody/web/src/site/content/film.ts`. Seventh page, optional ("ai storyboard generator": 880, difficulty 45). Gatekeeper: pass, and no image model's name. "Can I use my own sketches?" is already on the page, so no sketch question is added.
Exact text against `main` at c9e5402. Each "Old" block is the whole line as it stands there, indent aside.
Set the page's `updated` to the day it is built.

### `title`
Old:
```ts
title: 'AI Storyboard Generator: Script to Boards | Moody AI',
```
New:
```ts
title: 'AI storyboard generator: from a script to consistent frames | Moody AI',
```

### Opening (`lede`)
Old:
```ts
lede: 'Moody’s AI storyboard generator turns a script into a board: the agent breaks the script into scenes and shots, generates one frame for each shot from approved references of your characters and places so they look the same in every panel, and can cut the frames into an animatic with a scratch voice and music. The same references then carry into the generated shots.',
```
New:
```ts
lede: `Paste a script into Moody’s AI storyboard generator and get one frame per shot, drawn from references you approve, so characters and places stay consistent. New accounts get ${START_CREDITS} free credits and no card, which cover writing and pictures. The agent breaks the script into scenes and shots, and can cut the frames into an animatic with a scratch voice and music. The same references then carry into the generated shots.`,
```

### "Consistent characters", first paragraph
Old:
```ts
'Before any panel is drawn, each character, place, and prop in the breakdown gets a library entry with an approved reference image and one sentence of how it looks. A frame is then generated with Nano Banana 2, the model of the [AI image generator](/ai-image-generator/) unless you choose another, from the tags of what is in it, up to 14 references a picture, with each description repeated word for word, so the detective in panel one is the detective in panel forty. A style line settled from pictures keeps the whole board in one look, whether that is pencil, ink and wash, or color frames close to the final film.',
```
New:
```ts
'Before any panel is drawn, each character, place, and prop in the breakdown gets a library entry with an approved reference image and one sentence of how it looks. A frame is then generated with the model of the [AI image generator](/ai-image-generator/), or another you choose, from the tags of what is in it, up to 14 references a picture, with each description repeated word for word, so the detective in panel one is the detective in panel forty. A style line settled from pictures keeps the whole board in one look, whether that is pencil, ink and wash, or color frames close to the final film.',
```

### "Consistent characters", second paragraph
Old:
```ts
'Frames are kept in the library in a section of their own, each tagged by its shot. A frame you want changed is drawn again with one thing changed, and the old one moves to the Archive. Muse Image 2 suits rough boards with many quick variations at a lower price.',
```
New:
```ts
'Frames are kept in the library in a section of their own, each tagged by its shot. A frame you want changed is drawn again with one thing changed, and the old one moves to the Archive. For rough boards with many quick variations, you can choose a cheaper image model.',
```

### "Is there a free AI storyboard generator?" (`answer`)
Old:
```ts
answer: `New accounts get ${START_CREDITS} free credits with no card. Each frame is charged at the image model’s price, and its result says about what it cost; the cheaper Muse Image 2 suits rough boards with many variations.`,
```
New:
```ts
answer: `New accounts get ${START_CREDITS} free credits with no card. Each frame is charged at the image model’s price, and its result says about what it cost; a cheaper image model suits rough boards with many variations.`,
```

### New question, last in `faq`
```ts
{
  question: 'Will the faces be identical?',
  answer: 'Close, not guaranteed. Redraw a frame that drifts, one change at a time.',
},
```

### `related`
Add `'text-to-animation',`. The script writer and video editor pages are already there.

**Demo maker (request, not page text):** one real run of "INT. KITCHEN, NIGHT. MARA finds a letter under the kettle.
She reads it twice." Keep the shot list, the reference, the frames, and the credits used.
