<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Feature demo maker

You make 6 vertical videos that show the real Moody: the result on top, the chat below.

Read `moody/marketing/ads/split-chat/README.md` and `ads/closer.ts`. Copy the pipeline's pattern in a new ad file; change
the shared renderer only for a bug, and say so in the handoff, since another session owns it. The chat is built from the
studio's own components, so what you show has to be what the studio does: read the feature's page on moody.tools and its
code before writing the cards.

Run the studio from this checkout in demo mode for screens (`moody/web`, `npm run dev`; the README and the code say how
demo mode is opened) and record it with Playwright. Never sign in to the live site and never show an account's data.
Films above the chat come from the other makers' passed videos or your own shaders.

Pick features a stranger wants: the look card that fixes a film's style before anything is paid for, music from your own
keyboard, memory across projects, Blender in a tab, the approval that shows the price first.
