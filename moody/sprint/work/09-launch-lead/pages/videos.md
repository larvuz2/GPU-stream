# /videos/ (new page, L20)

For the person who saw a video in a feed and came to find it. For the Gatekeeper, then the Product engineer once Gus
agrees.

## Why a new page

No page does this yet. The home page's film row shows other films. `/ai-video-maker/` has "Made with Moody", but its
seven videos are not the ones being posted, and its prompt box opens motion graphics only, so a Blender run, a code film,
or a floor plan cannot start from it. `/text-to-animation/` shows two examples (on the Product engineer's branch).

## Build

A record in `content/film.ts` (slug `videos` added to `slugs.ts`, cluster `film`), rendered by the template as it
stands, with one addition: a film may carry its own start.

- `PageFilm` gains `start?: ProjectStart` (`landing/studio.ts`). Under the caption the template shows the prompt in
  quotation marks and a link, **Start with this prompt**, to `newProjectUrl(start)`.
- The studio then shows a signed-out visitor the prompt as sent, and puts it in the message box for a signed-in one
  (`studio/deeplink.ts`).
- One link to the page from the home page's video section, beside "Browse video styles": **Seen one of our videos?**
- **The page takes its list from the Editor's calendar** (`work/08-editor/calendar.md`), days 1 to 3, as it stood on
  26 December at about 15:30 UTC: whoever changes those days changes this page too. They hold V53, V60, V51, V24, V27,
  V01, V13, V32, and V05. V08 is under "Spare": if its counter gets its mark and the calendar gives it a row in those
  three days, it takes the place of whichever film leaves.
- Media in `public/media/seen/`, each the file the calendar posts: for all nine,
  `claude/sprint-07-sound-designer`, `work/07-sound-designer/media/<card>.mp4`. Shrink each:
  `ffmpeg -i V01.mp4 -vf scale=720:1280 -c:v libx264 -crf 26 -preset slow -c:a aac -b:a 128k -movflags +faststart out.mp4`
  Look at the shader films after it: fine grain may need a lower `crf`. Posters: the Editor's
  `media/<card>-cover.jpg`, as WebP; where a card has none, a frame of the video.

## Head and top

- title: `Videos drawn in code with Moody's tools | Moody AI`
- description: `Seen one of our videos? Watch nine of them, see how each was drawn, and start something like it from a prompt you can read and change.`
- keyword: `videos made with moody` (a page to arrive on, not a search to win)
- eyebrow: `Seen in a feed`
- h1: `Seen one of these? Start your own`
- lede: `Nine short videos, what each one is, and how it was drawn. Under each is a prompt that starts something like it. Change any word before you send it.`
- prompt box: discipline `animation`, no format
  - placeholder: `A 20-second explainer on why the Moon shows us one face, drawn in code, with a calm voice`
  - examples: the prompts under V60, V51, and V27 below
- apps: `cutroom`
- related: `text-to-animation`, `ai-video-maker`, `ai-film-maker`
- updated: the day it is built

## Sections

Each caption opens with the title its post carries (the English Shorts title in `posts.md`), so a person can find what
they saw. No numbers are shown. The `card` column is for the builder and is not shown either.

### 1. Films drawn by code

A code film or a shader film has no footage: every surface, light, and movement is written as code and drawn frame by
frame.

| card | Caption | Prompt under it | Start |
| --- | --- | --- | --- |
| V60 | **A robot, a bird, one umbrella.** A 3D film written in C++: it rains, and only one of them is dry. Staged in the manner of C++ 3D Styles by petergpt and contributors (MIT). | A 3D film drawn in code: it is raining, a little robot has an umbrella, and a bird on a wire has none | animation |
| V51 | **A soap bubble's last three seconds.** A shader film with a synthetic voice: each color is computed from how thick the bubble's skin is. | A 20-second explainer drawn in code: a soap bubble's last three seconds, slowed down, and where its colors come from | animation |
| V27 | **Who called the taxi?** A 3D film written in C++: a wet street at night, lit by neon. Look after a recipe of C++ 3D Styles (MIT). | A 3D film drawn in code: a taxi waits on a rainy neon street at 3 a.m., and the passenger is a surprise | animation, style `cf-503` |
| V01 | **A clock falls into a black hole.** A shader film: one program draws every frame, timed to a synthetic voice. | A 25-second explainer drawn by a shader: why a clock falling into a black hole seems to stop for us, with a calm voice | animation |
| V32 | **A fox and the night train.** A film painted by C++ in a storybook manner: every night, a fox waits for the train. Staged in the manner of C++ 3D Styles (MIT). | A storybook film drawn in code: every night a fox waits in the snow for the train, and tonight someone on board sees it | animation |
| V05 | **One equation builds this city.** A shader film: each tower's height comes from one line of math. | A night city drawn by a shader, where one equation sets the height of every tower and then changes | animation |

### 2. Shadows and maps that move

Motion graphics, drawn in code: each piece moves on cue with the voice or the music. Making one needs a plan. The
button under each of these starts something a free account may make instead: a 3D scene on the same subject, with a
picture and the `.blend` file.

| card | Caption | Prompt under it | Start |
| --- | --- | --- | --- |
| V53 | **This church drove across town.** Map Story, with a synthetic voice: Kiruna, Sweden, 2025. Map data: Natural Earth. | Make a low-poly wooden church riding on a long flatbed trailer in Blender. Show me a picture of it and give me the .blend file. | art, 3D object |
| V24 | **Someone is knocking from inside.** Shadow Play, with a synthetic voice. A made-up tale. | Make a speckled egg in a dark room in Blender, with one crack that light comes out of. Show me a picture of it and give me the .blend file. | art, 3D object |
| V13 | **The island that changes hands.** Map Story, with a synthetic voice. Map data: Natural Earth. | Make a small low-poly island in the middle of a river, with a bank on each side, in Blender. Show me a picture of it and give me the .blend file. | art, 3D object |

Under each of the three prompts, in place of no line: `A 3D scene, not the film: free to start. The film's motion graphics need a plan.`

### Spare

Not on the page.

| card | Caption | Prompt under it | Start |
| --- | --- | --- | --- |
| V08 | **How deep does the ocean go?** A shader film with a synthetic voice. Depths to scale, drawings not. | A 30-second explainer drawn in code: going down to the deepest sea floor, with Mount Everest standing on it for size | animation |

## Steps

1. **Find the one you saw.** Read its prompt.
2. **Make it yours.** Change the subject, the look, or the length before you send it.
3. **Answer the agent.** It shows its work in the chat, and you ask for changes there.

## Questions

- **Who made these videos?** Moody's team, with AI agents and the tools Moody ships. None is a customer's work.
- **Did one prompt make each of them?** No. The prompt under a video starts something like it, not a copy of it.
- **Are these from a video model?** No. No video or image model made any of the nine: the pictures are drawn by code. The voices are synthetic.
- **Will mine look the same?** No. The same prompt gives a different result, and you steer it from there.
- **What can I make for free?** `A new account has 300 free credits.` (the number read from the catalog), then
  `FREE_VIDEO` of `site/content/free.ts`, as it stands on `main`. Then: `Making motion graphics like the three above needs a plan. Their buttons start a 3D scene instead.`

## For the Gatekeeper and the builder

- **L35 (bug 25).** The three motion-graphics buttons now open `art`, `3D object`, with no style. The source is
  `AGENT_BLENDER` in `site/content/free.ts`: any account's agent makes 3D work on its own computer and gives the `.blend`
  file and pictures. The prompts take the shape of the catalog's own start "Make a low-poly car I can edit in Blender".
  `PageFilm` needs a way to show the line under those three prompts, and `updated` moves.
- The other six prompts are unchanged. Nobody has seen what a free account gets from them; two ask for 20 and 25
  seconds, and only the *generated* free video is held to 10.
- Not seen working: no prompt above was sent to Moody, so none is shown to give a video like the one above it. Before
  the page ships, someone with an account should send the nine and drop the ones that lead nowhere near.
- A free account has not been seen making a code film or a shader film, so the page says nothing about their cost.
- The facts of V53 (Kiruna) and V13 (Pheasant Island) were checked against search summaries only. Open the sources
  named in each `.json` before the page is public.
- Before it ships, #155's database step must have run (`first-hour.md`).
