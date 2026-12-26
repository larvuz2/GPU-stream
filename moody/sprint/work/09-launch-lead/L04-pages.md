# L04 · The six search pages with the most to gain

**How they are chosen.** By US monthly search volume and keyword difficulty from
`moody/marketing/ads/keywords-moody.csv` on `claude/moody-ads-report` (#146, DataForSEO figures; not checked here), among
narrow searches Moody can serve today, where the page does not answer the yes-or-no or money question first. The much
larger terms ("ai video generator" 246,000, difficulty 65) are left out: a new site is unlikely to rank for them. No page
is thin (all are long), and there is no Search Console data.

| Page | Main term: volume, difficulty | Gatekeeper | Proposal |
| --- | --- | --- | --- |
| /blender-mcp/ | 6,600, 16 | pass | `pages/blender-mcp.md` |
| /blender-on-ipad/ | 3,600, 11 | pass | `pages/blender-on-ipad.md` |
| /ai-film-maker/ | 2,900, 5 | new, not judged | `pages/ai-film-maker.md` |
| /blender-ai/ | 2,400, 5 | new, not judged | `pages/blender-ai.md` |
| /text-to-cad/ | 1,000, 17 | fix, now made | `pages/text-to-cad.md` |
| /blender-on-chromebook/ | 720, 0 | pass | `pages/blender-on-chromebook.md` |

**Seventh, optional:** `pages/ai-storyboard-generator.md` (fixed as asked). "ai storyboard generator" is 880 at difficulty
45, so it no longer makes the six.

**Dropped:** /ai-floor-plan-generator/ (the Gatekeeper: the page already says nearly all of it). One line is worth keeping
for whoever next edits it: "Unlike a generated picture of a plan, this is a drawing: walls have real lengths, and you can
open the DXF elsewhere."

Each proposal changes only what it names. Build the three passed pages first.
