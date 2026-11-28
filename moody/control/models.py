# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The models the agent can run on: who serves each, what each can do, and what it costs.

CONTRACT FIRST: the types below are what the loop (`own_loop.py`), the
providers (`providers.py` and its adapters), and the service's settings read.
The registry (`Models`) is filled in beside them.
"""

from __future__ import annotations

from dataclasses import dataclass

# The loops a turn can run on, by the values of the `agent_loop` setting
CLAUDE_SDK = "claude_sdk"
MOODY = "moody"
LOOPS = (CLAUDE_SDK, MOODY)

# What a model can do, as `Model.can` names it
CAN = (
    "tools",  # calls tools
    "parallel_tools",  # calls several tools in one reply
    "images",  # reads pictures
    "thinking",  # reasons before it answers, and shows it
    "caching",  # reads a repeated prefix from a cache
    "search",  # its provider runs web search for it
    "fetch",  # its provider runs web fetch for it
    "compaction",  # its provider compacts a long conversation on its own side
)


@dataclass(frozen=True)
class Price:
    """What a model costs, in dollars per million tokens: input, output, and the cache's reads and writes."""

    input: float
    output: float
    cache_read: float = 0.0
    cache_write: float = 0.0


@dataclass(frozen=True)
class Model:
    """One model the agent can run on.

    `id` is the model as its provider names it (`claude-sonnet-5-5` at
    Anthropic, `openai/gpt-5.6` at OpenRouter). `context` and `max_output` are
    in tokens. `efforts` is the reasoning efforts the model accepts, highest
    first, or `None` where it names none. `loops` holds the loops that can
    run it (`LOOPS`): the Claude Agent SDK runs Claude models alone.
    `featured` marks a model the catalog lists, which the Settings page
    shows first.
    """

    id: str
    provider: str
    label: str
    context: int
    max_output: int
    price: Price
    can: frozenset[str]
    efforts: tuple[str, ...] | None
    loops: frozenset[str]
    featured: bool = False
