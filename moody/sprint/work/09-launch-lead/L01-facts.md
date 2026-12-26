# L01 · One true page about Moody

Checked 2026-12-26 against the live pages, `moody/catalog.json`, and the control plane's code. Every other launch
text is written from this page. `site/` below means https://moody.tools.

## Fix before any launch (For Gus)

**The home page and /ai-video-maker/ show invented numbers**: "48,000+ images, clips, and songs made", "6,500+
projects started", "12,000+ hours of cloud GPU time". `moody/web/src/landing/proof.ts` on `main` says they are
placeholders, "invented for the page's layout, not measured", to be replaced before the page is promoted. Launching
with them would put false claims in front of Product Hunt and Hacker News. Remove the band, or put measured figures
in `PROOF`. No launch text here uses them.

## Since the first version
- The Product engineer has a commit that removes the figures (`claude/sprint-10-product-engineer`); it is not merged or
  deployed, so the warning above stands until it is.
- The model names below are for reference. No launch text or video names a video or image model, or says "cloud GPU",
  until #148 (which changes the default models) is settled and Gus says whether GPU sizes are on.

## What it is
An AI creative studio that runs in the browser. You describe a film, game, song, design, or 3D scene; an agent plans it
with you, generates the images, video, music, and voices, and builds the work in real creative apps. (site/about/)

## For whom
People who make things and want to see and edit the files, not only get a clip back: short-film and social video
makers, designers, Blender users without a strong GPU, hobby game makers. (This audience is our reading, not a measured fact.)

## Works today
| Fact | Source |
| --- | --- |
| 11 apps open to every account: FilmCraft, Cut Room, HyperFrames, Blender, PhotoCraft, Unreal Engine, Three.js, SoundCraft, LightCraft, VectorCraft, CADCraft | site/about/, catalog.json |
| FilmCraft, LightCraft, VectorCraft, CADCraft can run inside the browser tab with no machine; the Three.js game always does | site/about/ |
| Other apps run on cloud machines (no-GPU, NVIDIA T4, L4, A10) streamed to the tab | site/about/, catalog.json `tiers` |
| Video: ByteDance Seedance 2.5, 4–14 s per clip (up to 30 s on the fast preset), up to 1080p | site/models/ |
| Images: Nano Banana Pro, Muse Image 2. Music: MiniMax Music 3. Effects: ElevenLabs. Speech: Gemini TTS. Through fal | site/models/ |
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
- Plans, billed monthly (yearly also offered): Lite $20 (462 credits a week), Plus $100 (2,423), Ultra $200 (5,077).
  Top-ups need a plan: 1,000 for $10, 2,500 for $25, 10,000 for $100. (site/pricing/, catalog.json)
- Machines are billed by the minute and stop after 10 idle minutes. (site/pricing/)

## What does not work, or not for free. Say this plainly
- **The free credits make conversation, writing, and pictures. Video and cloud machines need a plan** (or credits
  bought or granted). In-tab apps and the in-browser game need no machine. (`control/service.py` `paid_for`)
- Video is made shot by shot; one clip is seconds long, a film is many clips cut together. (site/models/)
- Nuke is team-only. EffectCraft, AniCraft, and the other `soon` apps are not available: never mention them.
- Nothing is installed locally, so it needs a connection; there is no offline mode.
- Cloud apps are streamed, so feel depends on distance to the machine. We have no measured latency to quote.

## Not known. For Gus
- Who signs the launch (name, role, company). Recommendation: Gus, in first person, as the maker.
- Whether the repository or any part of Moody is public and may be linked. Until then no text says "open source" of Moody
  itself. (Several of its apps are open-source software: site/about/.)
- Whether any free credit or discount is wanted for launch. Recommendation: none, the 300 credits are the offer.
- The date. Recommendation: a Tuesday or Wednesday, not before the numbers above are fixed, so not before 2027-01-12.
