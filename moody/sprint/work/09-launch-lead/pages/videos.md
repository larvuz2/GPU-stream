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
- **The page takes its list from the Editor's calendar** (`work/08-editor/calendar.md`), days 1 to 3, as read at about
  12:30 UTC on 26 December: whoever changes those days changes this page too. Days 1 to 3 hold V48, V05, and V29, which
  the Gatekeeper asked for, and V27, which became the first post after the verdict.
- Media in `public/media/seen/`, each the file the calendar posts: for V30 and V35 the Editor's `V30-b.mp4` and
  `V35-c.mp4`, for the other seven `claude/sprint-07-sound-designer`, `work/07-sound-designer/media/<card>.mp4`. Each
  is 5 to 11 MB, so shrink it:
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
  - examples: the prompts under V27, V01, and V29 below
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
| V27 | **Who called the taxi?** A 3D film written in C++: a wet street at night, lit by neon. Look after a recipe of C++ 3D Styles by petergpt and contributors (MIT). | A 3D film drawn in code: a taxi waits on a rainy neon street at 3 a.m., and the passenger is a surprise | animation, style `cf-503` |
| V01 | **A clock falls into a black hole.** A shader film: one program draws every frame, timed to a synthetic voice. | A 25-second explainer drawn by a shader: why a clock falling into a black hole seems to stop for us, with a calm voice | animation |
| V29 | **One paper bird wants out.** A C++ film made to look like papel picado in the wind. Look after a recipe of C++ 3D Styles (MIT). | A film drawn in code in Mexican cut paper: a pink paper bird works itself free and flies off | animation, style `cf-286` |
| V52 | **Four notes from one string.** A shader explainer: the shapes of a plucked string, computed. | A 20-second explainer drawn in code: one string plays four notes, and I see its shape for each | animation |
| V30 | **One more pancake.** A 3D film written in C++, made to look like clay. Look after a recipe of C++ 3D Styles (MIT). | A 3D clay film drawn in code: a chef bear adds one pancake too many, and a mouse is underneath | animation, style `cf-4` |
| V05 | **One equation builds this city.** A shader film: each tower's height comes from one line of math. | A night city drawn by a shader, where one equation sets the height of every tower and then changes | animation |

### 2. Shadows and maps that move

Motion graphics, drawn in code: each piece moves on cue with the voice or the music. These need a plan or added credits.

| card | Caption | Prompt under it | Start |
| --- | --- | --- | --- |
| V48 | **There was a giant on the wall.** Shadow Play, with a synthetic voice. | A vertical shadow play: a child sees a giant on the bedroom wall, and a candle shows it is a mouse | animation, Motion graphics, style `mo-shadow` |
| V13 | **The island that changes hands.** Map Story, with a synthetic voice. Map data: Natural Earth. | A vertical map story about a river island that two countries take turns to run | animation, Motion graphics, style `mo-map` |

### 3. Choosing the look

| card | Caption | Prompt under it | Start |
| --- | --- | --- | --- |
| V35 | **Choose the look before the film.** One lighthouse harbor in three looks. The chat in the video is an illustration. | A short film about a lighthouse in a harbor at night. Show me pictures of three looks to choose from first | animation |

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
  `FREE_VIDEO` of `site/content/free.ts`, as it stands on `main`. Then: `The motion graphics above need a plan or added
  credits.`

## For the Gatekeeper and the builder

- Not seen working: no prompt above was sent to Moody, so none is shown to give a video like the one above it. Before
  the page ships, someone with an account should send the nine and drop the ones that lead nowhere near.
- A free account has not been seen making a code film or a shader film, so the page says nothing about their cost.
- V13's facts (Pheasant Island) were checked against search summaries only. Open the sources before the
  page is public.
- Before it ships, #155's database step must have run (`first-hour.md`).
