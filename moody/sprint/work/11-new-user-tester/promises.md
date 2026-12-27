# Free, video, Blender, and plans: the sentences that break the rule (card T12)

Read on the live site, signed out, about 08:35 UTC on 26 December: the 57 sitemap pages, `/llms.txt`, and
`/llms-full.txt`, one a second. HTML only, so text a page builds after it loads (dialogs, the studio) was not read.
The rule is `web/src/site/content/free.ts` and `control/free.py`: a free account gets one video (10 s, 480p) and 15
minutes of live Blender; the agent's own Blender needs no machine; every other machine and more video need a plan or
added credits.

## A. Says less than the account gets (loses people at the door)

| Page | Sentence | Code |
| --- | --- | --- |
| `/` | "Every account starts with 300 free credits for its first pictures. Engines and video come with a plan" | `landing/Pricing.tsx:181` |
| `/` | "300 credits for your first pictures" (Start free) | `landing/Pricing.tsx:82` |
| `/` (FAQ) | "no card, which make its first pictures. Engines and video come with a plan of ..." | `landing/Faq.tsx:74` |
| `/ai-video-maker/` | "Free credits make your first pictures; videos come with a plan" (lede, description, FAQ) | `video-landing/page.ts:41,325`, `VideoLanding.tsx:184` |
| `/llms.txt` | the same line, beside "The free credits also cover one short video" | `video-landing/page.ts:41` |
| `/terms/` | "Some features, such as cloud apps and video generation, need a paid plan." | legal text: Gus's call |
| `/ai-architecture-generator/` | "Blender runs on a cloud machine charged by the minute, so the free credits cover the first steps" (the agent also has Blender with no machine) | `site/content` |

## B. Says more than the account gets (the next step refuses)

None of these says anywhere on the page that a plan or added credits are needed for the machine it describes.

| Page | What a free reader takes from it | What happens |
| --- | --- | --- |
| `/unreal-engine-online/` | "Machines spend credits by the minute ...; new accounts start with 300 free credits": Unreal can be tried free | Unreal does not start without a plan or added credits |
| `/pricing/` | Lists Unreal and other live machines; only video and Blender minutes are described as free | Nothing says Unreal needs a plan |
| `/ai-video-editor/` | "FilmCraft on a cloud machine [is] charged by the minute, and every account starts with 300 free credits" | The cloud FilmCraft does not start |
| `/cloud-blender/`, `/blender-render-farm/`, `/blender-ai/` | 300 free credits pay for Blender machines, "larger machine" included | 15 minutes on the smallest GPU only |
| `/ai-rigging/`, `/ai-3d-model-generator/`, `/ai-texture-generator/`, `/pixel-art-generator/`, `/ai-game-maker/`, `/ai-cad/`, `/text-to-cad/` | A Blender or app machine "is billed by the minute", plans "when the starting credits run out" | Same: 15 minutes of Blender, no other machine |

Fix for B: add `FREE_MACHINE` or `BEYOND_FREE` from `free.ts` where each page first names a machine and the free
credits. For A: use `FREE_COVER` and `BEYOND_FREE`.

## Also seen

- `/pricing/` still says "billed monthly or yearly" and no page gives a yearly price (bug 6).
- Not checked: whether the free video and Blender minutes work on the live service.
