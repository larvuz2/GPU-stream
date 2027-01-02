<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Writing a skill for Moody's agent

A skill is what Moody's agent knows about doing one kind of work well: which questions to ask,
which commands to run in which order, what good looks like, how long it takes, and where the
edges are. The agent's tools let it reach an engine; a skill is why what it does there is worth having.
This guide is for the people and agents who add one.

## What a skill is

A folder under `moody/skills/` with a `SKILL.md` and, where it needs them, more Markdown files it
links to:

```text
moody/skills/<name>/
  SKILL.md                 front matter, then the skill
  references/<topic>.md    detail a stage needs: a command reference, a prompting guide
```

The folder's name is the skill's name. `SKILL.md` opens with front matter:

```text
---
name: soundcraft
description: One paragraph: what the skill makes, with whom, and when to use it.
disciplines: music, media
---
```

| Field | Meaning |
|---|---|
| `name` | The skill's name, the same as its folder. The folder is what the loader reads. |
| `description` | What the agent always sees of the skill, and decides by whether to open it. Say what the skill is for and when it applies. |
| `disciplines` | Optional. Which projects read the skill; see [Which projects read a skill](#which-projects-read-a-skill). |
| `listed` | Optional. `listed: false` leaves the skill offered and openable by name, without its description in the agent's list: for one opened only where the person names it or another skill sends the agent to it (`storytelling`, `v2`, `previs-film`, `hyperframes`). The system prompt names in one line those the person may ask for (`UNLISTED_GUIDES`). |
| `operator_tools` | Optional, in a skill named after an app. Tools that app's operator gets beside its template's (`moody/agents/_operator.md`): `operator_tools: unreal_projects, unreal_assets, unreal_open`. Each has to be a tool the agent has. |

Each field is one `key: value` line. The loader reads nothing else of YAML: no multi-line values,
no nested keys.

## How a skill is loaded

`read_skills` and `skills_for` in `moody/control/definitions.py` decide which skills a project is
offered, and the agent's loop (the Claude Agent SDK, `moody/control/loop.py`) loads them. Their
docblocks are the reference. What a writer needs to know:

- **Only the description is always in context.** At the start of a turn the skills the project is
  offered are copied, each folder but its fonts, archives, and schemas, into the turn's working
  directory, and the loop lists them to the agent by name and `description`. Nothing else of a skill is in the prompt. So the
  description is what the agent decides by: a skill whose description does not say when it
  applies is not opened when it should be. No description asks to be read before the agent's
  first reply: the agent writes its first words, then opens a skill in the same step.
- **Descriptions are budgeted.** At most 350 characters each, and 9,000 for the whole list, held by
  `moody/control/test_budgets.py` with the prompt's size, the studio skill's, and how many of Moody's own
  skills are listed (25, which is how many there are). A new skill is usually a page of an existing one, and one that
  has to be listed takes the place of one the agent never chooses itself: `blood` is opened only where the person names
  it, so it stands in the prompt by name (`UNLISTED_GUIDES`) and not in the list.
- **A skill folded into another keeps its name.** `MOVED` in `moody/control/toolbox.py` maps the old name
  to the page that holds it now (`animated-short`, `beat-sampling`, `bloodshot`, `retina`), so saved work and
  subagents that open it by name get that page.
- **A kind's opening card is the one exception.** A project's first turn is handed the section of
  its kind's reference headed "The opening card" with its state, so the first answer needs no
  skill opened; keep that section whole on its own (the card and what each answer leads to).
- **The body is loaded when the agent opens the skill**, with the loop's skill tool, and stays in
  the conversation from then on. It arrives with the skill's base directory, which is what the
  paths in its text are relative to.
- **A reference is read when the body sends the agent to it.** A link such as
  `[editing](references/editing.md)` is a path under the base directory, and the agent reads that
  file with the loop's read tool when the stage it is at needs it. Any file of the skill's folder
  can be read this way; nothing outside the offered skills' folders can, so a link that leaves the
  skill's folder leads nowhere. Say in the body when each reference is needed ("before the first
  cut, read ..."): a reference nothing points to at the right moment is not read.
- **A subagent whose definition names the skill starts with its body loaded**
  (`skills:` in `moody/agents/<name>.md`; an engine's operator reads the skill named after its
  app), and reads the references the same way.
- **So length is paid for when the skill is used**, not on every turn: the description on every
  turn of every project offered the skill, the body from the turn that opens it, a reference from
  the step that reads it. Keep the description to a paragraph, put in the body what the agent
  needs for every job the skill covers, and move what only one stage needs into a reference.
- **A change to a skill reaches a project at its next turn** after a deploy. A conversation that
  opened the skill before keeps the text it read until it opens the skill again. Do not write
  anything into a skill that changes with the work: the project's state arrives with the
  person's message each turn.

### Which projects read a skill

| The skill | Is read for |
|---|---|
| has `disciplines: media, animation` | projects of those disciplines (ids of `moody/catalog.json`, `disciplines`) |
| has `disciplines: all` | every project |
| has no `disciplines` and is named after a catalog app (`filmcraft`, `unreal`) | the disciplines whose `engines` list that app |
| has no `disciplines` and is named after no app | every project |

An engine's skill is normally named after its app and has no `disciplines` line, so the catalog
decides who reads it: add the app to a discipline's `engines` and that discipline's projects get
the skill. A skill for every project says so with `disciplines: all`, which is the one place that
is said; the loader names no skill. `moody/skills/studio` is that skill today: how a production
runs across engines.

One consequence to design for: the agent can start an engine that is not one of its discipline's,
and then that engine's skill is not among those it is offered, nor is the engine's operator. A
skill whose engine is useful beyond its disciplines lists them in `disciplines`.

## The structure that works

The sections below are the ones the existing skills converged on. Keep their order, so the agent
finds the same thing in the same place in every skill.

1. **When this applies.** The disciplines, formats, and requests the skill is for, and what is
   another skill's job, by name.
2. **The collaboration loop.** How one step goes: propose with a recommendation and a reason, ask
   with `ask_user`, execute exactly what was chosen, show the result, record it in the plan and
   the library. What a question is about (a draft, a plan, the choices) is written in the reply
   before it, since the card shows only the question and its options, and `ask_user` sends back
   one that points at something nothing on screen shows. Name the checkpoints where the agent
   always asks first. A question's
   recommendation is `ask_user`'s `recommended`, which the page marks: where the skill writes out
   options, their text is only the options, and a line beside them says which one to recommend
   and when.
3. **The questions to ask first.** What only the person can answer, as questions with two to five
   short options, and what the agent decides by itself and reports.
4. **Recipes.** The work as numbered steps, each with the exact tool call: the tool, the method,
   the parameters with their units, what the answer looks like, and what a failure looks like and
   what to do then. A long command reference goes in `references/`.
5. **Taste.** The rules a professional follows that a tool does not enforce. Say them as rules
   with their reason, not as adjectives.
6. **Time.** How long each step takes, which machine tier its work needs, and when to stop the
   engine. A skill never has the agent ask about spending, quote a price, or keep a budget: the
   person sees their credits go down and the results come in.
7. **What is not possible yet.** Every limit the agent would otherwise discover by failing, and
   what to offer instead. A skill never presents a missing or partial feature as working.
8. **Hand-offs.** What the engine exports for which other engine, in which format, into
   `handoff/<from app id>-to-<to app id>/` of the project's folder, and what it accepts from
   others. `moody/skills/studio` holds the convention; the engine's skill
   holds the exact recipe for its side.
9. **Show your work.** How the agent makes this engine's work in progress visible with `preview`:
   the engine's own commands that write a frame, a range, a page, or a render into `previews/` of
   the project's folder, each one already run. The skill gives the commands; how long or how
   large a preview is stays the agent's judgment for the moment, never a number in the skill.
   `moody/skills/studio` holds when to preview and how the tool behaves.

A skill whose work moves (a film, an animation, a render, a page with a timeline) names the
`studio` skill's `references/sound.md` in a line, plans sound with the picture, and has it among its
checks before delivery. It never makes silence the default, and never waits for a plug-in, a
connector, or a recording from the person. `test_sound_standard.py` holds this.

Write to the agent as "you", in the imperative, about the person as "the person". Name tools and
their parameters as they are in `TOOLS` (`moody/control/agent.py`).

## Driving an engine from a skill

- An engine with a command channel is driven with `engine_call(engine_id, method, params)`, which
  reaches the launcher's `<app id>_call` function for the app the engine runs. The skill lists the
  methods it uses, with parameters and units. FilmCraft's skill uses `engine_call(engine_id, method,
  params)`, the same call for a FilmCraft engine.
- An engine without one is driven with `engine_exec(engine_id, command)` (a shell in the engine's
  environment) and by the person on its screen (`engine_show`, `engine_screenshot`).
- Files between engines are confirmed with `engine_files(engine_id, path)` before the next engine
  opens them. A running engine does not see what another wrote after it started:
  `engine_files.send(from_engine_id, path, to_engine_id)` carries the file across, and an engine started
  afterwards finds it by itself.
- An app the catalog marks `"machine": false` (the Score Room) runs in the person's browser and on no
  machine: it is driven with `engine_call` alone, has no shell or project folder, and nothing is sent into it
  with `engine_files.send`. Its skill says what to do where the person's tab is not in front.

## Every command was run before it was written down

A skill holds only commands its writer ran, against the version of the engine the catalog starts,
and saw do what the skill says. That rule is what makes a skill worth more than a guess:

- Run each `engine_call` method with the parameters as written, and copy the names, units, and the
  shape of the answer from what came back, not from documentation or memory.
- Run each shell command in a running engine (`engine_exec`), in the project's folder.
- Where a command could not be run (the engine is not built yet, the license is missing), leave it
  out. Write the step under "What is not possible yet" instead, and say what was not verified in
  the change that adds the skill.
- When the engine's version moves, run the recipes again before the skill is called current.

## A skill made from a tutorial

A method someone shows in a tutorial becomes a skill of Moody's own, credited where it is used:

1. The skill's folder, written as any other: the method restated in your own words, each command
   run before it is written down.
2. `CREDITS.md` in the folder, with the tutorial's title as its page gives it, the creator, the
   channel, the link, and the date.
3. An entry in [`moody/control/approaches.json`](../control/approaches.json), the list of every way
   Moody makes video and music, which the agent looks up and the admin page shows: what it makes,
   what a person says to get it, the `words` a request is matched by (in English and Spanish), its
   steps, the skill, tools, `cutroom` commands, and models, and a `source` with `title`, `creator`,
   `channel`, `url`, `published`, `language`, `length_seconds`, and a `note`. A way of an existing
   skill needs the entry alone.

`moody/control/test_approaches.py` then holds that every skill, reference file, tool, command, and
model an entry names exists, that each link is `https` and a video's carries its id, that the link
in any form YouTube writes it and the creator's name find the entry, and that no skill that makes
video or music is left out. Run it before the change lands.

Nothing of the tutorial is copied into the tree or into a generation: no text, code, picture, or
sound of its own, no frame of a film it studies, and no real person's likeness or voice. No prompt,
skill, or test names a film, director, artist, or brand; the creator, title, and link in the
credits are the exception.

## Testing a skill

1. **It loads.** `pytest moody/control` reads the real skills
   (`test_the_unreal_skill_is_read_for_the_disciplines_that_use_unreal`,
   `test_the_studio_skill_is_read_for_every_project_and_names_only_tools_the_agent_has`). Add the
   same checks for a new skill: it is chosen for the disciplines it is for and not for the others,
   and every tool it names is one the agent has.
2. **Its commands run.** Walk each recipe on a running engine, as the rule above says, and keep
   what was run with the change.
3. **The agent can follow it.** Start a project of the discipline in a deployment with the skill,
   give it the request the skill is for, and read the turn: did it ask the questions, run the
   recipe in order, confirm the result, and stop the engine? Where it went wrong,
   the skill was unclear; fix the skill, not the prompt.
4. **It reads well as it reaches the model.** Read the description alone, as the loop lists it:
   would the agent open the skill for the request of step 3? Then the body, then each reference at
   the stage that sends the agent to it. Cut what the agent did not need in step 3.

## Skills taken from upstream

Some skills are other authors', taken from their public repositories. Each repository is a source
the sync knows (`SOURCES` in `moody/control/upstream_skills.py`):

| Source | Repository | License | Skills taken |
|---|---|---|---|
| `anthropic` | <https://github.com/anthropics/skills> | Apache-2.0, a `LICENSE.txt` in every skill's folder | `docx`, `pptx`, `xlsx`, `pdf`, `frontend-design`, `web-artifacts-builder`, `theme-factory`, `canvas-design`, `algorithmic-art`, `slack-gif-creator`, `internal-comms` |
| `basakozsoy` | <https://github.com/basakozsoy/video-edit-shaders> | MIT, one `LICENSE` at the repository's root | `shader-video-editing` |

They live apart from Moody's own:

```text
moody/skills-upstream/
  lock.json                      per source its repository, its commit, and every upstream skill; per skill taken its source and its files' hashes
  <source>/<name>/               the skill's folder, byte for byte upstream's, its license among the files
  anthropic/THIRD_PARTY_NOTICES.md   upstream's notices for what its skills' scripts use
  overlays/<name>.md             Moody's word on the skill
```

A skill's name is its folder's and is one of a kind across the sources. A copy differs from
upstream's folder in two ways alone, each its source's and stated in `SOURCES`: where a
repository states its license once at its root, the sync copies that file into the skill's
folder, so the license goes wherever the folder does; and a source may leave paths out
(`left_out`). Shader Edit Skills' example clips, 35 MB of footage its example operators were
fitted to, stay upstream, and the skill's overlay says so.

Never edit a file under a source's folder: `moody/control/upstream_skills.py --check` (a
pre-commit hook and a test) fails on any byte, file, or executable bit the lock does not record.
What Moody has to say goes in the overlay, which opens with the same front matter as a skill of
its own:

| Field | Meaning |
|---|---|
| `description` | Required. What the agent always sees of the skill, in place of upstream's, which speaks of claude.ai and tools Moody does not have. Say when it applies and which Moody skill or tool takes what it does not. |
| `disciplines` | Which projects read it, as for a Moody skill. |

The overlay's text, after the license comment, is a short "In Moody" section that the agent reads
before upstream's text, which follows unchanged (`read_upstream_skills` in
`moody/control/definitions.py`; both loops hand the agent that order). It says, for this skill
only, what differs here and wins where the two disagree: commands run with `workspace` in the
project's folder; results are kept with `library_keep` and shown with `preview`; a page is
published with `artifact` under its rules (one self-contained page up to 1 MB, only the hosts its
description lists); which of the programs and packages upstream's recipes call the workspace
has, and which it does not; and that the skill's folder is read-only, so every output goes to the
project's folder. It never repeats what the studio skill already says. Where the overlay names the skill's own files as the workspace holds
them, it writes `{skill_dir}`: the loader writes in its place the folder the workspace holds that
skill's files in (`workspace_skill_directory`, under `WORKSPACE_SKILLS`), the one place that path
is said. The base directory the Skill tool gives is only for reading the skill's text.

A turn on the SDK's loop copies every offered skill into its working directory, opened or not, so
the copy leaves out the files only a skill's scripts use (fonts, archives, XML schemas:
`SCRIPT_FILES` in `moody/control/loop.py`), about 8 MB of the 9.5 MB vendored; the Moody loop reads
the files where they are. The tests hold each overlay's description to 320 characters and the
vendored skills' descriptions in one project to 3,200 together.

The workspace's image (the Cut Room's, `with_skills` in `addons/modal/sandbox.py`) is built from
the same tree: it copies every source's skills into `/opt/moody-skills`, each by its name,
read-only, and its build fails unless `upstream_skills.py --check` finds the lock's files there.
It installs what the recipes call: LibreOffice, Poppler, qpdf, Tesseract, and ImageMagick
(`addons/modal/skills/install.sh`), the Node.js packages they `require`
(`addons/modal/skills/package.json`, on `NODE_PATH`), and the Python packages, which are the
studio's (`addons/modal/studio/python.in`): Playwright among them, with which
`shader-video-editing`'s host drives the image's own Chrome for Testing, and the build fails
unless that host draws a clip there (`with_skills_proven`). A test reads every
program and package a taken skill's scripts and Markdown name (`dependencies` in
`upstream_skills.py`) and fails, with the name, on one the image does not install and the
overlay does not say is missing (`test_the_workspace_image_provides_every_program_and_package_a_taken_skills_recipes_call`).

- **Update.** A scheduled workflow (`.github/workflows/moody-skills.yaml`) syncs each source on a
  schedule of its own, Anthropic's skills weekly and Shader Edit Skills monthly, and opens a pull
  request with what changed; nothing reaches the default branch unreviewed, since upstream's text
  is instructions the agent follows. By hand:
  `python moody/control/upstream_skills.py [--from <source>] [--ref <branch, tag, or commit>]`,
  then read the diff and the overlays of the skills that changed. Where an overlay states what
  upstream's tools do (a flag, a default, the name of a file they write), a test holds the
  statement to the vendored tool, so a sync that moves one fails until the overlay follows
  (`test_what_the_shader_video_overlay_says_of_upstreams_tools_is_what_the_vendored_ones_do`).
  The sync refuses a taken skill whose license is not the terms its source is taken under (the
  Apache License 2.0's, MIT's), and any change to a taken skill's license text until
  `--accept-license-changes` says a maintainer read it. Its summary, the pull request's
  description, lists every program or package a skill's recipes call that it did not before, or
  no longer call, and every changed `requirements.txt` or `package.json`: install the new ones in
  the image, or name them in the overlay as missing, and build it (`addons/modal/README.md`,
  "Skills taken from upstream").
- **Add one.** Only a skill that carries its source's license (Anthropic's `doc-coauthoring`
  carries no `LICENSE.txt`, so it is not taken): run the sync with `--from <source> --add <name>`,
  write `overlays/<name>.md`, and add the name to `FROM` in
  `moody/control/test_upstream_skills.py`.
  The name must be neither a Moody skill's (`deployed_skills` refuses the pair) nor a catalog
  app's, whose skill is its operator's.
- **Remove one.** Run the sync with `--from <source> --remove <name>`, delete its overlay, and
  drop it from the test's list.
- **Add a source.** A `Source` in `SOURCES`: its repository, its license with the SHA-256 of that
  license's terms, where its license file is, and what it leaves out. Then a schedule and an
  option of `from` in the workflow, its folder among ruff's and codespell's exclusions
  (`ruff.toml`, `.codespellrc`), since its files are upstream's to lint, and its skills as above.

## Moving a skill to its own repository

The loader reads folders: any `<name>/SKILL.md` under the skills directory, with the Markdown
beside it. It does not care where a folder came from, so a skill that outgrows this repository
moves without the loader changing:

- Keep the skill's repository in the folder's shape (`SKILL.md` and `references/` at its top), so
  the checkout is the folder.
- Bring it back as `moody/skills/<name>/`, pinned to a commit: a submodule, a subtree, or a copy
  made when the control plane's image is built (`moody/control/app.py` carries `moody/skills` into
  the image as `/root/skills`).
- Keep the name. The folder's name is what matches a skill to its app in the catalog.
- Keep the skill's load test here, where the catalog and the tools it is checked against are.
