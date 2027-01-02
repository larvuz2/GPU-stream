# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The models the agent can run on: who serves each, what each can do, and what it costs.

A model is a `Model`: its provider's name for it, what it can do (`CAN`), what
it costs (`Price`), and the loops that can run it (`LOOPS`). The loops
(`loop.py`, `own_loop.py`), the providers (`providers.py` and its adapters),
and the service's settings read these types, and every one of them comes from
the registry, `Models`.

Two providers serve the deployment's models, and a provider's models are
offered only where the deployment holds its key (`Config.anthropic_key`,
`Config.openrouter_key`), so a model the page lists is one a turn can reach. A
third serves models per account rather than per deployment: a person's own
ChatGPT plan (`chatgpt_plan.py`), whose models exist only for the account that
connected it (`service.Sessions.plan_models`) and are never this registry's.

- Anthropic's models are the catalog's (`catalog.json`, `agent.models`), a
  few, each described and priced there, and the newer ones discovered since
  (below). Both loops run them.
- OpenRouter's are its public list of models (the `models_url` of its entry in
  `agent.providers`), which takes no key and states each model's prices,
  context, and the parameters it accepts. Only the Moody loop runs them. The
  list is read the first time one of OpenRouter's models is needed rather than
  when the service starts, so a deployment without the key never reaches it
  and one with the key starts as fast. A copy is kept for an hour
  (`LIST_SECONDS`); a refresh that fails keeps the last good copy and is tried
  again a minute later (`RETRY_SECONDS`), so while OpenRouter is unreachable a
  request waits on it at most once a minute (`FETCH_SECONDS`), and no model a
  person chose disappears. Until a first copy is had, OpenRouter's models are
  the catalog's own entries for it.
- A ChatGPT plan's are the plan's own list, read with the account's token and
  kept on its connection (`planned`). A plan model's Moody id is `chatgpt:` and
  OpenAI's slug (`PLAN_PREFIX`), which no Anthropic id has and no OpenRouter
  id can (those name their maker before a slash), so the form of an id alone
  says whether to look for it on an account's connection. Only the Moody loop
  runs them, and the plan bills nothing per request, so their price is zero.

What is kept of OpenRouter's list (`listed`): models that call tools, since the
agent works through them; not the `:batch` variants, which answer hours
later; not a model whose price the list does not state (its routers, priced by
the model each picks), since the page shows what every model costs; and not
Anthropic's models where the Anthropic key is configured, since the deployment
then reaches Claude directly, with Anthropic's own server tools and
compaction. What a model can do is what the list says of it. Web search and
web fetch are OpenRouter's own server tools, run for any model, and
compaction is never OpenRouter's.

A Claude model released after the catalog was written is discovered
(`Models.discovered`) where the deployment holds Anthropic's key. Anthropic's
list of models (`ANTHROPIC_MODELS_URL`, which costs nothing to read) says
which models the key reaches and what each can do, and says no price;
OpenRouter's public list states the price of each (`anthropic/claude-opus-5.6`
for `claude-opus-5-6`). A model is offered only where all of this holds:

- its id is a family and a version alone (`CLAUDE_ID`), never a dated or an
  odd one;
- it is active, reads pictures, and thinks adaptively, which is how a request
  to a model Moody does not know is shaped (Anthropic's list has no field for
  tool use, which every Claude model of these families has);
- the catalog does not hold it, a curated entry always winning, and its
  version is newer than every curated model of its family, so old models do
  not fill the picker;
- its input, output, cache read, and both cache write prices are all stated,
  positive, and under `MOST_USD`, and do not change with a prompt's length
  (`claude_price`). No price, no offer: nothing runs unpriced.

Both lists are another party's words, so every field is checked for its type
and range, and a model's label is made from its id. The key goes to
Anthropic's own address alone, in a header, and a failed read is logged by the
kind of failure, never by its words. Each list is a `Listing`, read the first
time it is needed, so OpenRouter's is read for prices only once Anthropic's
holds a model worth pricing.

The catalog's models are featured: the page shows them first, in the
catalog's order, with each discovered model before its family's, newest
first, then the rest by provider and name (`Models.available`).

Which model a turn runs on unchosen is settled here alone. The default is the
first on offer of the operator's choice (the admin page's, `Models.choices`),
`Config.agent_model`, and the catalog's `agent.default_model`, else the first
model on offer (`Models.default`). A subagent's tier is a model of its
parent's provider (`Models.tier`); for Anthropic's `balanced` tier the
operator's choice comes first there too (`Models.tier_id`). Nothing moves to a
newer model by itself: its price and behavior are the operator's to take on.

The API answers requests on threads, and an agent's turn reads the registry
from its own. A list's copy is replaced whole and never changed in place, and
one thread at a time fetches it: a reader sees one copy or the next, a reader
that has a copy never waits on another's fetch, and a fetch already under way
is never started a second time beside it.
"""

from __future__ import annotations

import re
import threading
import time
from dataclasses import dataclass, replace
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Callable, Generic, Mapping, TypeVar

import httpx

if TYPE_CHECKING:
    from chatgpt_plan import Listed
    from service import Config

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
    """What a model costs, in dollars per million tokens: input, output, and the cache's reads and writes.

    `cache_write` is the price of a write Moody's own requests make, which
    keeps what it writes for an hour. `cache_write_5m` is that of a
    five-minute write, stated for a discovered model alone, since the Claude
    Agent SDK's program counts the two apart (`loop.billed`). A request whose
    prompt is over `long_over` tokens, its cached ones among them, costs
    `long_times` as much in every kind of token; 0 is a model with one price.
    """

    input: float
    output: float
    cache_read: float = 0.0
    cache_write: float = 0.0
    cache_write_5m: float = 0.0
    long_over: int = 0
    long_times: float = 1.0


@dataclass(frozen=True)
class Model:
    """One model the agent can run on.

    `id` is the model as its provider names it (`claude-sonnet-5-5` at
    Anthropic, `openai/gpt-5.6` at OpenRouter), or, for a ChatGPT plan's,
    `PLAN_PREFIX` and OpenAI's slug (`chatgpt:gpt-5.5`). `context` and `max_output` are
    in tokens. `efforts` is the reasoning efforts the model accepts, highest
    first, or `None` where it names none. `loops` holds the loops that can
    run it (`LOOPS`): the Claude Agent SDK runs Claude models alone.
    `featured` marks a model the catalog lists, or a discovered one, which the
    Settings page shows first. `discovered` marks a Claude model that came from
    Anthropic's list rather than the catalog, and `filters` whether that list
    says its web tools may filter their results with code.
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
    discovered: bool = False
    filters: bool = False


# The providers, by the ids the catalog's `agent.providers` and their adapters' `name` give them
ANTHROPIC = "anthropic"
OPENROUTER = "openrouter"
CHATGPT = "chatgpt"
# What a ChatGPT plan's model's Moody id starts with, before OpenAI's slug
PLAN_PREFIX = f"{CHATGPT}:"
# What a plan's model reasons at where the plan's list names no efforts
PLAN_EFFORTS = ("high", "medium", "low")
# The tiers a subagent's definition names its model by (`definitions.py`); `inherit` is its parent's
TIERS = ("inherit", "balanced", "light")
# Reasoning efforts in the order a model's `efforts` keeps them, highest first. OpenRouter's `none` turns reasoning
# off; it is kept where a model lists it, since a model that does not list it reasons whatever it is asked
EFFORTS = ("max", "xhigh", "high", "medium", "low", "minimal", "none")
# How long a copy of OpenRouter's list is used before it is read again, and how long after a failed read the next is tried
LIST_SECONDS = 3600.0
RETRY_SECONDS = 60.0
# How long one read of OpenRouter's list may wait on each step of the request: a request is waiting on it
FETCH_SECONDS = 5.0
# What a model of OpenRouter's is taken to hold and write where neither its list nor the catalog says
DEFAULT_CONTEXT = 128_000
DEFAULT_MAX_OUTPUT = 32_000
MILLION = Decimal(1_000_000)
# Anthropic's own list of the models a key reaches, at its own address whatever proxy the loops are given
ANTHROPIC_MODELS_URL = "https://api.anthropic.com/v1/models"
# The ids a discovered model may have: a family and a version, with no date and no suffix
CLAUDE_ID = re.compile(r"claude-(opus|sonnet|haiku|fable)-([1-9]\d?)(?:-(\d{1,2}))?")
# The most a discovered model's price may say, in dollars per million tokens, and its context or output in tokens
MOST_USD = 1000.0
MOST_TOKENS = 100_000_000
# The tiers a subagent may run on, the first being the agent's own model (`definitions.AgentSpec`)
MODEL_TIERS = ("inherit", "balanced", "light")
# What the operator chooses on the admin page: the default model, the model of the `balanced` tier, and the model of an
# account that is not paid for (`Sessions.held_model`), each by the name the choice is stored under
ROLES = ("default", "balanced", "free")
Read = TypeVar("Read")


def fetch_list(url: str) -> Any:
    """OpenRouter's public list of models, as its JSON; it takes no key, so none is sent.

    Raises:
        httpx.HTTPError: The list could not be read.
    """
    response = httpx.get(url, timeout=FETCH_SECONDS, headers={"Accept": "application/json"})
    response.raise_for_status()
    return response.json()


def fetch_anthropic(key: str) -> Any:
    """Anthropic's list of the models a key reaches, as its JSON, up to the most one page holds.

    Raises:
        httpx.HTTPError: The list could not be read.
    """
    response = httpx.get(
        ANTHROPIC_MODELS_URL,
        params={"limit": 1000},
        headers={"x-api-key": key, "anthropic-version": "2023-06-01"},
        timeout=FETCH_SECONDS,
    )
    response.raise_for_status()
    return response.json()


def claude_version(model_id: str) -> tuple[str, tuple[int, int]] | None:
    """The family and version of a Claude id (`claude-opus-5-6` is `opus`, 5.6), or nothing for any other id."""
    found = CLAUDE_ID.fullmatch(model_id)
    return (found[1], (int(found[2]), int(found[3] or 0))) if found else None


def priced_as(model_id: str) -> str:
    """The id OpenRouter's list gives a Claude model: `claude-opus-5-6` is `anthropic/claude-opus-5.6`."""
    return "anthropic/" + re.sub(r"-(\d+)-(\d+)$", r"-\1.\2", model_id)


def vendor(model_id: str) -> str:
    """The company an OpenRouter model id names before its slash, an alias's `~` aside (`~anthropic/claude-opus-latest`)."""
    return model_id.removeprefix("~").split("/", 1)[0]


def per_million(value: Any) -> float | None:
    """A price the list gives in dollars per token, as text, in dollars per million tokens; nothing where it states none.

    The list writes a price as a decimal string (`"0.000002"`), and a price it
    cannot state as `"-1"`. The arithmetic is decimal, so two dollars a
    million is 2.0 and not the nearest float to a sum of binary fractions.
    """
    try:
        price = Decimal(str(value)) * MILLION
    except (ArithmeticError, ValueError):
        return None
    return float(price) if price.is_finite() and price >= 0 else None


def whole(value: Any) -> int:
    """A count of tokens the list gives, or 0 where it gives none that is a positive whole number."""
    return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else 0


def named_once(name: Any) -> str:
    """A model's name as OpenRouter's list gives it (`Maker: Name`), with the maker left off where the name repeats it.

    `DeepSeek: DeepSeek V4.1 Flash` reads as `DeepSeek V4.1 Flash`, while
    `OpenAI: GPT-6.2 Astra` keeps its maker, which the rest does not say.
    """
    if not isinstance(name, str):
        return ""
    maker, colon, rest = name.partition(": ")
    return rest if colon and rest.casefold().startswith(maker.casefold()) else name


def checked(names: Any, known: tuple[str, ...], what: str, model_id: str) -> frozenset[str]:
    """Names of a catalog entry's capabilities or loops, refused where one is not a name this module knows.

    Raises:
        ValueError: The entry names something unknown, which would otherwise be dropped unnoticed.
    """
    unknown = sorted(set(names) - set(known))
    if unknown:
        raise ValueError(f"catalog.json: model {model_id} names {what} {', '.join(unknown)}; they are {', '.join(known)}")
    return frozenset(names)


def catalogued(entry: dict[str, Any]) -> Model:
    """An Anthropic model as the catalog describes it, every field of it given there.

    Raises:
        KeyError: A field is missing.
        ValueError: The entry names a capability `CAN` does not have, or a provider that is not Anthropic.
    """
    if entry["provider"] != ANTHROPIC:
        raise ValueError(f"catalog.json: model {entry['id']} is {entry['provider']}'s, which the catalog does not describe")
    efforts = tuple(entry.get("efforts") or ())
    return Model(
        id=entry["id"],
        provider=ANTHROPIC,
        label=entry["label"],
        context=entry["context"],
        max_output=entry["max_output"],
        price=Price(**entry["price"]),
        can=checked(entry["can"], CAN, "capabilities", entry["id"]),
        efforts=efforts or None,
        loops=frozenset(LOOPS),
        featured=True,
    )


def stand_in(entry: dict[str, Any]) -> Model:
    """An OpenRouter model of the catalog's as offered before any copy of the list was had.

    The catalog names such a model by its id and gives at most a label; the
    rest is what every model of the list can do, at no stated price. A turn
    on it is still charged what OpenRouter says the turn cost
    (`providers.priced`), and the first copy of the list puts its own figures
    in its place.
    """
    return Model(
        id=entry["id"],
        provider=OPENROUTER,
        label=entry.get("label") or entry["id"],
        context=DEFAULT_CONTEXT,
        max_output=DEFAULT_MAX_OUTPUT,
        price=Price(0.0, 0.0),
        can=frozenset({"tools", "parallel_tools", "search", "fetch"}),
        efforts=None,
        loops=frozenset({MOODY}),
        featured=True,
    )


def listed(entry: dict[str, Any], featured: frozenset[str]) -> Model | None:
    """A model of OpenRouter's list as the agent takes it, or nothing where the list's entry is not one it keeps.

    Kept are the models whose `supported_parameters` hold `tools`, that are
    not a `:batch` variant, and whose input and output prices the list states.
    The context is the entry's `context_length`, the most it writes its top
    provider's `max_completion_tokens` (`DEFAULT_MAX_OUTPUT`, within the
    context, where that is null), and its prices the entry's per-token
    `pricing` in dollars per million, cache reads and writes included; a long
    prompt's higher rates (`pricing.overrides`) are left to OpenRouter's own
    figure of what a request cost. It can do what the entry says: pictures
    where `image` is among its input modalities, thinking where it takes
    `reasoning`, caching where the cache's reads have a price, at the efforts
    its `reasoning.supported_efforts` names. Every model of the list calls
    several tools in one reply, which OpenRouter's `parallel_tool_calls` turns
    off and has on by default, so that it is among a model's parameters says
    only that it can be turned off.
    """
    model_id = entry.get("id")
    parameters = entry.get("supported_parameters") or ()
    if not isinstance(model_id, str) or "tools" not in parameters or model_id.endswith(":batch"):
        return None
    pricing = entry.get("pricing") or {}
    prompt, completion = per_million(pricing.get("prompt")), per_million(pricing.get("completion"))
    if prompt is None or completion is None:
        return None
    cache_read = per_million(pricing.get("input_cache_read"))
    top = entry.get("top_provider") or {}
    context = whole(entry.get("context_length")) or whole(top.get("context_length")) or DEFAULT_CONTEXT
    can = {"tools", "parallel_tools", "search", "fetch"}
    if "image" in ((entry.get("architecture") or {}).get("input_modalities") or ()):
        can.add("images")
    if "reasoning" in parameters:
        can.add("thinking")
    if cache_read is not None:
        can.add("caching")
    named = (entry.get("reasoning") or {}).get("supported_efforts") or ()
    efforts = tuple(effort for effort in EFFORTS if effort in named)
    return Model(
        id=model_id,
        provider=OPENROUTER,
        label=named_once(entry.get("name")) or model_id,
        context=context,
        max_output=whole(top.get("max_completion_tokens")) or min(DEFAULT_MAX_OUTPUT, context),
        price=Price(prompt, completion, cache_read or 0.0, per_million(pricing.get("input_cache_write")) or 0.0),
        can=frozenset(can),
        efforts=efforts or None,
        loops=frozenset({MOODY}),
        featured=model_id in featured,
    )


def claude_price(pricing: Any) -> Price | None:
    """The price of a Claude model as an entry of OpenRouter's list states it, or nothing where it is not whole.

    Every kind of token a turn reads or writes has to have a price that is
    positive and under `MOST_USD`, the hour's write (`input_cache_write_1h`)
    and the five minutes' among them. A price that rises with a prompt's
    length (`overrides`) is refused too: a turn is charged by its token
    counts, which do not say how long each request's prompt was.
    """
    if not isinstance(pricing, dict) or pricing.get("overrides"):
        return None
    found: list[float] = []
    for name in ("prompt", "completion", "input_cache_read", "input_cache_write_1h", "input_cache_write"):
        price = per_million(pricing.get(name))
        if price is None or not 0 < price <= MOST_USD:
            return None
        found.append(price)
    return Price(*found)


def supports(capabilities: Any, *path: str) -> bool:
    """Whether the capabilities Anthropic lists of a model say the one at `path` is supported."""
    for name in path:
        capabilities = capabilities.get(name) if isinstance(capabilities, dict) else None
    return isinstance(capabilities, dict) and capabilities.get("supported") is True


def reached(entry: dict[str, Any]) -> Model | None:
    """A model of Anthropic's list as a discovered one would be, still unpriced, or nothing where it may not be offered.

    It has to have an id of `CLAUDE_ID`'s form, be `active`, read pictures,
    think adaptively, and say how much it reads and writes. Its label is made
    from its id.
    """
    model_id = entry.get("id")
    named = claude_version(model_id) if isinstance(model_id, str) else None
    capabilities = entry.get("capabilities")
    context, max_output = whole(entry.get("max_input_tokens")), whole(entry.get("max_tokens"))
    if (
        named is None
        or entry.get("lifecycle") != "active"
        or not supports(capabilities, "image_input")
        or not supports(capabilities, "thinking", "types", "adaptive")
        or not 0 < context <= MOST_TOKENS
        or not 0 < max_output <= MOST_TOKENS
    ):
        return None
    family, (major, minor) = named
    can = {"tools", "parallel_tools", "images", "thinking", "caching"}
    if supports(capabilities, "server_tools", "web_search"):
        can.update(("search", "fetch"))
    if supports(capabilities, "context_management", "compact_20260112"):
        can.add("compaction")
    efforts = tuple(effort for effort in EFFORTS if supports(capabilities, "effort", effort))
    return Model(
        id=model_id,
        provider=ANTHROPIC,
        label=f"Claude {family.title()} {major}" + (f".{minor}" if minor else ""),
        context=context,
        max_output=max_output,
        price=Price(0.0, 0.0),
        can=frozenset(can),
        efforts=efforts or None,
        loops=frozenset(LOOPS),
        featured=True,
        discovered=True,
        filters=supports(capabilities, "code_execution"),
    )


def planned_id(model_id: str) -> bool:
    """Whether a model id is of a ChatGPT plan's form (`PLAN_PREFIX`), which only an account's connection holds."""
    return model_id.startswith(PLAN_PREFIX)


def planned(entry: Listed) -> Model:
    """A model of a ChatGPT plan's list as the agent takes it, under its Moody id.

    The plan bills nothing per request, so its price is zero, which the page
    shows. Only the Moody loop runs it. It calls tools, several at once,
    thinks, reads a cached prefix, and has OpenAI search the web for it, and
    reads pictures unless the list says it takes none; OpenAI fetches no page
    for it and compacts nothing on its side. Its context is the list's, else
    `DEFAULT_CONTEXT`, and its efforts the list's, else `PLAN_EFFORTS`.
    """
    can = {"tools", "parallel_tools", "thinking", "caching", "search"}
    if entry.images is not False:
        can.add("images")
    return Model(
        id=PLAN_PREFIX + entry.slug,
        provider=CHATGPT,
        label=entry.label or entry.slug,
        context=entry.context or DEFAULT_CONTEXT,
        max_output=DEFAULT_MAX_OUTPUT,
        price=Price(0.0, 0.0),
        can=frozenset(can),
        efforts=tuple(entry.efforts) or PLAN_EFFORTS,
        loops=frozenset({MOODY}),
    )


def kept_copy(had: bool) -> str:
    """What is offered of a list that could not be read, as the log says it."""
    return "the last copy" if had else "the catalog's models"


class Listing(Generic[Read]):
    """Another party's list of models, read when first needed, kept `LIST_SECONDS`, and read again after that.

    `fetch` returns the list's JSON and `parse` what is kept of it, raising
    `ValueError` for a body that is not a good read. A read that fails keeps
    the last good copy and is tried again after `RETRY_SECONDS`. A reader
    that finds the copy current, or holds a copy while another thread reads
    the list, takes the copy it has. Only a reader with no copy at all waits
    for the read under way, which is the first read of the process, so that
    its first request does not miss a whole list that is a moment away.

    A failure is logged as `failed(error, had)`, which says whose list it was
    and what is offered in its place.
    """

    def __init__(
        self,
        fetch: Callable[[], Any],
        parse: Callable[[Any], Read],
        clock: Callable[[], float],
        failed: Callable[[Exception, bool], str],
    ) -> None:
        self._fetch = fetch
        self._parse = parse
        self._clock = clock
        self._failed = failed
        self._copy: Read | None = None
        # When the list is next read: at once at first, an hour after a good read, a minute after a failed one
        self._due = float("-inf")
        self._fetching = threading.Lock()

    def get(self) -> Read | None:
        """What is kept of the list, read again where the copy is due, or nothing until one read succeeded."""
        if self._clock() < self._due:
            return self._copy
        if not self._fetching.acquire(blocking=self._copy is None):
            return self._copy
        try:
            if self._clock() < self._due:
                return self._copy
            try:
                self._copy = self._parse(self._fetch())
                self._due = self._clock() + LIST_SECONDS
            except Exception as error:  # whatever the list or its read does, a request goes on with what was had
                print(self._failed(error, self._copy is not None))
                self._due = self._clock() + RETRY_SECONDS
            return self._copy
        finally:
            self._fetching.release()


@dataclass(frozen=True)
class OpenRouterCopy:
    """What is kept of OpenRouter's list: its models as offered, and the prices it states of Claude's by its own ids."""

    models: dict[str, Model]
    claude: dict[str, Price]


class Models:
    """The models the deployment's keys reach, from the catalog and the two live lists.

    `catalog` is the catalog's data (`Catalog.data`), whose `agent` section
    names the providers and the featured models. `config` is read for the
    keys, the default model, and the Anthropic tiers, as it was when the
    registry was made. `fetch` reads OpenRouter's list from its address and
    returns its JSON (`fetch_list` where none is given), and `fetch_claude`
    Anthropic's with its key (`fetch_anthropic`); a test gives its own, with a
    `clock` that it moves. `choices` gives the operator's choices by `ROLES`
    (`service.Sessions.model_choices`), and is none until the service sets it.

    Raises:
        KeyError: The catalog has no `agent` section, or one of its entries lacks a field.
        ValueError: The catalog names a provider, loop, or capability there is none of.
    """

    def __init__(
        self,
        catalog: dict[str, Any],
        config: Config,
        fetch: Callable[[str], Any] | None = None,
        clock: Callable[[], float] = time.monotonic,
        fetch_claude: Callable[[str], Any] | None = None,
    ) -> None:
        agent = catalog["agent"]
        self.config = config
        self.providers: dict[str, dict[str, Any]] = {entry["id"]: entry for entry in agent["providers"]}
        self.default_id: str = agent.get("default_model", "")
        self.free_id: str = agent.get("free_model", "")
        loops = [entry["value"] for entry in agent["loops"]]
        if sorted(loops) != sorted(LOOPS):
            raise ValueError(f"catalog.json: agent.loops are {', '.join(loops)}; the loops are {', '.join(LOOPS)}")
        entries = agent["models"]
        unknown = sorted({entry["provider"] for entry in entries} - set(self.providers))
        if unknown:
            raise ValueError(f"catalog.json: agent.models name providers {', '.join(unknown)} that agent.providers does not")
        # The catalog's models, in its order, which is the order the page shows them in
        self.rank = {entry["id"]: index for index, entry in enumerate(entries)}
        self.anthropic = {entry["id"]: catalogued(entry) for entry in entries if entry["provider"] == ANTHROPIC}
        self.stand_ins = {
            entry["id"]: stand_in(entry) for entry in entries if entry["provider"] == OPENROUTER and self.kept(entry["id"])
        }
        # The newest curated version of each Claude family, which a discovered model has to be newer than, and where
        # the family first stands in the catalog, which is where its discovered models are shown
        self.newest: dict[str, tuple[int, int]] = {}
        self.family_rank: dict[str, int] = {}
        for model_id in self.anthropic:
            named = claude_version(model_id)
            if named is not None:
                family, version = named
                self.newest[family] = max(version, self.newest.get(family, version))
                self.family_rank.setdefault(family, self.rank[model_id])
        self.choices: Callable[[], Mapping[str, str]] = dict
        # Every discovered model offered since the registry was made, which prices a turn still on one (`seen`)
        self._seen: dict[str, Model] = {}
        read_list, read_claude = fetch or fetch_list, fetch_claude or fetch_anthropic
        self._openrouter: Listing[OpenRouterCopy] = Listing(
            lambda: read_list(self.providers[OPENROUTER]["models_url"]),
            self.converted,
            clock,
            lambda error, had: "models: OpenRouter's list of models could not be read, offering "
            f"{kept_copy(had)}: {error!r}",
        )
        self._anthropic: Listing[dict[str, Model]] = Listing(
            lambda: read_claude(config.anthropic_key),
            self.newer,
            clock,
            # The kind of failure alone: the words of one may hold what was sent, the key among it
            lambda error, had: "models: Anthropic's list of models could not be read, offering "
            f"{kept_copy(had)}: {type(error).__name__}",
        )

    def keyed(self, provider_id: str) -> bool:
        """Whether the deployment holds the key of a provider, without which none of its models is offered."""
        keys = {ANTHROPIC: self.config.anthropic_key, OPENROUTER: self.config.openrouter_key}
        return bool(keys.get(provider_id))

    def kept(self, model_id: str) -> bool:
        """Whether an OpenRouter model may be offered beside the Anthropic key: Claude goes to Anthropic directly where it can."""
        return not (self.keyed(ANTHROPIC) and vendor(model_id) == ANTHROPIC)

    def get(self, model_id: str) -> Model | None:
        """The model of an id where the deployment offers it: its provider has a key, and it is the catalog's or the list's.

        An id the catalog gives Anthropic reads no list. An id of a Claude
        model newer than the catalog's reads Anthropic's (`discovered`), and
        only an id that could be OpenRouter's reads OpenRouter's. An id of a
        ChatGPT plan's form is never the deployment's (`planned_id`) and reads
        nothing.
        """
        if not isinstance(model_id, str) or not model_id or planned_id(model_id):
            return None
        if model_id in self.anthropic:
            return self.anthropic[model_id] if self.keyed(ANTHROPIC) else None
        named = claude_version(model_id)
        if named is not None and self.keyed(ANTHROPIC):
            family, version = named
            newer = family in self.newest and version > self.newest[family]
            return self.discovered().get(model_id) if newer else None
        if not self.keyed(OPENROUTER):
            return None
        return self.openrouter().get(model_id)

    def available(self) -> list[Model]:
        """Every model on offer, in the order the page shows them.

        The catalog's come first, in its order, each Claude family's discovered
        models before its curated ones, newest first; then the rest by
        provider, as the catalog orders them, and name.
        """
        offered = [*self.anthropic.values(), *self.discovered().values()] if self.keyed(ANTHROPIC) else []
        if self.keyed(OPENROUTER):
            offered += self.openrouter().values()
        providers = {provider: index for index, provider in enumerate(self.providers)}

        def place(model: Model) -> tuple[int, int, int, int, int, str, str]:
            named = claude_version(model.id)
            if model.discovered and named is not None:
                family, (major, minor) = named
                return (0, self.family_rank[family], 0, -major, -minor, "", "")
            if model.id in self.rank:
                return (0, self.rank[model.id], 1, 0, 0, "", "")
            return (1, providers.get(model.provider, len(providers)), 0, 0, 0, model.label.casefold(), model.id)

        return sorted(offered, key=place)

    def default(self, chosen: bool = True) -> Model | None:
        """The model a turn runs on where the person chose none, or nothing where no provider has a key.

        The operator's choice where it is on offer, else `Config.agent_model`
        where that is, else the catalog's `agent.default_model` where that is,
        else the first model on offer, so a deployment with only OpenRouter's
        key still has a default. With `chosen` false the operator's choice is
        left out, which is what the admin page shows choosing nothing gives.
        """
        operators = self.choices().get("default") if chosen else None
        for model_id in (operators, self.config.agent_model, self.default_id):
            model = self.get(model_id)
            if model is not None:
                return model
        offered = self.available()
        return offered[0] if offered else None

    def free(self, chosen: bool = True) -> Model | None:
        """The model an account that is not paid for runs on, or nothing where the deployment holds it to none.

        The operator's choice where it is on offer, else the catalog's
        `agent.free_model` where that is, each an Anthropic model, which both
        loops run; else the default model. With `chosen` false the operator's
        choice is left out. Nothing where the catalog names none and the
        operator chose none.
        """
        operators = self.choices().get("free") if chosen else None
        for model_id in (operators, self.free_id):
            model = self.get(model_id) if model_id else None
            if model is not None and model.provider == ANTHROPIC:
                return model
        return self.default(chosen) if operators or self.free_id else None

    def tier_id(self, tier: str, chosen: bool = True) -> str:
        """The id of the Anthropic model of a subagent's `balanced` or `light` tier, or `inherit`.

        The operator's choice where it is on offer (the `balanced` tier's
        alone, and only where `chosen`), else what `Config.agent_model_balanced`
        or `Config.agent_model_light` names, else, where that is empty, what
        the catalog's provider entry names; `inherit` where that is no
        Anthropic model on offer.
        """
        operators = self.choices().get(tier) if chosen and tier in ROLES else None
        configured = {"balanced": self.config.agent_model_balanced, "light": self.config.agent_model_light}[tier]
        catalogs = self.providers.get(ANTHROPIC, {}).get("tiers", {}).get(tier, "inherit")
        for named in (operators, configured or catalogs):
            if named == "inherit":
                return named
            found = self.get(named) if named else None
            if found is not None and found.provider == ANTHROPIC:
                return found.id
        return "inherit"

    def tier(self, model: Model, tier: str) -> Model:
        """The model a subagent of a tier runs on under a parent on `model`.

        `inherit` is the parent's model. `balanced` and `light` are, for an
        Anthropic parent, what `tier_id` names, and for any other what the
        parent's provider names for them in the catalog. A tier the provider
        leaves at `inherit`, or names a model that is not on offer or is another
        provider's, is the parent's model: a subagent runs where its parent's
        key and loop reach.

        Raises:
            ValueError: `tier` is none of `TIERS`.
        """
        if tier not in TIERS:
            raise ValueError(f"a subagent's model is {', '.join(TIERS)}, not {tier!r}")
        if tier == "inherit":
            return model
        if model.provider == ANTHROPIC:
            named = self.tier_id(tier)
        else:
            named = self.providers.get(model.provider, {}).get("tiers", {}).get(tier, "inherit")
        if named == "inherit":
            return model
        found = self.get(named)
        return found if found is not None and found.provider == model.provider else model

    def discovered(self) -> dict[str, Model]:
        """The Claude models newer than the catalog's that the key reaches and that have a price, by id.

        None without Anthropic's key, before a list was read, or where
        Anthropic's list holds nothing newer, which reads no price at all.
        """
        if not self.keyed(ANTHROPIC):
            return {}
        candidates = self._anthropic.get()
        listed = self._openrouter.get() if candidates else None
        if not candidates or listed is None:
            return {}
        found = {
            model_id: replace(model, price=listed.claude[priced_as(model_id)])
            for model_id, model in candidates.items()
            if priced_as(model_id) in listed.claude
        }
        self._seen.update(found)
        return found

    def seen(self, model_id: str) -> Model | None:
        """A Claude model as this registry has priced it, reading no list: the catalog's, or a discovered one once offered.

        It prices a turn that is running, so it still answers for a discovered
        model that a later read of a list no longer offers.
        """
        return self.anthropic.get(model_id) or self._seen.get(model_id)

    def newer(self, body: Any) -> dict[str, Model]:
        """The candidates of a body of Anthropic's list, unpriced, by id (`reached`): those newer than the catalog's.

        Raises:
            ValueError: The body has no list of models, or none with a Claude id, which a good read never does.
        """
        entries = body.get("data") if isinstance(body, dict) else None
        if not isinstance(entries, list):
            raise ValueError("the body has no list of models under `data`")
        found: dict[str, Model] = {}
        understood = False
        for entry in entries:
            model_id = entry.get("id") if isinstance(entry, dict) else None
            named = claude_version(model_id) if isinstance(model_id, str) else None
            if named is None:
                continue
            understood = True
            family, version = named
            if model_id in self.anthropic or family not in self.newest or version <= self.newest[family]:
                continue
            model = reached(entry)
            if model is not None:
                found[model.id] = model
        if not understood:
            raise ValueError("the list has no Claude model")
        return found

    def provider(self, provider_id: str) -> dict[str, Any]:
        """The catalog's entry of a provider: its label, its tiers, and for OpenRouter its API's address and its list's.

        Raises:
            KeyError: The catalog has no such provider.
        """
        return self.providers[provider_id]

    def openrouter(self) -> dict[str, Model]:
        """OpenRouter's models as offered, by id: the last good copy of its list, or the catalog's before any was had."""
        listed = self._openrouter.get()
        return self.stand_ins if listed is None else listed.models

    def converted(self, body: Any) -> OpenRouterCopy:
        """What is kept of a body of OpenRouter's list: the models it offers (`listed`, `kept`) and Claude's prices.

        An entry that is not shaped as the list's are is passed over, since
        the list is another party's and one odd entry should not cost the rest.

        Raises:
            ValueError: The body has no list of models, or keeps none of them, which a good read never does.
        """
        entries = body.get("data") if isinstance(body, dict) else None
        if not isinstance(entries, list):
            raise ValueError("the body has no list of models under `data`")
        featured = frozenset(self.rank)
        found: dict[str, Model] = {}
        claude: dict[str, Price] = {}
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            model_id = entry.get("id")
            if isinstance(model_id, str) and model_id.startswith("anthropic/claude-"):
                price = claude_price(entry.get("pricing"))
                if price is not None:
                    claude[model_id] = price
            try:
                model = listed(entry, featured)
            except (AttributeError, TypeError, ValueError):
                continue
            if model is not None and self.kept(model.id):
                found[model.id] = model
        if not found:
            raise ValueError("the list has no model that calls tools")
        return OpenRouterCopy(found, claude)
