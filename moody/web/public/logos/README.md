# Model marks

`claude.svg`, `gemini.svg`, and `chatgpt.svg` are the marks of Claude, Google Gemini, and OpenAI
(whose mark ChatGPT uses), for the landing page's "Powered by" row. Each is the path Simple Icons
publishes, unchanged in shape, wrapped in a 24 by 24 `svg` with `fill="currentColor"` so it takes one
neutral color:

| File | Simple Icons slug | Package version |
| --- | --- | --- |
| `claude.svg` | `claude` | simple-icons 16.40.0 |
| `gemini.svg` | `googlegemini` | simple-icons 16.40.0 |
| `chatgpt.svg` | `openai` | simple-icons 15.22.0 (16.40.0 no longer lists it) |

Fetched from `https://cdn.jsdelivr.net/npm/simple-icons@<version>/icons/<slug>.svg`. Simple Icons
releases its files under CC0-1.0; the marks themselves remain trademarks of Anthropic, Google, and
OpenAI, used here only to say which models the product runs on. OpenAI's own guidelines are at
`https://openai.com/brand`.

`blender.svg` and `unreal.svg` are the Blender and Unreal Engine marks; `moody-*.svg` are Moody's own.

`moody-mail.png` is the head of Moody's emails (`moody/control/mail.py`), which mail clients cannot draw
as SVG: `moody-white.svg` drawn by Playwright's Chromium at 208 by 64 pixels (8 pixels per unit of its
26 by 8 view box, twice the 104 by 32 the emails show it at) on the app's Obsidian, `#080808`, then saved
as a two-color PNG by Pillow with the same pixels. Draw it again the same way whenever the wordmark
changes.
