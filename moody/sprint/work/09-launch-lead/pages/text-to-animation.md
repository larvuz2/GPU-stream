# Proposal: /text-to-animation/, with examples (L13)

> **Before building (26 December, #155):** `main` rewrote this page's cost sentences. Keep the structure, examples,
> and questions below, but take every sentence about what is free or needs a plan from `site/content/free.ts`, not
> from here (`../free-account.md`).

File: `moody/web/src/site/content/film.ts`, against `main` at c9e5402. Most of the sprint's videos point here, and the
page shows nothing. **For the Gatekeeper to judge.**

## Correct first: motion graphics is not free to start
The Cut Room runs on a cloud machine (`cutroom motion`, `engine_start("cutroom", "cpu")`), and `Sessions.start` in
`moody/control/service.py` refuses a machine to an account with no plan and no bought or granted credits. The page's two
cost texts lead a new visitor to think 300 free credits make a motion-graphics video.

### "What text-to-animation costs"
Old:
```ts
`Motion graphics and Blender cost machine minutes, plus any voice or music you generate. Generated clips cost the video model’s price per second, shown on each video’s card before you press Generate, and tests run at the lowest resolution first so a look that will not hold in motion is found cheaply. Every account starts with ${START_CREDITS} free credits and no card; see [pricing](/pricing/) for the plans.`,
```
New:
```ts
`Motion graphics and Blender run on a cloud machine, which needs a plan or bought credits; they cost its minutes, plus any voice or music you generate. Generated clips cost the video model’s price per second, shown on each video’s card before you press Generate, and tests run at the lowest resolution first so a look that will not hold in motion is found cheaply. The ${START_CREDITS} free credits for new accounts cover the conversation, writing, and pictures; see [pricing](/pricing/) for the plans.`,
```

### "Is there a free text to animation tool?" (`answer`)
Old:
```ts
answer: `Moody starts every account with ${START_CREDITS} free credits and no card. A motion-graphics video costs only the machine’s minutes and any generated voice, while generated animated clips are charged per second at the model’s price, shown on each video’s card.`,
```
New:
```ts
answer: `Free to start, not to render. A new account gets ${START_CREDITS} free credits and no card for the conversation, writing, and pictures. Making the animation, as motion graphics, in Blender, or as generated clips, needs a plan or bought credits.`,
```

## Examples, under "AI motion graphics from text and a voice-over"
Two, each in a style that section names. The page's template has no media, so the Product engineer adds one field for
a section: a video with `poster`, `caption`, `controls`, `playsInline`, and `preload="none"`, at 9:16, at most 320 px
wide, the two side by side from tablet width and stacked on a phone. No autoplay: both have a voice.

| Video | Caption | Poster at | Video, 720x1280 | Poster, 540x960 |
| --- | --- | --- | --- | --- |
| V13 | Map Story: "The island that changes hands twice a year". Made with Moody's tools. | 1.0 s | 5.3 MB | 69 KB |
| V14 | Bold Words: "You read this word before you knew it". Made with Moody's tools. | 13.0 s | 1.0 MB | 15 KB |

A visitor downloads only the posters (84 KB) until pressing play. Sizes are from these commands, run on the Sound
designer's mixes:
```sh
ffmpeg -i V13.mp4 -vf scale=720:1280 -c:v libx264 -crf 28 -preset slow -c:a aac -b:a 96k -movflags +faststart text-to-animation-map.mp4
ffmpeg -ss 1.0 -i V13.mp4 -frames:v 1 -vf scale=540:960 -q:v 80 text-to-animation-map.webp
```

**Not proposed, and why.** V01 was drawn by a shader written for it, not by one of the page's three routes as a visitor
would meet them; V25 is 3D drawn by its own renderer, so under the Blender section it would mislead.

**Before they ship:** someone listens to both (the Gatekeeper passed the mixes unheard). V13's facts were
checked only against search summaries (its `.json`): open the sources first, since the page would repeat them.
