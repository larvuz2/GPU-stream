# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The admin page's view under the agent's hood: everything it has, how it decides, and the operator's changes to it.

`Workings.view` lists what the agent has: its tools, skills, subagents, and
ways of making, each as shipped, with how often each was used in a period, and
beside them the operator's settings (`controls.py`) and what each may be set
to. `save` keeps a changed document as a new row of `agent_controls`, so the
older ones can be read (`history`) and put back by saving one again.

Two answers try a request without running a turn, on the settings the page
shows, saved or not:

- `preview` says what code decides for it: the skills offered and in what
  order, the tools the first request carries and leaves to be searched for, how
  large it is, the prompt, and how the ways of making score against the words.
- `ask` sends that first request to the model and says which skill, tool, or
  subagent it called and what it wrote. Nothing it calls is run. It is one real
  request, at the provider's price.

Both build the request as Moody's own loop does (`agent.Agent.job`,
`own_loop.definitions`), for a project that has nothing in it yet. The Claude
Agent SDK's loop gives the model the same prompt, skills, and tools in a form
of its own, and a real project adds its files and memory, so what a turn does
can differ from what is shown here.

Sizes in tokens are estimates, a token for every four characters.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from collections.abc import Callable
from dataclasses import replace
from typing import TYPE_CHECKING, Any

import anyio
import httpx

import approaches
import own_loop
from admin import Period, utc_now
from agent import APPROVAL_ASK, SPECS, Agent, checked_effort
from controls import (
    CORE_TOOLS,
    HOUSE_RULES_MOST,
    NOTE_MOST,
    PRIORITY,
    PRIORITY_MOST,
    WEIGHT,
    WEIGHT_MOST,
    WHEN_MOST,
    Controls,
    Known,
    checked,
    cleaned,
    dials_view,
    rules_view,
)
from definitions import EVERY_DISCIPLINE, skills_for
from models import MODEL_TIERS, MOODY, Model
from providers import Ended, Provider, ProviderError, Request, Usage, priced
from service import Refused, Sessions
from turn import Job

if TYPE_CHECKING:
    from definitions import AgentSpec, Skill

# The characters one token is taken for
CHARACTERS_PER_TOKEN = 4
# The versions the history lists, and the most characters of a note and of a tried request
VERSIONS = 50
NOTE_CHARACTERS, WORDS_MOST = 200, 4000
# The ways of making a preview scores, and how long a model has to answer a tried request: less than the page waits
WAYS_SCORED = 12
ASK_SECONDS = 50
ASK_TOKENS = 4000
# How the log titles the opening of a skill (`turn.BUILT_INS`)
OPENED = re.compile(r"^Opening the (\S+) skill$")
UNMIGRATED = "Apply the agent controls migration to the database first."


def tokens(text: str) -> int:
    """About how many tokens a text is."""
    return len(text) // CHARACTERS_PER_TOKEN


def size(definition: own_loop.ToolDefinition) -> int:
    """About how many tokens a tool's definition takes of a request."""
    return tokens(definition.name + definition.description + json.dumps(definition.input_schema))


class Workings:
    """What the admin page reads and sets of the agent, on the definitions this deployment runs.

    `agent` holds them, as the one that runs the turns does, and `providers`
    makes the provider that serves a model.
    """

    def __init__(self, agent: Agent, providers: Callable[[Model, str | None], Provider]) -> None:
        self.agent = agent
        self.providers = providers

    @property
    def sessions(self) -> Sessions:
        """The service the agent works for."""
        return self.agent.sessions

    @property
    def known(self) -> Known:
        """The names a document may use here."""
        return Known(
            tools=frozenset(SPECS),
            askable=frozenset(name for name in SPECS if self.askable(name)),
            skills=frozenset(skill.name for skill in self.agent.skills),
            agents=frozenset(agent.name for agent in self.subagents),
            approaches=frozenset(entry["id"] for entry in approaches.offered()),
            disciplines=frozenset(self.sessions.catalog.disciplines) | {EVERY_DISCIPLINE},
        )

    @property
    def subagents(self) -> list[AgentSpec]:
        """The subagents defined in files, then the engines' operators."""
        return [*self.agent.agents, *self.agent.derived]

    @staticmethod
    def askable(tool: str) -> bool:
        """Whether the operator may have the person approve a tool: one that changes something, does not wait for them itself, and does not ask already."""
        spec = SPECS[tool]
        return spec["approval"] != APPROVAL_ASK and not spec["read_only"] and not spec["ends_turn"]

    # What there is

    def view(self, days: int) -> dict[str, Any]:
        """Everything the agent has as shipped, how often each was used in the period, and the operator's settings now."""
        config, catalog = self.sessions.config, self.sessions.catalog
        used = self.used(days)
        return {
            **self.stored(),
            "dials": dials_view(config),
            "rules": rules_view(),
            "bounds": {
                "priority": PRIORITY, "priority_most": PRIORITY_MOST, "weight": WEIGHT, "weight_most": WEIGHT_MOST,
                "house_rules": HOUSE_RULES_MOST, "when": WHEN_MOST, "note": NOTE_MOST, "tiers": list(MODEL_TIERS),
                "every_discipline": EVERY_DISCIPLINE,
            },
            "disciplines": [{"id": one["id"], "name": one["name"]} for one in catalog.disciplines.values()],
            "tools": [
                {
                    "name": name, "description": spec["description"], "activity": spec["activity"],
                    "tokens": size(own_loop.ToolDefinition(name, spec["description"], spec["input_schema"])),
                    "reads": spec["read_only"], "approval": spec["approval"] == APPROVAL_ASK, "askable": self.askable(name),
                    "core": name in CORE_TOOLS, "uses": used["tools"][name],
                }
                for name, spec in SPECS.items()
            ],
            "skills": [self.skill(skill, used["skills"][skill.name]) for skill in self.agent.skills],
            "agents": [
                {
                    "name": one.name, "title": one.title, "description": one.description, "model": one.model,
                    "disciplines": sorted(one.disciplines), "tools": list(one.tools), "skills": list(one.skills),
                    "engine": one in self.agent.derived, "uses": used["agents"][one.name],
                }
                for one in self.subagents
            ],
            "approaches": [
                {key: entry[key] for key in ("id", "name", "group", "what", "good_for", "skill", "models")}
                for entry in approaches.offered()
            ],
            "used": {"days": days, "turns": used["turns"]},
        }

    def skill(self, skill: Skill, uses: int) -> dict[str, Any]:
        """One skill as the page lists it, an engine's own under the kinds of project that have the engine."""
        catalog = self.sessions.catalog
        kinds = sorted(kind for kind in catalog.disciplines if skills_for([skill], catalog, kind))
        return {
            "name": skill.name, "description": skill.description,
            "disciplines": [EVERY_DISCIPLINE] if len(kinds) == len(catalog.disciplines) else kinds,
            "tokens": tokens(skill.body), "source": skill.upstream, "uses": uses,
        }

    def used(self, days: int) -> dict[str, Any]:
        """How often each tool was called, each skill opened, and each subagent sent to work in the period's turns.

        A use is counted in its log's words: the `tool_start` of a call, whose
        title names the skill an opening opens, and the first card of a
        subagent. Those of a subagent count as the agent's.
        """
        period = Period(self.sessions.store, self.sessions.catalog, days, utc_now())
        counts: dict[str, Any] = {"tools": Counter(), "skills": Counter(), "agents": Counter()}
        turns, seen = set(), set()
        for row in period.events(("tool_start", "agent"), period.since):
            data = row["data"] if isinstance(row["data"], dict) else {}
            turns.add(row["turn_id"])
            if row["kind"] == "agent":
                if data.get("agent_id") not in seen:
                    seen.add(data.get("agent_id"))
                    counts["agents"][str(data.get("name"))] += 1
                continue
            counts["tools"][str(data.get("tool"))] += 1
            if data.get("tool") == "skill" and (opened := OPENED.match(str(data.get("title")))):
                counts["skills"][opened[1]] += 1
        return {**counts, "turns": len(turns)}

    # The operator's settings

    def stored(self) -> dict[str, Any]:
        """The settings in use, with which version they are, and whether this database can keep any."""
        try:
            rows = self.sessions.store.rows("agent_controls", order="id.desc", limit="1")
        except httpx.HTTPStatusError as error:
            if not Sessions.unmigrated(error):
                raise
            return {"controls": {}, "version": None, "ready": False}
        if not rows:
            return {"controls": {}, "version": None, "ready": True}
        return {"controls": self.readable(rows[0]), "version": self.version(rows[0]), "ready": True}

    def readable(self, row: dict[str, Any]) -> dict[str, Any]:
        """A saved version's document less what this deployment no longer has, so the page can save it again."""
        return cleaned(row["controls"], self.known)

    @staticmethod
    def version(row: dict[str, Any]) -> dict[str, Any]:
        """One saved version, without its document."""
        return {"id": row["id"], "note": row["note"], "created_at": row["created_at"]}

    def checked(self, document: Any) -> dict[str, Any]:
        """A document of the page's as it would be stored.

        Raises:
            Refused: 400 for a value that cannot stand, in the words that say which.
        """
        try:
            return checked(document, self.known, self.sessions.config)
        except ValueError as error:
            raise Refused(400, str(error)) from error

    def save(self, document: Any, note: str, after: int | None) -> dict[str, Any]:
        """Put a document in use as a new version, which every turn that begins from now on reads.

        `after` is the version the page's changes were made to, so two pages
        open at once do not undo each other's work unseen.

        Raises:
            Refused: 400 for a value that cannot stand, 409 where another version was saved since, 503 where the
                database has no `agent_controls` table yet.
        """
        kept = self.checked(document)
        now = self.stored()
        if not now["ready"]:
            raise Refused(503, UNMIGRATED)
        if (now["version"] or {}).get("id") != after:
            raise Refused(409, "Someone saved other changes since you opened this page. Reload it, then make yours again.")
        self.sessions.store.insert("agent_controls", {"controls": kept, "note": " ".join(note.split())[:NOTE_CHARACTERS]})
        self.sessions.forget_controls()
        return self.stored()

    def history(self) -> dict[str, Any]:
        """The newest versions, newest first, each with its document."""
        if not self.stored()["ready"]:
            return {"versions": []}
        rows = self.sessions.store.rows("agent_controls", order="id.desc", limit=str(VERSIONS))
        return {"versions": [{**self.version(row), "controls": self.readable(row)} for row in rows]}

    # Trying a request

    def project(self, discipline: str) -> dict[str, Any]:
        """A project with nothing in it, of a kind.

        Raises:
            Refused: 400 for a kind there is none of.
        """
        if discipline not in self.sessions.catalog.disciplines:
            raise Refused(400, "Choose one of this studio's kinds of project.")
        return {"id": "preview", "name": "Preview", "discipline": discipline, "format": "", "permissions": {}}

    def first(self, words: str, discipline: str, controls: Controls) -> tuple[Job, list[own_loop.ToolDefinition]]:
        """What the first request of a new project would hold: its job, and the tools as the model is told of them.

        Raises:
            Refused: 400 for no words, too many, or a kind there is none of.
        """
        if not words.strip() or len(words) > WORDS_MOST:
            raise Refused(400, f"Write a request of at most {WORDS_MOST:,} characters.")
        job = self.agent.job(
            [{"type": "text", "text": words}], self.project(discipline), MOODY, controls, ads_open=True, growth_open=True, remembers=True,
        )
        carried = [spec.name for spec in job.tools if not spec.searched]
        return job, own_loop.definitions(job, carried, [skill.name for skill in job.skills], spawns=True)

    def preview(self, words: str, discipline: str, document: Any) -> dict[str, Any]:
        """What code decides for a request under a document, saved or not, and what the model is left to choose from."""
        controls = Controls.read(self.checked(document))
        job, definitions = self.first(words, discipline, controls)
        tuning = controls.tuning(self.sessions.config)
        plain = {entry["id"]: points for points, entry in approaches.ranked(words, replace(tuning, weights={}))}
        scored = approaches.ranked(words, tuning)
        given = approaches.answer(words, tuning)
        definition_tokens = sum(size(definition) for definition in definitions)
        model = self.sessions.models.default()
        usage = Usage(input_tokens=tokens(job.system) + definition_tokens + tokens(words))
        return {
            "ways": [
                {
                    "id": entry["id"], "name": entry["name"], "group": entry["group"], "skill": entry["skill"],
                    "base": round(plain.get(entry["id"], 0.0), 2), "weight": tuning.weights.get(entry["id"], WEIGHT),
                    "score": round(points, 2),
                }
                for points, entry in scored[:WAYS_SCORED]
            ],
            "fits": tuning.fits,
            "picked": given["approach"]["id"] if "approach" in given else None,
            "skills": [{"name": skill.name, "priority": controls.priority(skill.name)} for skill in job.skills],
            "agents": [subagent.name for subagent in job.subagents],
            "carried": [spec.name for spec in job.tools if not spec.searched],
            "searched": [spec.name for spec in job.tools if spec.searched],
            "prompt": job.system,
            "tokens": {"prompt": tokens(job.system), "tools": definition_tokens},
            "asks": None if model is None else {"model": model.label, "usd": priced(model, usage)},
        }

    def ask(self, words: str, discipline: str, document: Any) -> dict[str, Any]:
        """The model's own first step for a request under a document, saved or not: what it calls and writes, none of it run.

        It runs on the deployment's default model with the operator's effort.
        The provider's own web search is not offered, since the provider would
        run it.

        Raises:
            Refused: 503 where there is no model to ask, 502 where it did not answer.
        """
        controls = Controls.read(self.checked(document))
        job, definitions = self.first(words, discipline, controls)
        config, model = controls.applied(self.sessions.config), self.sessions.models.default()
        if model is None:
            raise Refused(503, "No model is configured to ask.")
        message = {"id": "try", "role": "user", "parts": [{"type": "text", "text": words}]}
        request = Request(
            model=model, system=job.system, messages=[message], tools=definitions,
            effort=checked_effort(config), thinking=config.agent_thinking, max_tokens=ASK_TOKENS, once=True,
        )
        try:
            ended = anyio.run(first_step, self.providers(model, None), request)
        except (ProviderError, TimeoutError) as error:
            raise Refused(502, "The model did not answer. Try again in a moment.") from error
        parts = ended.message["parts"]
        return {
            "model": model.label,
            "calls": [
                {"tool": part["name"], "arguments": part.get("arguments", {})} for part in parts if part["type"] == "tool_call"
            ],
            "words": "\n\n".join(part["text"] for part in parts if part["type"] == "text").strip(),
            "tokens": {
                "input": ended.usage.input_tokens + ended.usage.cache_read_tokens + ended.usage.cache_write_tokens,
                "output": ended.usage.output_tokens,
            },
            "cost_usd": priced(model, ended.usage),
        }


async def first_step(provider: Provider, request: Request) -> Ended:
    """A model's whole reply to one request, the provider let go of after.

    Raises:
        ProviderError: The provider did not answer.
        TimeoutError: It took longer than `ASK_SECONDS`.
    """
    try:
        with anyio.fail_after(ASK_SECONDS):
            async for step in provider.stream(request):
                if isinstance(step, Ended):
                    return step
    finally:
        with anyio.CancelScope(shield=True):
            await provider.aclose()
    raise ProviderError("network", "the reply stopped before it was over")
