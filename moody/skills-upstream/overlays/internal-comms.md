---
description: Write a team's internal communications in the formats teams use: a 3P update (progress, plans, problems), a newsletter, FAQ answers, or a status, leadership, project, or incident update. The text goes in the reply; a file of it is docx's or pdf's.
disciplines: all
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

## In Moody

Below is Anthropic's `internal-comms` skill as its authors wrote it. Where it and this section
differ, this section holds.

- "My company" is the person's own team or company. Read the guideline for the kind of message in
  `examples/` with the Read tool, under the base directory the Skill tool names.
- The examples gather from Slack, Google Drive, and email. Moody connects none of those for the
  person: read them with `http_request` where the person keeps a key for the service in their
  Secrets, take what is in the project's library, or ask the person for what the message covers.
  Never invent it.
- Write the message in the reply. Nothing is posted or sent anywhere unless the person asks, and
  `http_request` asks them before any request that is not a read.
