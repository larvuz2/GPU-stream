# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Finding a tool by what it does, where the agent is not given every definition with every request.

Moody's agent has more tools than a model picks well among at once, and their
definitions are most of what a first request reads. Where the operator has
them found on demand (`controls.ON_DEMAND`), a request carries the core ones
and this search. On the Claude Agent SDK's loop the search is the program's
own; here it is for Moody's loop (`own_loop.OwnTurn`), under the same name and
with the same queries, so the prompt and the skills say one thing on both:

- `select:generate_video,media_edit` brings tools by name.
- Anything else is words. A word counts most in a tool's name, then in the
  first sentence of its description, then in the names and choices of its
  arguments (an editing tool's `join` and `trim`), then anywhere else it is
  described. A word many tools share counts for less, and so does one deep in
  a long description, which mentions much that the tool does not do.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Collection, Sequence
from typing import Any, Protocol, TypeVar

SELECT = "select:"
# The most tools one search brings where it does not say, and the most it may ask for
FOUND, FOUND_MOST = 5, 20
# How much a word counts by where a tool has it, and the words of a description at which one deep in it counts for half
NAME, OPENING, ARGUMENT, TEXT = 6.0, 4.0, 3.0, 2.0
LONG = 150
# How much of a tool's description the list of what can be found gives
SAID_CHARACTERS = 90
# Words a query is made of that say nothing of which tool does it
SAID_ANYWAY = frozenset("a an and any for from i in is it me my of on or that the this to tool tools use with".split())


class Findable(Protocol):
    """What a search reads of a tool (`turn.ToolSpec`)."""

    @property
    def name(self) -> str:
        """The name the model calls it by."""

    @property
    def description(self) -> str:
        """What the model is told it does."""

    @property
    def input_schema(self) -> dict[str, Any]:
        """The JSON schema of its input, whose properties' names are searched."""


Tool = TypeVar("Tool", bound=Findable)


def words(text: str) -> list[str]:
    """The words of a text in lowercase, the parts of a joined name apart, a plural as its singular."""
    return [
        word[:-1] if len(word) > 3 and word.endswith("s") and not word.endswith("ss") else word
        for word in re.findall(r"[a-z0-9]+", text.lower())
        if word not in SAID_ANYWAY
    ]


def choices(schema: Any) -> tuple[str, str]:
    """What an input's schema says at any depth: the names and choices of its arguments, and their descriptions."""
    named, told = [], []
    if isinstance(schema, dict):
        named += [str(name) for name in schema.get("properties", {})] + [str(choice) for choice in schema.get("enum", [])]
        told.append(str(schema.get("description", "")))
        inner = [*schema.get("properties", {}).values(), schema.get("items"), *schema.get("anyOf", []), *schema.get("oneOf", [])]
        for part in inner:
            more_named, more_told = choices(part)
            named.append(more_named)
            told.append(more_told)
    return " ".join(named), " ".join(told)


def weighed(tool: Findable) -> dict[str, float]:
    """The words a tool is found by, each with how much it counts there."""
    named, told = choices(tool.input_schema)
    text = words(f"{tool.description} {told}")
    mine = dict.fromkeys(text, TEXT / (1 + len(text) / LONG))
    for weight, words_there in ((ARGUMENT, words(named)), (OPENING, words(first_sentence(tool.description))), (NAME, words(tool.name))):
        mine.update({word: max(weight, mine.get(word, 0.0)) for word in words_there})
    return mine


def first_sentence(description: str) -> str:
    """What a description opens with, on one line."""
    return " ".join(description.split()).split(". ")[0].rstrip(".")


def summary(description: str) -> str:
    """A tool's description in a few words: its first sentence, cut at a word."""
    first = first_sentence(description)
    return first if len(first) <= SAID_CHARACTERS else first[:SAID_CHARACTERS].rsplit(" ", 1)[0] + "…"


def find(query: str, tools: Collection[Tool], most: int = FOUND) -> list[Tool]:
    """The tools a query brings, best first: those it names, or those its words are nearest to."""
    query = query.strip()
    if query.lower().startswith(SELECT):
        named = [name.strip() for name in query[len(SELECT):].split(",")]
        by_name = {tool.name: tool for tool in tools}
        return [by_name[name] for name in dict.fromkeys(named) if name in by_name]
    wanted = set(words(query))
    weights = [(tool, weighed(tool)) for tool in tools]
    seen = Counter(word for _, mine in weights for word in mine)
    scored = [
        (sum(mine.get(word, 0.0) * math.log(1 + len(weights) / seen[word]) for word in wanted if word in seen), tool)
        for tool, mine in weights
    ]
    return [tool for points, tool in sorted(scored, key=lambda pair: -pair[0]) if points > 0][:most]


def described(tools: Sequence[Findable]) -> str:
    """What the search's own definition says: how to ask, and what there is to find, a line each."""
    listed = "\n".join(f"- {tool.name}: {summary(tool.description)}" for tool in tools)
    return (
        "Bring more of your tools within reach. The tools below are yours but not in front of you: a search brings the "
        "definitions of those it finds, and you call them from your next step on. Search by what you want done (\"cut "
        f"silence from a recording\"), or by name (\"{SELECT}{tools[0].name}\", several with commas). Once found, a tool "
        f"stays.\n{listed}"
    )
