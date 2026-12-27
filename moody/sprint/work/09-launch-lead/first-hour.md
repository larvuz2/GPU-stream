# L18 · The first hour of a visitor from Product Hunt

What is free was read again on 27 December against `main` at f6434bf (steps 1, 2, 5, and 6). Walked on 2026-12-26, 08:35 UTC: the live home and pricing pages' text, signed out, and `main` at `42d2f06` for
everything behind sign-up. **No account was made**; nothing after sign-up was tried. Letters are pull requests in the
Product engineer's `ready.md`.

| Step | What is promised | What `main` does next | Still to repair |
| --- | --- | --- | --- |
| 1. Gallery and first comment | One glimpse of up to 5 s, 15 Blender minutes, then a plan | As below | Nothing |
| 2. Home page | "Start free with 300 credits"; further down "first pictures. Engines and video come with a plan" | The visitor gets a glimpse and Blender minutes too | **The home page undersells and contradicts the launch text** (`free-account.md`, end) |
| 3. Types an idea | The studio opens: "Sign in and Moody starts on this." | A new visitor is asked to sign *in*; the sheet says "free credits for their first pictures" | "Create account" in view (F, M); the sheet's words (`studio/GuestStudio.tsx`) |
| 4. Signs up | "Start with 300 free credits. No card needed." | Throwaway addresses get none, and are told | Nothing |
| 5. Asks for a film | A glimpse with sound, up to 5 s at 480p | A picture first, then one line asking whether to see it move; on a yes, one small movement. A longer idea becomes its strongest moment | **Try it** |
| 6. Asks for another video | | The page says why it stopped and offers the plans; files made can be saved as one zip | Try it |
| 7. Asks for Blender | 15 minutes, one machine | It stops itself with the work saved | Try it |
| 8. Takes a plan from `/pricing/` | Plans | The live page shows "Choose a plan"; where it leads signed out was not followed | |

## The gallery, for someone who signs up free
| Slide or video | Can they do it? |
| --- | --- |
| 1, pick a look, then the film | Only as a glimpse of up to 5 s, not the gallery's code-drawn film. Not tried |
| 2, a 13-shot film cut on a timeline | **No.** One glimpse. The slide says it is a scripted example |
| 3, six looks in code | Not tried: code films may render on free credits |
| 4, memory; 7, floor plan | Should: no plan is asked. Not tried |
| 5 and 6, explainers and motion graphics | **No**: the motion skill starts the Cut Room, which needs a plan. The first comment says so |
| The opening video's Blender table (V37) | Yes, within the 15 minutes or on the agent's own computer. Not tried |

## Before a date
1. One real free account walks steps 3 to 7. It is the only way to know what the launch can promise, and it also shows
   whether the free glimpse is switched on live.
2. The home page's pricing and FAQ say what the pricing page says, and so does the video landing page. The Product
   engineer has a patch for `main` alone (`free-lines.patch`, `ready.md`, 24).
3. "Create account" in view on a phone (F, M), unless someone checks that #155 already fixed it: not rechecked here.
4. The pages that name a cloud machine beside "300 free credits" say it needs a plan (New-user tester, bug 14, live:
   `/unreal-engine-online/`, `/cloud-blender/`, `/blender-render-farm/`, and others). Do not link a launch post to them
   before that.
5. The engineer's branch brought over #155 before any of it merges: its "video and engines come with a plan" line is now
   untrue (`ready.md`, "If #155 is merged").

Settled since the first walk: the pricing page and the Blender pages say what is free, and a limit now shows the person
what was made and the way on.
