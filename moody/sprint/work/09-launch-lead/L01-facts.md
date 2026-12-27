# L01 · One true page about Moody

What is free: read again on 27 December against `main` at f6434bf (`free-account.md`). The rest: checked 2026-12-26 against the live pages, `moody/catalog.json`, and the control plane's code. Every other launch
text is written from this page. `site/` below means https://moody.tools.

## Since the first version
- Read again against `main` at c9e5402 (#148 to #151 are in). The model names below are for reference only: no launch
  text or video names a video or image model, or says "cloud GPU".

## What it is
An AI creative studio that runs in the browser. You describe a film, game, song, design, or 3D scene; an agent plans it
with you, generates the images, video, music, and voices, and builds the work in real creative apps. (site/about/)

## For whom
People who make things and want to see and edit the files, not only get a clip back: short-film and social video
makers, designers, Blender users without a strong GPU, hobby game makers. (This audience is our reading, not a measured fact.)

## Works today
| Fact | Source |
| --- | --- |
| 11 apps are available: FilmCraft, Cut Room, HyperFrames, Blender, PhotoCraft, Unreal Engine, Three.js, SoundCraft, LightCraft, VectorCraft, CADCraft. Not all of them free: see below | site/about/, catalog.json |
| FilmCraft, LightCraft, VectorCraft, CADCraft can run inside the browser tab with no machine; the Three.js game always does | site/about/ |
| Other apps run on cloud machines (no-GPU, NVIDIA T4, L4, A10) streamed to the tab | site/about/, catalog.json `tiers` |
| Video: Kling 4.5 by default, 3–43 s per clip, 480p draft first, then 1080p; other models in Settings | site/models/ |
| Images: Nano Banana 2 by default; others in Settings. Music: MiniMax Music 3. Effects: ElevenLabs. Speech: Gemini TTS | site/models/ |
| A video waits on a card with its price; nothing is made until you press Generate, unless you turn that off. The free glimpse has no card: a yes in the chat makes it (`free.py`) | site/ai-video-generator/ |
| Agent model: Claude Opus 5.6 by default, other Claude models and other labs' models selectable | site/models/ |
| You can take over any app and edit by hand | site/about/ |
| Files and results are kept in a project library | site/ |
| Bring your own Anthropic key: Anthropic bills Claude, credits pay the rest | site/pricing/ |
| MCP endpoint: Claude or another MCP client can open sessions, run Python in Blender, take screenshots | site/blender-mcp/ |
| Moody does not train its own AI models on your projects and does not sell your content | site/privacy/ |
| You keep your rights in what you put in and what it makes | site/terms/ (do not turn this into a "commercial rights" claim) |
| Contact: hello@moody.tools | site/privacy/ |

## Money
- 300 free credits, no card. 1 credit = $0.01. (site/pricing/)
- Plans, billed monthly (do not say yearly: see `launch.md`): Lite $20 (462 credits a week), Plus $100 (2,423), Ultra $200 (5,077).
  Top-ups need a plan: 1,000 for $10, 2,500 for $25, 10,000 for $100. (site/pricing/, catalog.json)
- Machines are billed by the minute and stop after 10 idle minutes. (site/pricing/)

## What does not work, or not for free. Say this plainly
- **The free credits make conversation, pictures, sound, one short glimpse of the idea in motion (a video with sound
  of up to 5 s at 480p, made from a picture once the person says yes), and 15 minutes of live Blender. More video and
  machine time need a plan.** In-tab apps and the in-browser game need no machine. Free
  accounts run Claude Sonnet. The whole table is `free-account.md`. (`control/free.py`, `catalog.json` `free`)
- Video is made shot by shot; one clip is under a minute, a film is many clips cut together. (site/models/)
- Nuke is team-only. EffectCraft, AniCraft, and the other `soon` apps are not available: never mention them.
- Nothing is installed locally, so it needs a connection; there is no offline mode.
- Cloud apps are streamed, so feel depends on distance to the machine. We have no measured latency to quote.

## Not known. For Gus
- Who signs the launch (name, role, company). Recommendation: Gus, in first person, as the maker.
- Whether the repository or any part of Moody is public and may be linked. Until then no text says "open source" of Moody
  itself. (Several of its apps are open-source software: site/about/.)
- Whether any free credit or discount is wanted for launch. Recommendation: none, the 300 credits are the offer.
- The date. Recommendation: a Tuesday or Wednesday, not before 2027-01-12, and only once the list in `L05-launch-day.md` is done.
