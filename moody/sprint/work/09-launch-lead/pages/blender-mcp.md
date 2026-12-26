# Proposal: /blender-mcp/

> **Before building (26 December, #155):** `main` rewrote this page's cost sentences. Keep the structure, examples,
> and questions below, but take every sentence about what is free or needs a plan from `site/content/free.ts`, not
> from here (`../free-account.md`).

**Title:** Hosted Blender MCP server: no add-on, no local Blender | Moody AI

**Opening (add one sentence to the first paragraph):**
> Starting a cloud machine needs a Moody plan (from $20 a month); the 300 free credits for new accounts do not start one.

**New section, "A first session", after "Connect Claude"**
> Ask your client, in words:
> 1. "List the Moody apps and tiers."
> 2. "Start a Blender session on the cheapest tier that fits, and give me the link."
> 3. "Make a 2 m table with four legs, then take a screenshot."
> 4. "Stop the session."

**Question to change, "Is Blender MCP free?"**
> MCP is an open protocol and Blender is free. A Moody cloud machine is not: it needs a plan and spends credits by the
> minute. If you want free, run a Blender MCP add-on beside a Blender on your own computer.

**Question to add, "Hosted or local, which should I use?"**
> Local if you have a capable computer, want the model's code on your own files, and don't mind installing it. Hosted if
> you don't want to install anything, need a bigger machine than you own, or don't want model-written code running on your computer.

**Sibling links:** add /cloud-blender/ and /blender-render-farm/.

**Product engineer check:** that `list_apps` names are as the page lists them, and add the exact `claude mcp add` line
the studio shows (it was not visible to this seat).

**Same commit, the line under the prompt box** (`SitePage.tsx`): it says "Start free with 300 credits. No card needed.",
which contradicts the new opening. On this page use: "300 free credits, no card. Starting Blender needs a plan."
