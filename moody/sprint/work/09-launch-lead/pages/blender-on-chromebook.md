# Proposal: /blender-on-chromebook/

> **Before building (26 December, #155):** `main` rewrote this page's cost sentences. Keep the structure, examples,
> and questions below, but take every sentence about what is free or needs a plan from `site/content/free.ts`, not
> from here (`../free-account.md`).

**Title:** Blender on a Chromebook: no Linux, no install | Moody AI
**Description:** Run desktop Blender in a Chrome tab on a cloud machine. No Linux setup. What it costs, and the
keyboard and touchpad settings that matter.

**Opening (replace the first paragraph):**
> Yes, you can use Blender on a Chromebook without installing anything: Blender runs on a cloud machine and streams into
> a Chrome tab, so it does not depend on the Chromebook's processor. Cloud machines need a plan, from $20 a month; the
> 300 free credits for new accounts do not start one.

**New section, "Install it, or run it in the cloud?"** (a two-row table)
| | Blender in the Linux environment | Blender on a cloud machine |
| --- | --- | --- |
| Cost | Free | A plan, then credits by the minute |
| Needs | A model that supports Linux, and permission to turn it on | A steady connection |
| Speed | Depends on the Chromebook | Depends on the machine size you pick |

> If your Chromebook runs Blender well enough locally, use that. This is for when it can't.

**Sibling links:** add /blender-on-ipad/, /blender-render-farm/, /cloud-workstation/.

**Same commit, the line under the prompt box** (`SitePage.tsx`): it says "Start free with 300 credits. No card needed.",
which contradicts the new opening. On this page use: "300 free credits, no card. Starting Blender needs a plan."
