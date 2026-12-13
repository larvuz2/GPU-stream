---
description: Build a page as a React and TypeScript project with Tailwind and shadcn/ui components in your workspace, bundled to one HTML file. Only for an app whose state, views, or components a hand-written page cannot carry; any other page is written whole for artifact, with frontend-design.
disciplines: technology, experiences
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

## In Moody

Below is Anthropic's `web-artifacts-builder` skill as its authors wrote it. Where it and this
section differ, this section holds.

- "A claude.ai artifact" here is a page published with Moody's `artifact`. Publish the bundle by
  its `path` (`my-app/bundle.html`), never as `html`: `artifact` reads it from your workspace as it
  is, up to 1 MB. To change it, change the app, bundle it again, and publish it again with the same
  `name` and `path`. Where the page can be written by hand, loading React, ReactDOM, and Tailwind
  from the hosts `artifact`'s description allows, write it that way instead of building.
- Run the scripts with `workspace`, in the project's folder: they are at `{skill_dir}/scripts/`
  there (`bash {skill_dir}/scripts/init-artifact.sh my-app`). The base directory the Skill tool
  names is only for reading the skill's text. Node and pnpm are installed, and the scripts fetch
  the rest from the npm registry.
- Before `bundle-artifact.sh`, delete the `<link rel="icon" ...>` line from `index.html` and add
  `"@parcel/resolver-default": { "packageExports": true }` to `package.json`: Parcel resolves
  neither today's Vite template's icon nor the Radix packages without them.
- A bundle over 1 MB is not published: `artifact` refuses it from its size. Keep it with
  `library_keep` for the person to download, and say plainly that it is not published.
- The page follows `artifact`'s rules once published: no requests, frames, or navigation, and
  nothing loaded from a host its description does not list.
