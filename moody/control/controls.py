# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What the operator sets of the agent from the admin page: how it thinks, what it is offered, and what is preferred.

Everything here has a value the deployment ships with, and the operator's
document holds only what differs from it, so a deploy that improves a default
reaches every deployment that never touched it. The document is:

- `dials`: numbers, choices, and switches of how a turn runs (`DIALS`).
- `rules`: the steps code holds the agent to, each on as shipped (`RULES`). One
  switched off no longer refuses a call; the prompt and the skills still
  recommend the step, so the agent takes it by its own judgment.
- `tools`, `skills`, `agents`, `approaches`: what is offered of each by name,
  and what is preferred. A name the document does not have is as shipped.
- `house_rules`: the operator's own words, which close the system prompt.

What decides is either code or the model, and a control says which it moves:
code decides what is offered, in what order, which way of making a request
scores highest (`approaches.ranked`), and what a rule holds back; the model
decides which skill and which tool it uses among them, by their descriptions.
So a skill's `priority` reaches the model as the order of the list and a
sentence of the prompt (`Controls.guidance`), never as a choice made for it.

What guards other people, money, and secrets is not here and cannot be
loosened: a tool that acts in the person's name always asks them, and `ask`
only adds a tool to those that do. Neither are plans, credits, and the limits
of the machines.

A document is read twice. As the operator saves it, it is `checked` whole, and
one wrong value refuses all of it. As a turn begins, it is read leniently
(`Controls.read`): what a later deploy no longer has, or no longer takes, is
left out, so a stored document never stops a turn.
"""

from __future__ import annotations

import logging
from collections.abc import Collection, Mapping
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any

from approaches import ALSO, FITS, Tuning
from models import MODEL_TIERS
import toolbox

if TYPE_CHECKING:
    from definitions import AgentSpec, Skill
    from service import Config

log = logging.getLogger("moody.controls")

# What the subagents' effort is where it follows the agent's
SAME_EFFORT = "same"
# How the tools reach the model: every definition with every request, or those a project starts with, the rest
# loaded when needed (`toolbox`)
UP_FRONT, ON_DEMAND = "up_front", "on_demand"
# How one tool does where the rest are on demand
ALWAYS, SEARCHED = "always", "searched"
# The tools every kind of project starts with where the rest wait to be loaded
CORE_TOOLS = toolbox.CORE
# A skill nobody ranked, and the ends of the scale
PRIORITY, PRIORITY_MOST = 50, 100
# A way of making nobody weighed, and the most its score is multiplied by
WEIGHT, WEIGHT_MOST = 1.0, 3.0
# The most characters the operator may write in each place
HOUSE_RULES_MOST, WHEN_MOST, NOTE_MOST = 6000, 1024, 600


@dataclass(frozen=True)
class Dial:
    """One value of how a turn runs, with what the page needs to draw it.

    `kind` is `number` (from `least` to `most` by `step`, in `unit`), `choice`
    (one of `choices`, each a value and its label), or `switch`. `setting` is
    the field of `Config` its shipped value is, or empty where that is `value`.
    """

    key: str
    group: str
    label: str
    help: str
    kind: str
    setting: str = ""
    value: Any = None
    least: float = 0
    most: float = 0
    step: float = 1
    unit: str = ""
    choices: tuple[tuple[str, str], ...] = ()

    def shipped(self, config: Config) -> Any:
        """The value the deployment ships with, which its configuration may set."""
        return getattr(config, self.setting) if self.setting else self.value

    def taken(self, given: Any) -> Any:
        """A given value as this dial holds it.

        Raises:
            ValueError: It is of another kind, or outside what the dial goes to.
        """
        if self.kind == "switch":
            if not isinstance(given, bool):
                raise ValueError(f"{self.label} is on or off.")
            return given
        if self.kind == "choice":
            if given not in [value for value, _ in self.choices]:
                raise ValueError(f"{self.label} is one of {', '.join(label for _, label in self.choices)}.")
            return given
        return number(given, self.label, self.least, self.most, whole=self.step == int(self.step))


@dataclass(frozen=True)
class Rule:
    """One step code holds the agent to: what it is called, what it does, and what changes where it is switched off."""

    key: str
    label: str
    help: str
    off: str


EFFORT_CHOICES = (("low", "Low"), ("medium", "Medium"), ("high", "High"), ("xhigh", "Extra high"), ("max", "Maximum"))
THINKING, REACHING, PACE, PICKING, SPENDING = "Thinking", "Tools", "Pace", "Picking a way", "Limits"
DIALS = (
    Dial("effort", THINKING, "Effort", "How hard the agent thinks on its own work. Higher is slower and costs more.",
         "choice", "agent_effort", choices=EFFORT_CHOICES),
    Dial("opening_effort", THINKING, "Effort while finding ideas",
         "Used while a film's story, look, and cast are still being found. Never above Effort.",
         "choice", "opening_effort", choices=EFFORT_CHOICES),
    Dial("helper_effort", THINKING, "Subagents' effort", "How hard its subagents think.",
         "choice", value=SAME_EFFORT, choices=((SAME_EFFORT, "Same as the agent"), *EFFORT_CHOICES)),
    Dial("thinking", THINKING, "Extended thinking", "Whether it reasons before it answers.", "switch", "agent_thinking"),
    Dial("think_seconds", THINKING, "Longest silent thought",
         "A reply that only thinks this long is ended and the agent is told to act. After the second time in a turn it "
         "goes on at low effort.",
         "number", "agent_think_seconds", least=30, most=1800, step=10, unit="seconds"),
    Dial("think_tokens", THINKING, "Longest silent thought, in tokens", "The same limit, by how much it thought.",
         "number", "agent_think_tokens", least=2_000, most=128_000, step=1_000, unit="tokens"),
    Dial("think_deep_times", THINKING, "Longer thought at high effort",
         "How many times as long the two highest efforts may think.",
         "number", "agent_think_deep_times", least=1, most=6, step=1, unit="×"),
    Dial("context_tokens", THINKING, "Memory of one conversation",
         "How much of a conversation is read before the older part is summarized. More remembers longer and costs more per step.",
         "number", "agent_context_tokens", least=100_000, most=500_000, step=10_000, unit="tokens"),
    Dial("tool_loading", REACHING, "How tools are given",
         "On demand sends each conversation the tools its kind of project starts with and loads the rest when they are "
         "needed, so it starts light. All at once sends every tool's instructions with every request.",
         "choice", value=ON_DEMAND, choices=((UP_FRONT, "All at once"), (ON_DEMAND, "On demand (search)"))),
    Dial("sketches", PACE, "Sketch for visitors",
         "Someone without an account sees a rough drawing of what they asked for within seconds, beside their first reply. "
         "It is in their project once they sign up. Moody pays.",
         "switch", value=True),
    Dial("decide_seconds", PACE, "Go on with the recommended answer after",
         "How long a question with a recommended answer waits before the page answers it. 0 always waits for the person.",
         "number", value=60, least=0, most=600, step=5, unit="seconds"),
    Dial("quiet_steps", PACE, "Steps in silence before a nudge",
         "After this many steps with nothing written, the agent is told to say where it is.",
         "number", value=5, least=1, most=40, step=1, unit="steps"),
    Dial("quiet_reminders", PACE, "Nudges to speak, per turn", "0 turns them off.", "number", value=2, least=0, most=10, unit="nudges"),
    Dial("picture_seconds", PACE, "Engine work before a picture is asked for",
         "After this much work on a machine with nothing shown, the agent is told to show it.",
         "number", value=120, least=30, most=1200, step=10, unit="seconds"),
    Dial("picture_reminders", PACE, "Nudges to show a picture, per turn", "0 turns them off.",
         "number", value=2, least=0, most=10, unit="nudges"),
    Dial("fits", PICKING, "How sure a match has to be",
         "The least score at which a request is matched to one way of making. Higher answers “nothing fits” more often and "
         "leaves the choice to the agent.",
         "number", value=FITS, least=1, most=20, step=0.5, unit="points"),
    Dial("also", PICKING, "Runners-up shown to the agent", "How many near matches it sees beside the best one.",
         "number", value=ALSO, least=0, most=8, unit="ways"),
    Dial("measured_percent", PICKING, "Projects that follow measured results",
         "The share of projects where the generation model is picked by how it did before, not by the shipped order. "
         "A model a person chose in Settings always stands.",
         "number", "media_ranking_percent", least=0, most=100, step=5, unit="%"),
    Dial("turn_budget_usd", SPENDING, "Model cost of one turn",
         "What one message may cost in model use, for people who set no limit of their own.",
         "number", "turn_budget_usd", least=0.5, most=100, step=0.5, unit="USD"),
    Dial("turn_limit", SPENDING, "Steps of one turn", "The most steps one message may take, for people who set no limit of their own.",
         "number", "turn_limit", least=10, most=1000, step=10, unit="steps"),
)
RULES = (
    Rule("take_first", "Approve the shot before it is made",
         "No video is generated until the person approves its shot on a card.",
         "The agent may generate a video straight away. It costs credits with nobody having seen the shot."),
    Rule("look_first", "Show the look on every take",
         "No take is shown without a look: its card names one, chosen, which the person can change before Generate.",
         "The agent may show shots in a look it chose itself."),
    Rule("story_first", "Show the story first",
         "On a story film, the first paid picture waits until a numbered story is in the conversation.",
         "It may draw before the story was shown."),
    Rule("words_first", "Show the words before they are voiced",
         "A narration waits, once in a project, until its words are in the conversation.",
         "It may voice a line the person never read."),
    Rule("sound_always", "Every video has sound",
         "A silent video is refused unless the person asked for silence or a recording goes over it.",
         "It may make and deliver silent videos."),
    Rule("answer_first", "Answer the person before working on",
         "A question or a message sent during work is answered in words before the next call runs.",
         "It may keep working and answer at the end."),
    Rule("show_before_asking", "Show what a question is about",
         "A question like “should I use this one?” is sent back when nothing is on screen yet.",
         "It may ask about something the person cannot see."),
    Rule("short_endings", "End short work in a line",
         "After a short video or a file, a next-steps question is sent back once in a project.",
         "It may end small jobs with a question card."),
    Rule("never_hand_back", "Never hand its work back",
         "When it says it cannot make music or a voice, or asks for a plug-in, it is corrected, and the third time the "
         "music is made for it.",
         "What it refuses stays refused."),
    Rule("draft_pictures", "Quick pictures while finding ideas",
         "Until a film's story and cast are approved, pictures are drawn small, which is quicker.",
         "Every picture is drawn at full size, slower and at a higher price."),
)
DIALS_BY_KEY = {dial.key: dial for dial in DIALS}
RULE_KEYS = frozenset(rule.key for rule in RULES)
PARTS = ("dials", "rules", "tools", "skills", "agents", "approaches", "house_rules")


def number(given: Any, label: str, least: float, most: float, whole: bool = False) -> int | float:
    """A number within bounds, whole where it has to be.

    Raises:
        ValueError: It is no number, is outside the bounds, or is a fraction where only whole numbers count.
    """
    if isinstance(given, bool) or not isinstance(given, (int, float)) or not least <= given <= most:
        raise ValueError(f"{label} is a number from {least:g} to {most:g}.")
    if whole and given != int(given):
        raise ValueError(f"{label} is a whole number.")
    return int(given) if whole else float(given)


def words_of(given: Any, label: str, most: int) -> str:
    """A text of at most `most` characters, without the space around it.

    Raises:
        ValueError: It is no text, or longer.
    """
    if not isinstance(given, str) or len(given.strip()) > most:
        raise ValueError(f"{label} is a text of at most {most:,} characters.")
    return given.strip()


def switch(given: Any, label: str) -> bool:
    """A value that is on or off.

    Raises:
        ValueError: It is neither.
    """
    if not isinstance(given, bool):
        raise ValueError(f"{label} is on or off.")
    return given


@dataclass(frozen=True)
class Known:
    """The names a document may use: what this deployment has of each.

    `askable` are the tools `ask` can be set on: one that only reads, or ends
    the turn on the person's answer, has nothing to approve. `disciplines` has
    the word for every one of them too (`definitions.EVERY_DISCIPLINE`).
    """

    tools: frozenset[str]
    askable: frozenset[str]
    skills: frozenset[str]
    agents: frozenset[str]
    approaches: frozenset[str]
    disciplines: frozenset[str]


def entry_of(part: str, name: str, given: Any, known: Known | None) -> dict[str, Any]:
    """One tool, skill, subagent, or way as the document has it, less what is as shipped.

    Raises:
        ValueError: A field is none it has, or its value none it takes.
    """
    if not isinstance(given, dict):
        raise ValueError(f"{name} is set by an object.")
    kept: dict[str, Any] = {}
    for key, value in given.items():
        label = f"{name}: {key.replace('_', ' ')}"
        if key == "on":
            if not switch(value, label):
                kept["on"] = False
        elif part == "tools" and key == "loading" and value in (ALWAYS, SEARCHED):
            if value != (ALWAYS if name in CORE_TOOLS else SEARCHED):
                kept["loading"] = value
        elif part == "tools" and key == "ask":
            if switch(value, label):
                if known is not None and name not in known.askable:
                    raise ValueError(f"{name} does nothing there would be to approve.")
                kept["ask"] = True
        elif part == "tools" and key == "note":
            if text := words_of(value, label, NOTE_MOST):
                kept["note"] = text
        elif part == "skills" and key == "priority":
            if (priority := number(value, label, 0, PRIORITY_MOST, whole=True)) != PRIORITY:
                kept["priority"] = priority
        elif part == "skills" and key == "when":
            if text := " ".join(words_of(value, label, WHEN_MOST).split()):
                kept["when"] = text
        elif part == "skills" and key == "disciplines":
            kinds = isinstance(value, list) and value and all(isinstance(kind, str) for kind in value)
            if not kinds or (known is not None and not set(value) <= known.disciplines):
                raise ValueError(f"{name} is offered to one or more of this studio's kinds of project.")
            kept["disciplines"] = sorted(set(value))
        elif part == "agents" and key == "model" and value in MODEL_TIERS:
            kept["model"] = value
        elif part == "approaches" and key == "weight":
            if (weight := round(number(value, label, 0, WEIGHT_MOST), 2)) != WEIGHT:
                kept["weight"] = weight
        else:
            raise ValueError(f"{label} is not something that can be set to {value!r}."[:300])
    return kept


def cleaned(data: Any, known: Known | None = None, strict: bool = False) -> dict[str, Any]:
    """The document with only what it may hold.

    A `strict` one is being saved by the operator and must be right whole.
    Any other is stored already: a value it may not hold is left out. Its
    names are held to `known` where that is given; a turn takes them as they
    are, since one this deployment no longer has is one nothing looks up.

    Raises:
        ValueError: Of a strict one, for the first value that cannot stand.
    """
    kept: dict[str, Any] = {}

    def wrong(problem: str) -> None:
        if strict:
            raise ValueError(problem)
        log.warning("controls: left out of the operator's settings: %s", problem)

    if not isinstance(data, dict):
        wrong("The settings are one object.")
        return kept
    for part, given in data.items():
        if part == "house_rules":
            try:
                if text := words_of(given, "House rules", HOUSE_RULES_MOST):
                    kept[part] = text
            except ValueError as error:
                wrong(str(error))
            continue
        if part not in PARTS or not isinstance(given, dict):
            wrong(f"There is no setting {part!r}."[:200])
            continue
        held: dict[str, Any] = {}
        for name, value in given.items():
            try:
                if part == "dials":
                    if name not in DIALS_BY_KEY:
                        raise ValueError(f"There is no dial {name!r}."[:200])
                    held[name] = DIALS_BY_KEY[name].taken(value)
                elif part == "rules":
                    if name not in RULE_KEYS:
                        raise ValueError(f"There is no rule {name!r}."[:200])
                    if not switch(value, name):
                        held[name] = False
                else:
                    if known is not None and name not in getattr(known, part):
                        raise ValueError(f"There is no {name!r} among the {part}."[:200])
                    if entry := entry_of(part, name, value, known):
                        held[name] = entry
            except ValueError as error:
                wrong(str(error))
        if held:
            kept[part] = held
    return kept


def checked(data: Any, known: Known, config: Config) -> dict[str, Any]:
    """A document as it is stored: every value held to what it may be, and none that is as shipped.

    Raises:
        ValueError: A value cannot stand, in words the operator reads.
    """
    kept = cleaned(data, known, strict=True)
    dials = {key: value for key, value in kept.pop("dials", {}).items() if value != DIALS_BY_KEY[key].shipped(config)}
    return {**({"dials": dials} if dials else {}), **kept}


@dataclass(frozen=True)
class Controls:
    """The operator's settings as a turn uses them; with nothing set, everything is as shipped."""

    data: Mapping[str, Any] = field(default_factory=dict)

    @classmethod
    def read(cls, data: Any) -> Controls:
        """The settings of a stored document, less whatever this deployment does not take (`cleaned`)."""
        return cls(cleaned(data)) if data else cls()

    def part(self, part: str, name: str) -> dict[str, Any]:
        """What the document sets of one tool, skill, subagent, or way, empty where it is as shipped."""
        return self.data.get(part, {}).get(name, {})

    def dial(self, key: str, config: Config) -> Any:
        """A dial's value: the operator's, else the one shipped."""
        return self.data.get("dials", {}).get(key, DIALS_BY_KEY[key].shipped(config))

    def holds(self, rule: str) -> bool:
        """Whether code holds the agent to a rule.

        Raises:
            KeyError: There is no such rule, which is a mistake in the code that asks.
        """
        if rule not in RULE_KEYS:
            raise KeyError(rule)
        return self.data.get("rules", {}).get(rule, True)

    def applied(self, config: Config) -> Config:
        """The deployment's configuration with the dials that stand for a field of it, as a turn's loop reads it."""
        chosen = self.data.get("dials", {})
        return replace(config, **{dial.setting: chosen[dial.key] for dial in DIALS if dial.setting and dial.key in chosen})

    def off(self, part: str) -> frozenset[str]:
        """The names switched off in a part."""
        return frozenset(name for name, entry in self.data.get(part, {}).items() if entry.get("on") is False)

    def on_demand(self, config: Config) -> bool:
        """Whether the agent searches for the tools a request does not carry."""
        return self.dial("tool_loading", config) == ON_DEMAND

    def carried(self, tool: str, start: Collection[str] = CORE_TOOLS) -> bool:
        """Whether a request carries a tool's definition from its first step, where the rest are loaded as needed.

        `start` is what the project's kind starts with (`toolbox.start`). The
        operator's "always" adds a tool to every project's start, and their
        "searched" takes it out of every one.
        """
        return self.part("tools", tool).get("loading", ALWAYS if tool in start else SEARCHED) == ALWAYS

    def asks(self, tool: str) -> bool:
        """Whether the operator has the person approve each call of a tool that would otherwise run."""
        return bool(self.part("tools", tool).get("ask"))

    def described(self, tool: str, description: str) -> str:
        """A tool's description with the operator's note under it."""
        note = self.part("tools", tool).get("note")
        return f"{description}\n\nFrom the studio: {note}" if note else description

    def priority(self, skill: str) -> int:
        """Where a skill stands among the others, from 0 to `PRIORITY_MOST`."""
        return self.part("skills", skill).get("priority", PRIORITY)

    def skills(self, skills: Collection[Skill]) -> list[Skill]:
        """The deployment's skills as the operator has them: none switched off, the preferred first, in shipped order among equals."""
        kept = []
        for skill in skills:
            entry = self.part("skills", skill.name)
            if entry.get("on") is False:
                continue
            if "when" in entry:
                skill = replace(skill, description=entry["when"], redescribed=True)
            if "disciplines" in entry:
                skill = replace(skill, disciplines=frozenset(entry["disciplines"]))
            kept.append(skill)
        return sorted(kept, key=lambda skill: -self.priority(skill.name))

    def agents(self, agents: Collection[AgentSpec]) -> list[AgentSpec]:
        """The deployment's subagents as the operator has them: none switched off, each on the tier chosen for it."""
        return [
            replace(agent, model=self.part("agents", agent.name).get("model", agent.model))
            for agent in agents
            if agent.name not in self.off("agents")
        ]

    def tuning(self, config: Config) -> Tuning:
        """How the ways of making are weighed against a request (`approaches.ranked`)."""
        return Tuning(
            off=self.off("approaches"),
            weights={name: entry["weight"] for name, entry in self.data.get("approaches", {}).items() if "weight" in entry},
            fits=self.dial("fits", config),
            also=self.dial("also", config),
        )

    def guidance(self, offered: Collection[str], config: Config, shelved: Collection[str] = ()) -> str:
        """What the system prompt closes with: the tools on the shelf, which skills come first, and the house rules.

        `offered` names the skills the project has, so nothing is preferred
        that cannot be opened, and `shelved` the tools a request does not carry
        yet (`toolbox.listing`). Empty where there are none and everything is
        as shipped.
        """
        parts = [listed] if (listed := toolbox.listing(shelved)) else []
        ranked = sorted(offered, key=lambda name: -self.priority(name))
        first = [name for name in ranked if self.priority(name) > PRIORITY]
        last = [name for name in ranked if self.priority(name) < PRIORITY]
        lines = []
        if first:
            lines.append(f"Where several skills fit, open the first of these that does: {', '.join(f'`{name}`' for name in first)}.")
        if last:
            lines.append(f"Open these only where no other skill fits: {', '.join(f'`{name}`' for name in last)}.")
        if lines:
            parts.append("# Which skill comes first\n\n" + " ".join(lines))
        if house := self.data.get("house_rules"):
            parts.append(f"# House rules\n\nThe studio set these. Where they differ from anything above, follow these.\n\n{house}")
        return "\n\n".join(parts)


AS_SHIPPED = Controls()


def dials_view(config: Config) -> list[dict[str, Any]]:
    """The dials as the page draws them, each with the value it ships with."""
    return [
        {
            "id": dial.key, "group": dial.group, "label": dial.label, "help": dial.help, "kind": dial.kind,
            "shipped": dial.shipped(config), "least": dial.least, "most": dial.most, "step": dial.step, "unit": dial.unit,
            "choices": [{"value": value, "label": label} for value, label in dial.choices],
        }
        for dial in DIALS
    ]


def rules_view() -> list[dict[str, str]]:
    """The rules as the page lists them."""
    return [{"id": rule.key, "label": rule.label, "help": rule.help, "off": rule.off} for rule in RULES]
