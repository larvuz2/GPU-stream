# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What a project's agent is offered beside its tools: skills and subagents, both read from files.

A skill is a directory, `moody/skills/<name>/`, whose `SKILL.md` opens with
front matter (`name`, `description`, `disciplines`, `operator_tools`) and whose
other files are what its text sends the agent to. Nothing of a skill is put in the agent's
prompt here: the loop lists each offered skill by its description and loads
its text, then a reference file, when the work calls for it (`loop.py`), so
this module decides which skills a project is offered (`skills_for`). The one
pieces of a skill a turn is handed unasked are a kind's opening card, on the
project's first turn (`opening_card`), or where no kind's opening is, the table
of routes (`routes_card`), so the first answer waits on no skill.

Beside Moody's own skills are those it takes from other repositories
(`read_upstream_skills`): each vendored unmodified under
`moody/skills-upstream/<source>/<name>/` (`upstream_skills.py` names the
sources, copies the skills, and checks them), and offered through an overlay
of Moody's own,
`moody/skills-upstream/overlays/<name>.md`, whose front matter says which
disciplines read the skill and what the agent is told it is for, and whose
text is put before upstream's: what differs in Moody, said once, while the
upstream text stays as its authors wrote it. A deployment reads both
(`deployed_skills`), and a name may be one or the other's, never both's.

A skill may be offered and not listed (`listed: false` in its front matter):
the agent opens it by name, and neither loop spends a line of its list on what
it is for. Four of them are for a person who asks by name or a project that
already uses them (`UNLISTED_GUIDES`, which the prompt names), and one is read
by the guides that use it. A guide that became a page of another keeps its old
name the same way (`MOVED`, `moved_skills`), so a stored project, a saved
prompt, and an old habit still open the craft they named.

A person's account may keep skills of its own, written or accepted by them
(`memory.py`): rows, not files, made into skills as a turn begins
(`account_skill`) and offered beside the deployed ones where the account's
memory is on, never under a deployed skill's name (`account_skills`).

A subagent is a file, `moody/agents/<name>.md`: front matter and the system
prompt the subagent works under (`AgentSpec`, the contract's format in
`moody/STUDIO.md`). A file whose name starts with `_` is a template, not an
agent. One template is read here: `_operator.md`, from which an operator is
derived for every app that can be started (`operators`), so a new engine gains
its operator with no definition written for it. An operator reads the skill
named after its app where there is one, and that skill may name tools its
operator gets beside the template's (`operator_tools`): what drives one
engine and no other, as the tools that open an Unreal project do. Which
subagents a project is offered follows the same rule as its skills
(`agents_for`): a definition's `disciplines`, and for an operator the
disciplines that have its app among their engines or are offered its skill.
A definition's text may open with a comment, its file's license header, which
is no part of what the model reads (`prose`).

The API reads the same definitions to list a project's skills and subagents
(`GET /v1/projects/{pid}/environment`), which is why they live apart from the
agent: nothing here knows the loop or a tool's implementation.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, replace
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any, Mapping

import memory
from models import MODEL_TIERS
from service import STARTABLE, Catalog
from toolbox import MOVED

HERE = Path(__file__).resolve().parent
# The `disciplines` a skill or a subagent names to be offered to every project
EVERY_DISCIPLINE = "all"
# The template an app's operator is made from, and the tools one drives its engine with unless the template says
OPERATOR_TEMPLATE = "_operator.md"
OPERATOR_TOOLS = ("engine_*", "preview")
# The heading a kind's reference writes its opening card under (`opening_card`)
OPENING_HEADING = "## The opening card"
# Where the table of routes is in the skill that holds it, and the heading it is written under (`routes_card`)
ROUTES_SKILL = "studio"
ROUTES_REFERENCE = "references/routes.md"
ROUTES_HEADING = "## The routes"
# The directory the skills Moody takes from upstream are under, beside `skills`: the lock, a folder of vendored
# skills per source, which the lock names, and Moody's overlays (`read_upstream_skills`)
UPSTREAM_DIRECTORY = "skills-upstream"
UPSTREAM_LOCK = "lock.json"
UPSTREAM_OVERLAYS = "overlays"
# What an overlay writes where it names a vendored skill's own files as the agent's workspace holds them, and the
# folder the workspace holds each skill's files under, one per skill by name: the one place both are said, which
# whatever puts the files in the workspace reads too
SKILL_DIR_TOKEN = "{skill_dir}"
WORKSPACE_SKILLS = "/opt/moody-skills"
# The guides offered without a line in the list and opened only where the person names one or the project uses it,
# each with what its name alone leaves unclear
UNLISTED_GUIDES: Mapping[str, str] = {
    "blood": "the visual language, not the word",
    "hyperframes": "",
    "previs-film": "",
    "v2": "",
}
# Where an account's skill would have its files, which it has none of (`account_skill`)
ACCOUNT_SKILLS = Path("/nonexistent/account-skills")


@dataclass(frozen=True)
class Skill:
    """A skill of `moody/skills/<name>/`: its name, what it is for, the disciplines it is for, and where it is.

    `body` is the text of its `SKILL.md` after the front matter, which the
    loop reads from `directory` when the agent opens the skill.
    `operator_tools` are the tools the operator of the engine the skill is
    named after gets beside its template's. `upstream` is the repository a
    vendored skill's files come from, empty for Moody's own; such a skill's
    `body` is its overlay's text and then upstream's (`read_upstream_skills`),
    which is what a loop hands the model (`skill_document`), never the
    `SKILL.md` in `directory`.
    """

    name: str
    description: str
    disciplines: frozenset[str]
    body: str
    directory: Path
    operator_tools: tuple[str, ...] = ()
    upstream: str = ""
    # Whether it is one of the person's own skills, kept in their account rather than in the image (`account_skill`)
    account: bool = False
    # Whether the operator wrote its description over the file's (`controls.Controls.skills`)
    redescribed: bool = False
    # Whether the list of guides names what it is for (`listed: false`)
    listed: bool = True
    # The guide whose page it is, where it is an old name of that page (`moved_skills`)
    moved: str = ""


@dataclass(frozen=True)
class AgentSpec:
    """A subagent as its definition gives it, before anything of the loop is known.

    `tools` are Moody's tool names, or patterns over them (`engine_*`);
    `model` is one of `MODEL_TIERS`; `prompt` is the system prompt it works
    under.
    """

    name: str
    title: str
    description: str
    disciplines: frozenset[str]
    tools: tuple[str, ...]
    skills: tuple[str, ...]
    model: str
    prompt: str


def bundled(name: str) -> Path:
    """Where a directory of definitions is: beside this module in the deployed image, under `moody/` in the repository."""
    for candidate in (HERE / name, HERE.parent / name):
        if candidate.is_dir():
            return candidate
    return HERE / name


def skills_directory() -> Path:
    """Where the skills are."""
    return bundled("skills")


def upstream_directory() -> Path:
    """Where the skills Moody takes from upstream are, with their lock and overlays."""
    return bundled(UPSTREAM_DIRECTORY)


def agents_directory() -> Path:
    """Where the subagents' definitions are."""
    return bundled("agents")


def front_matter(text: str) -> tuple[dict[str, str], str]:
    """A Markdown file's front matter, as `key: value` lines, and the text after it."""
    if not text.startswith("---\n"):
        return {}, text
    head, _, body = text[4:].partition("\n---")
    fields = {}
    for line in head.splitlines():
        key, colon, value = line.partition(":")
        if colon and key.strip() and not line.startswith((" ", "\t")):
            fields[key.strip()] = value.strip().strip("\"'")
    return fields, body.lstrip("-").lstrip("\n")


def listed(value: str) -> tuple[str, ...]:
    """The items of a front matter value written as a list: `a, b` or `[a, b]`."""
    return tuple(
        part.strip() for part in value.strip().strip("[]").split(",") if part.strip()
    )


def read_skills(directory: Path) -> list[Skill]:
    """Every skill under a directory, in name order.

    A skill says which disciplines it is for with a `disciplines` line in its
    front matter (`disciplines: media, animation`, or `disciplines: all` for
    every project); one that does not is for the disciplines that use the
    engine it is named after, and one named after no engine is for every
    discipline (`skills_for`).
    """
    skills = []
    for path in sorted(directory.glob("*/SKILL.md")):
        fields, body = front_matter(path.read_text())
        disciplines = frozenset(
            part.lower() for part in listed(fields.get("disciplines", ""))
        )
        skills.append(
            Skill(
                path.parent.name,
                fields.get("description", ""),
                disciplines,
                body.strip(),
                path.parent,
                listed(fields.get("operator_tools", "")),
                listed=fields.get("listed", "").lower() != "false",
            )
        )
    return skills


def workspace_skill_directory(name: str) -> str:
    """Where the agent's workspace holds a vendored skill's own files, which its overlay names as `SKILL_DIR_TOKEN`."""
    return f"{WORKSPACE_SKILLS}/{name}"


def upstream_skill_directory(directory: Path, lock: dict[str, Any], name: str) -> Path:
    """Where a directory of upstream skills vendors one skill: under the folder of the source its lock gives it."""
    return directory / lock["skills"][name]["source"] / name


def read_upstream_skills(directory: Path) -> list[Skill]:
    """The skills a directory vendors from upstream, each as its overlay offers it, in name order.

    The lock (`UPSTREAM_LOCK`) says which skills are taken, each from which
    source, and each source's repository; a skill has its folder under its
    source's (`upstream_skill_directory`), byte for byte upstream's, and an
    overlay under `UPSTREAM_OVERLAYS` named after it. The
    overlay's front matter gives the `description` the agent decides by and
    the `disciplines` that read the skill, as a Moody skill's does; its text,
    without the comment it opens with, is put before upstream's
    `SKILL.md` body, with `SKILL_DIR_TOKEN` written as the folder the
    workspace holds the skill's files in (`workspace_skill_directory`).
    Upstream's own front matter is not read: it is YAML this module's reader
    does not parse (quoted and folded values), and its description speaks of
    tools and products that are not Moody's, so the overlay's is the one the
    agent sees.

    Raises:
        ValueError: A taken skill has no overlay or no description in it, or an overlay names a skill not taken.
    """
    lock = json.loads((directory / UPSTREAM_LOCK).read_text())
    taken = sorted(lock["skills"])
    overlays = directory / UPSTREAM_OVERLAYS
    overlaid = sorted(path.stem for path in overlays.glob("*.md"))
    if overlaid != taken:
        raise ValueError(
            f"every skill taken from upstream has one overlay and no other overlay is there: taken {taken}, overlaid {overlaid}"
        )
    skills = []
    for name in taken:
        fields, preface = front_matter((overlays / f"{name}.md").read_text())
        if not fields.get("description"):
            raise ValueError(f"the overlay of {name} gives no description")
        folder = upstream_skill_directory(directory, lock, name)
        _, body = front_matter((folder / "SKILL.md").read_text())
        preface = prose(preface).replace(SKILL_DIR_TOKEN, workspace_skill_directory(name))
        skills.append(
            Skill(
                name,
                fields["description"],
                frozenset(part.lower() for part in listed(fields.get("disciplines", ""))),
                f"{preface}\n\n{body.strip()}",
                folder,
                upstream=lock["sources"][lock["skills"][name]["source"]]["repository"],
            )
        )
    return skills


def deployed_skills() -> list[Skill]:
    """Every skill a deployment offers: Moody's own and those it takes from upstream, in name order.

    Raises:
        ValueError: A Moody skill and a vendored one share a name, which a loop keys a skill by.
    """
    own = read_skills(skills_directory())
    upstream = upstream_directory()
    taken = read_upstream_skills(upstream) if (upstream / UPSTREAM_LOCK).is_file() else []
    shared = sorted({skill.name for skill in own} & {skill.name for skill in taken})
    if shared:
        raise ValueError(f"a Moody skill and a skill taken from upstream share a name: {', '.join(shared)}")
    return sorted([*own, *taken], key=lambda skill: skill.name)


def skill_document(skill: Skill) -> str:
    """A skill's `SKILL.md` as a loop hands it to the model: its name and description, then its body.

    The description is written as a JSON string, which is a YAML one, so a
    colon or a quote in it never breaks the front matter the SDK's loop reads.
    """
    return f"---\nname: {skill.name}\ndescription: {json.dumps(skill.description, ensure_ascii=False)}\n---\n\n{skill.body}\n"


def account_skill(row: dict[str, Any]) -> Skill:
    """A skill of the person's account (`memory.py`), as the loops offer it beside the deployed skills.

    It is offered to every discipline, and has no files: its body is all of
    it, framed as the person's own (`memory.skill_body`), and the SDK's loop
    writes it as its `SKILL.md` (`skill_document`) where it copies a
    deployed skill's directory. `directory` names no directory there is, so
    a read of a file under it finds none. Its description is offered in the
    list of skills both loops write, so its markup is replaced
    (`memory.quoted`): no description can open or close a tag there.
    """
    return Skill(
        name=row["name"],
        description=memory.quoted(row["description"]),
        disciplines=frozenset({EVERY_DISCIPLINE}),
        body=memory.skill_body(row["body"]),
        directory=ACCOUNT_SKILLS / row["name"],
        account=True,
    )


def moved_skills(offered: list[Skill]) -> list[Skill]:
    """The old names of the guides that are now pages (`MOVED`), for each whose holding guide is offered.

    Each opens as its page, unlisted: the text, under a line saying where it is
    kept and from where its links read.
    """
    held = {skill.name: skill for skill in offered}
    moved = []
    for old, (name, page) in MOVED.items():
        home = held.get(name)
        path = home and home.directory / page
        if old in held or not path or not path.is_file():
            continue
        note = f"`{old}` is now the page `{page}` of the `{name}` guide, and its links read from `references/`."
        moved.append(
            replace(home, name=old, body=f"{note}\n\n{prose(path.read_text())}", listed=False, moved=name, operator_tools=())
        )
    return moved


def account_skills(rows: list[dict[str, Any]], deployed: list[Skill]) -> list[Skill]:
    """The account's enabled skills a turn is offered: each but one whose name a deployed skill has, which a loop keys by."""
    taken = {skill.name for skill in deployed} | set(MOVED)
    return [account_skill(row) for row in rows if row.get("enabled", True) and row["name"] not in taken]


def skills_for(skills: list[Skill], catalog: Catalog, discipline: str) -> list[Skill]:
    """The skills that fit a discipline, which those for every discipline (`EVERY_DISCIPLINE`) always do."""
    engines = set(catalog.disciplines.get(discipline, {}).get("engines", []))
    return [
        skill
        for skill in skills
        if not skill.disciplines.isdisjoint((discipline, EVERY_DISCIPLINE))
        or (
            not skill.disciplines
            and (skill.name in engines or skill.name not in catalog.apps)
        )
    ]


def kind_reference(kind: str) -> str:
    """The file a kind's reference is under in its discipline's opening skill: `Film & TV` is `film-tv.md`."""
    return re.sub(r"[^a-z]+", "-", kind.lower()).strip("-") + ".md"


def opening_card(skill: Skill, kind: str) -> str:
    """The section of a kind's reference that opens its project, as the first turn's state carries it; empty where none.

    A discipline that asks its kind names a skill whose `references/<kind>.md`
    (`kind_reference`) writes out, under `OPENING_HEADING`, the card that kind
    opens with and what each of its answers leads to. That section is all a
    first reply needs, so the turn's state carries it (`agent.Agent.prompt`)
    and the agent answers in one request, opening the skill and the rest of
    the reference only once the work goes past the card. Carrying the whole
    skill instead would put tens of kilobytes before every first answer; this
    is one to four.
    """
    path = skill.directory / "references" / kind_reference(kind)
    if not path.is_file():
        return ""
    return section(path, OPENING_HEADING)


def routes_card(skill: Skill) -> str:
    """The table of routes a first turn is handed where no kind's opening is: its section of the `studio` skill's reference.

    `references/routes.md` writes it under `ROUTES_HEADING`; empty where the
    skill has no such file.
    """
    path = skill.directory / ROUTES_REFERENCE
    return section(path, ROUTES_HEADING) if path.is_file() else ""


def section(path: Path, heading: str) -> str:
    """The text under a heading of a Markdown file, up to the next heading of the same level; empty where it has none."""
    found = re.search(rf"^{re.escape(heading)}\n(.*?)(?=^## |\Z)", path.read_text(), re.S | re.M)
    return found.group(1).strip() if found else ""


def spec(
    name: str, fields: dict[str, str], prompt: str, tools: tuple[str, ...] = ()
) -> AgentSpec:
    """A subagent from a definition's front matter and text.

    Raises:
        ValueError: The definition names a model tier there is none of.
    """
    model = fields.get("model", "").lower() or MODEL_TIERS[0]
    if model not in MODEL_TIERS:
        raise ValueError(
            f"the subagent {name} names the model tier {model!r}; the tiers are {', '.join(MODEL_TIERS)}"
        )
    return AgentSpec(
        name=name,
        title=fields.get("title")
        or f"{name.replace('-', ' ').replace('_', ' ').capitalize()} agent",
        description=fields.get("description", ""),
        disciplines=frozenset(
            part.lower() for part in listed(fields.get("disciplines", ""))
        )
        or frozenset({EVERY_DISCIPLINE}),
        tools=listed(fields.get("tools", "")) or tools,
        skills=listed(fields.get("skills", "")),
        model=model,
        prompt=prose(prompt),
    )


def prose(text: str) -> str:
    """A definition's text as the model reads it: without the comment it opens with, its file's license header."""
    body = text.strip()
    if body.startswith("<!--"):
        _, closed, rest = body.partition("-->")
        body = rest.strip() if closed else body
    return body


def read_agents(directory: Path) -> list[AgentSpec]:
    """Every subagent a directory defines, in name order: its `<name>.md` files, the templates (`_...`) left out.

    A subagent's id is its file's stem, which its `name` line repeats; one
    that names no disciplines is for every project. A Markdown file that does
    not open with front matter defines nothing: it is the directory's own
    documentation.

    Raises:
        ValueError: A definition's `name` is not its file's stem, or its model tier is none.
    """
    agents = []
    for path in sorted(directory.glob("*.md")) if directory.is_dir() else []:
        fields, prompt = front_matter(path.read_text())
        if path.name.startswith("_") or not fields:
            continue
        if fields.get("name", path.stem) != path.stem:
            raise ValueError(
                f"{path.name} names its subagent {fields['name']!r}; a subagent's id is its file's stem"
            )
        agents.append(spec(path.stem, fields, prompt))
    return agents


def operators(
    directory: Path, catalog: Catalog, skills: list[Skill]
) -> list[AgentSpec]:
    """One operator per app that can be started, made from the directory's template.

    A game app (`Catalog.game_apps`) is none: it plays in the person's page
    and is never started, so there is no engine for an operator to drive.

    The template's `{app}` and `{name}` stand for the app's id and its name,
    in its description and in its prompt. An operator works with the tools
    that drive an engine (`OPERATOR_TOOLS`, unless the template lists its
    own), then those the skill named after its app names for it
    (`Skill.operator_tools`), and reads that skill; an app without a skill
    has an operator that reads none. Where each is offered is `agents_for`'s
    to say, so the template's `disciplines` are not read. Without the
    template there are no operators.
    """
    template = directory / OPERATOR_TEMPLATE
    if not template.is_file():
        return []
    fields, prompt = front_matter(template.read_text())
    named = {skill.name: skill for skill in skills}
    made = []
    for app in catalog.data["apps"]:
        if app["status"] not in STARTABLE or app["id"] in catalog.game_apps:
            continue
        skill = named.get(app["id"])
        described = {
            **{key: value for key, value in fields.items() if key != "disciplines"},
            "title": f"{app['name']} agent",
            "skills": app["id"] if skill else "",
            "description": filled(fields.get("description", ""), app),
        }
        operator = spec(app["id"], described, filled(prompt, app), OPERATOR_TOOLS)
        extra = skill.operator_tools if skill else ()
        made.append(
            replace(operator, tools=tuple(dict.fromkeys((*operator.tools, *extra))))
        )
    return made


def filled(text: str, app: dict[str, Any]) -> str:
    """An operator template's text for one app: `{app}` its id, `{name}` its name."""
    return text.replace("{app}", app["id"]).replace("{name}", app["name"])


def agents_for(
    agents: list[AgentSpec],
    derived: list[AgentSpec],
    offered: list[Skill],
    catalog: Catalog,
    discipline: str,
    withheld: frozenset[str] = frozenset(),
) -> list[AgentSpec]:
    """The subagents a project of a discipline is offered: the defined ones that fit it, then its engines' operators.

    A defined subagent fits where its `disciplines` name the discipline or
    every one. An operator fits where its app is one of the discipline's
    engines or its app's skill is among those offered, and a definition
    written for the same name takes its place. A subagent reads only the
    skills the project is offered. A definition that names a tool of
    `withheld`, one the person's agent does not have, is not offered: its job
    is that tool's.
    """
    names = {skill.name for skill in offered}
    engines = set(catalog.disciplines.get(discipline, {}).get("engines", []))
    chosen = [
        agent
        for agent in agents
        if not agent.disciplines.isdisjoint((discipline, EVERY_DISCIPLINE)) and withheld.isdisjoint(agent.tools)
    ]
    taken = {agent.name for agent in chosen}
    chosen += [
        agent
        for agent in derived
        if (agent.name in names or agent.name in engines) and agent.name not in taken
    ]
    return [
        AgentSpec(
            **{
                **agent.__dict__,
                "skills": tuple(skill for skill in agent.skills if skill in names),
            }
        )
        for agent in chosen
    ]


def matching(patterns: tuple[str, ...], names: list[str]) -> list[str]:
    """The names a definition's tool list selects, in the names' own order: each entry a name or a pattern over them.

    Raises:
        ValueError: An entry selects nothing, which is a tool that does not exist.
    """
    for pattern in patterns:
        if not any(fnmatchcase(name, pattern) for name in names):
            raise ValueError(f"no tool is named {pattern}")
    return [
        name
        for name in names
        if any(fnmatchcase(name, pattern) for pattern in patterns)
    ]
