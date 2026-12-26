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
- Media in `public/media/seen/`, from `claude/sprint-07-sound-designer`, `work/07-sound-designer/media/<card>.mp4`.
  The eight delivered files are about 55 MB, so shrink each:
  `ffmpeg -i V01.mp4 -vf scale=720:1280 -c:v libx264 -crf 26 -preset slow -c:a aac -b:a 128k -movflags +faststart out.mp4`
  Look at the shader films after it: fine grain may need a lower `crf`. V14 is already there as
  `media/motion/words-read-before.mp4` (same length, and the same picture at the one frame compared; its sound was not
  compared). Posters: the Editor's `media/<card>-cover.jpg`, as WebP; where a card has none,
  a frame of the video.

## Head and top

- title: `Videos drawn in code with Moody's tools | Moody AI`
- description: `Seen one of our videos? Watch eight of them, see how each was drawn, and start something like it from a prompt you can read and change.`
- keyword: `videos made with moody` (a page to arrive on, not a search to win)
- eyebrow: `Seen in a feed`
- h1: `Seen one of these? Start your own`
- lede: `Eight short videos, what each one is, and how it was drawn. Under each is a prompt that starts something like it. Change any word before you send it.`
- prompt box: discipline `animation`, no format
  - placeholder: `A 20-second explainer on why the Moon shows us one face, drawn in code, with a calm voice`
  - examples: the prompts of videos 1, 3, and 7 below
- apps: `cutroom`, `blender`, `cadcraft`
- related: `text-to-animation`, `ai-video-maker`, `ai-film-maker`, `blender-online`, `ai-floor-plan-generator`
- updated: the day it is built

## Sections

### 1. Films drawn by code

A code film or a shader film has no footage: every surface, light, and movement is written as code and drawn frame by
frame.

| # | Caption | Prompt under it | Start |
| --- | --- | --- | --- |
| 1 | What falls into a black hole. A shader film: one program draws every frame, timed to a synthetic voice. | A 25-second explainer drawn by a shader: why a clock falling into a black hole seems to stop for us, with a calm voice | animation |
| 2 | One street, six looks. A 3D film written in C++: clay, neon rain, ink, cut paper, blueprint, pixels. Looks after recipes of C++ 3D Styles by petergpt and contributors (MIT). | A 3D film drawn in code: someone with an umbrella walks down my street at night, in the rain | animation, style `cf-503` |
| 7 | One more pancake. A 3D film written in C++, made to look like clay. Look after a recipe of C++ 3D Styles (MIT). | A 3D clay film drawn in code: a chef bear adds one pancake too many, and a mouse is underneath | animation, style `cf-4` |
| 8 | The last seconds before totality. A shader film of a solar eclipse, with a synthetic voice. | A 20-second shader film of the last seconds before a total solar eclipse, with a voice that says when it is safe to look | animation |

### 2. Words and maps that move

Motion graphics: the voice comes first, and each piece lands on the word that names it. These need a plan or added
credits.

| # | Caption | Prompt under it | Start |
| --- | --- | --- | --- |
| 3 | The island that changes hands twice a year. Map Story. Map data: Natural Earth. | A vertical map story about a river island that two countries take turns to run | animation, Motion graphics |
| 4 | You read this word before you knew it. Bold Words. | A vertical word video that shows the Stroop effect by making the viewer try it | animation, Motion graphics |

### 3. Drawings and 3D scenes

The agent has Blender on its own computer: it makes and renders 3D work there and gives you the `.blend` file and
pictures, with no machine for you to start. (The text of `AGENT_BLENDER` in `free.ts`; use the constant.)

| # | Caption | Prompt under it | Start |
| --- | --- | --- | --- |
| 5 | A floor plan that is a drawing. Drawn in CADCraft, saved as DXF. The chat in the video is an illustration. | A floor plan of a 55 square meter flat with one bedroom, drawn to scale with dimensions and furniture | architecture, Interior |
| 6 | The marble run. Built in Blender by a script; the marbles' bounces are simulated. | A wooden marble run on a pegboard in Blender, with real physics, and one gold marble that arrives last | animation |

The page shows the videos by their numbers within each section: 1, 2, 7, 8; 3, 4; 5, 6.

## Steps

1. **Pick the one you saw.** Read its prompt.
2. **Make it yours.** Change the subject, the look, or the length before you send it.
3. **Answer the agent.** It shows its work in the chat, and you ask for changes there.

## Questions

- **Who made these videos?** Moody's team, with AI agents and the tools Moody ships. None is a customer's work.
- **Did one prompt make each of them?** No. The prompt under a video starts something like it, not a copy of it.
- **Are these from a video model?** No. No video or image model made any of the eight: the pictures are drawn by code or
  by the app named. The voices are synthetic.
- **Will mine look the same?** No. The same prompt gives a different result, and you steer it from there.
- **What can I make for free?** `They cover your first pictures and one short video with sound; more video comes with a
  plan.` (the constant `FREE_START`, after "A new account has 300 free credits.", both read from the catalog). The
  motion graphics above need a plan.

## For the Gatekeeper and the builder

- Not seen working: no prompt above was sent to Moody, so none is shown to give a video like the one above it. Before
  the page ships, someone with an account should send the eight and drop the ones that lead nowhere near.
- A free account has not been seen making a code film or a shader film, so the page says nothing about their cost.
- Video 3's facts (Pheasant Island) and video 4's were checked against search summaries only. Open the sources before the
  page is public.
- Before it ships, #155's database step must have run (`first-hour.md`).
