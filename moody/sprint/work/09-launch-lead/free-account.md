# L15 · What a free account can make

Read again from `main` at f6434bf (with 9212e77, the glimpse) on 2026-12-27, about 19:30 UTC. **Nothing was tried on a live account.** The live
pricing page and the live Blender pages already say the two new free parts. A free account here has the 300 sign-up
credits, no plan, and no credits bought or granted.

**One sentence that is safe to print:** "A new account gets 300 free credits, no card: the conversation, pictures,
sound, one short glimpse of your idea in motion (a video with sound of up to 5 seconds at 480p, made from a picture once
you say yes), and 15 minutes in a live Blender window. More video and machine time need a plan."

**Do not print** "free videos", a length without "up to", or that motion graphics is free.

| Thing | Free account | Where (`moody/control/`) |
| --- | --- | --- |
| Talk, plan, write, project library | Yes, spends credits | `service.py` `paid_for` |
| Pictures, voice, music, effects, 3D character or prop | Yes, spends credits | `agent.py`, not in `PLAN_TOOLS` |
| Which agent model | Claude Sonnet, not the paid default | `catalog.json` `free_model`; `models.py` `free` |
| **A glimpse: a video with sound, up to 5 s, 480p, from a picture, on a yes** | **Yes, once** | `free.py`; `catalog.json` `free` |
| More video, a redo, speaking characters | No | `agent.py` `PLAN_TOOLS`, `free.clip_problem` |
| **Blender on the agent's own computer** (.blend and renders) | **Yes, spends credits** | `site/content/free.ts` `AGENT_BLENDER` |
| **A live Blender window** | **15 minutes, one machine, on the site only** | `free.py` `engine_left`; `service.py` `free_engine` |
| The same from an MCP client with an API key | **No** | `service.py` `free_engine`: `not user.by_key` |
| Browser game; FilmCraft, LightCraft, VectorCraft, CADCraft in your tab | Yes, no machine | `paid_for` |
| Shader rendered to a video; a film drawn in code | Can, not tried | `agent.py` `tool_shader_render`; `skills/code-film` |
| Motion graphics (Cut Room), HyperFrames, PhotoCraft, SoundCraft, Unreal on a machine | No | `service.py` `startable` |

## Limits a launch answer needs
- The glimpse is 3 to 5 seconds: as long as the balance left pays for, keeping 30 credits for talk (`free.opened`). Credits are held for
  it only inside a video project (`free.hold`). Someone who spends them elsewhere first gets a shorter one, or none.
- It moves a picture the person has seen, and is made only after their yes in the chat. No card with a price comes
  first, and full quality is not offered (`free.py` docblock; `agent.py` `FREE_DRAFT`).
- Throwaway mail domains get no sign-up credits (`free.throwaway`).
- The database table for the free video must exist, or no video opens (`free.claims`). Not checkable from here.

## Two places the live site does not match the code (for the Product engineer)
1. **Home page** (`landing/Pricing.tsx`, `landing/Faq.tsx`): "Engines and video come with a plan" and "first pictures".
   The pricing page says one glimpse and 15 Blender minutes are free. Use `FREE_COVER` from `site/content/free.ts`, and
   end "More video, and more machine time, come with a plan."
2. **`/blender-mcp/`** (`site/content/engines.ts`, "Is Blender MCP free?"): it uses `FREE_MACHINE`, but an API key
   cannot open the free minutes. Say: "MCP is an open protocol and Blender is free. Opening a machine from your own MCP
   client needs a plan or added credits."
