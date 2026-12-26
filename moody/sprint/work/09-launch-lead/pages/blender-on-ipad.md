# Proposal: /blender-on-ipad/

> **Before building (26 December, #155):** `main` rewrote this page's cost sentences. Keep the structure, examples,
> and questions below, but take every sentence about what is free or needs a plan from `site/content/free.ts`, not
> from here (`../free-account.md`).

**Title:** Blender on iPad: run the desktop Blender in Safari | Moody AI
**Description:** There is no official Blender app for iPad. You can run desktop Blender on a cloud machine in Safari.
What it costs, what touch and Pencil can do, and what they can't.

**Opening (replace the first paragraph):**
> Yes, you can use Blender on an iPad, but not as an installed app: Blender runs on a cloud machine and streams to
> Safari. Moody's cloud machines need a plan (from $20 a month); the 300 free credits for new accounts do not start one.
> A keyboard and trackpad make modeling much easier. Apple Pencil works as a pointer, without pressure.

**New section, "Is there a Blender app for iPad?"**
> Not an official one that you can install today. Blender showed a tablet prototype in 2025 and reported in early 2026
> that iPad work was on hold. Check blender.org for the current state. Until then the choices are to mirror Blender from
> a computer you own, or to run it on a cloud machine, as here.

Source to verify before building: appleinsider.com/articles/26/02/26/blender-shelves-ipad-app-says-its-focusing-on-android-tablets-first
(found by search; this machine cannot open it or blender.org, so open it before building). Link the source on the page.

**Example to add under "Let the agent do the fiddly parts":**
> Try: "Make a shelf 80 cm wide with three boards, 2 cm thick. Show me a small render before anything else."

**Questions to add:**
> **Do I need a computer at home?** No. The machine is in the cloud.
> **What happens if my Wi-Fi drops?** The picture stops until you reconnect. A machine with no input for 10 minutes
> saves and stops; a running render finishes first.

**Sibling links:** /blender-on-chromebook/, /blender-online/, /pricing/ (already linked), add /blender-render-farm/.

**Product engineer check:** the reconnect answer.

**Same commit, the line under the prompt box** (`SitePage.tsx`): it says "Start free with 300 credits. No card needed.",
which contradicts the new opening. On this page use: "300 free credits, no card. Starting Blender needs a plan."
