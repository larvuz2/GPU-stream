# L15 · What a free account can make

Read from `main` at `22415d1` on 2026-12-26. **Nothing was tried on a live account.** For the Editor, the makers, and
whoever writes a page. A free account here is one with the 300 sign-up credits (`signup_credits`), no plan, and no
credits bought or granted.

**One sentence that is safe to print:** "300 free credits cover the conversation, writing, pictures, and sound. Video
from a video model, and creative apps on cloud machines, need a plan."

**Do not print** "free video", and do not print that *no* video can be made free (see the two "can, not tried" rows).

The one rule: `Sessions.paid_for` (`control/service.py`) asks for a plan, or credits bought or granted, before a video
model or one of the apps on a cloud machine. Everything else spends credits, or spends none.

| Thing | Free account | Where in the code (`moody/control/`) |
| --- | --- | --- |
| Talk, plan, write, keep a project library | Yes, spends credits | `service.py` `paid_for`, its docblock |
| Pictures | Yes, spends credits | `agent.py` `generate_image`: in `SPENDING_TOOLS`, not in `PLAN_TOOLS` |
| Voice, music, sound effects, splitting a song | Yes, spends credits | `generate_audio`, `audio_stems`: the same two lists |
| 3D character or prop from a picture | Yes, spends credits | `game_character`, `game_prop`: the same two lists |
| Browser game (Three.js) | Yes, no machine | `catalog.json` `tab: game`; `paid_for` docblock |
| FilmCraft, LightCraft, VectorCraft, CADCraft in your tab | Yes, no machine; the agent's turns spend credits | `test_plans.py` `test_a_browser_engine_runs_without_a_plan` |
| Documents, PDFs, files made with code | Yes, on the agent's own workspace, by the minute | `Sessions.workspace`; `test_plans.py`, sign-up credits test |
| Live shader on the page | Yes, the agent's turns spend credits | `agent.py` `shader_check` |
| **Shader rendered to an MP4** | **Can, not tried** | `agent.py` `tool_shader_render`: no plan check; "It spends nothing" |
| **3D film drawn in C++ (code-film), edits on the workspace** | **Can, not tried** | `skills/code-film/SKILL.md` renders with `workspace(...)`, which asks no plan |
| Motion-graphics video | No, as the skill is written | `skills/motion/SKILL.md`: `engine_start("cutroom", "cpu")`, which `Sessions.startable` refuses |
| Cut Room, HyperFrames, Blender, PhotoCraft, SoundCraft, Unreal on a cloud machine | No | `Sessions.startable` |
| Generated video: a new shot, a redo, speaking characters, a draft made full | No | `PLAN_TOOLS` |
| A video model reached another way (`fal_run`, `media_edit`, `treg_call`) | No | each calls `paid_needed` for a video model |
| A project's MCP client starting an app on a cloud machine | No | `Sessions.start` |

**"Bought credits" for a new account means a plan first:** credit packs are sold on a plan (`support.md`, 6).

**How far 300 credits go is not known.** Nobody has run a free account through any row. A workspace minute costs under
one credit (the `cpu` tier at $0.38 an hour plus 15%, `catalog.json`); the agent's own turns are the larger part.

## Two things for someone to settle
1. **Try the two "can" rows on a real free account.** If they work, a free account can get a finished video with sound,
   which is a better first hour than any line we have. Until then, promise nothing.
2. **Motion graphics** might also run on the workspace, which has the Cut Room's image and commands
   (`skills/cutroom/SKILL.md`, "Your workspace or the Cut Room"). The motion skill does not say to, so the table says no.

## Held against the launch texts
- Changed: `L02-product-hunt.md` (description, first comment, answer 2), `L02-show-hn.md` (limits), `press-kit.md`,
  `support.md` (1), `L01-facts.md`. "Cloud machines need a plan" was wrong as written: the workspace is one.
- Left as they are: the page proposals' "Cloud machines need a plan" lines. A person can start no other machine.
- For the Product engineer: "Free to start, not to render" on `/text-to-animation/` (`ready.md`, 17) is wider than the
  code if the two "can" rows work. Its second sentence, which names the three routes, holds.
