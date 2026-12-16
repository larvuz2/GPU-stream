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

- Anthropic's models are the catalog's (`catalog.json`, `agent.models`): a
  few, each described and priced there, since Anthropic's own list of models
  says nothing of what they cost. Both loops run them.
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

The catalog's models are featured: the page shows them first, in the
catalog's order, then the rest by provider and name (`Models.available`). The
deployment's default model is the first of `Config.agent_model` and the
catalog's `agent.default_model` that is on offer, else the first model on
offer (`Models.default`). A subagent's tier is a model of its parent's
provider, as the catalog's provider entry names it (`Models.tier`).

The API answers requests on threads, and an agent's turn reads the registry
from its own. The copy of the list is replaced whole and never changed in
place, and one thread at a time fetches it: a reader sees one copy or the
next, a reader that has a copy never waits on a fetch, and a fetch already
under way is never started a second time beside it.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import TYPE_CHECKING, Any, Callable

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
    """What a model costs, in dollars per million tokens: input, output, and the cache's reads and writes."""

    input: float
    output: float
    cache_read: float = 0.0
    cache_write: float = 0.0


@dataclass(frozen=True)
class Model:
    """One model the agent can run on.

    `id` is the model as its provider names it (`claude-sonnet-5-5` at
    Anthropic, `openai/gpt-5.6` at OpenRouter), or, for a ChatGPT plan's,
    `PLAN_PREFIX` and OpenAI's slug (`chatgpt:gpt-5.5`). `context` and `max_output` are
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


def fetch_list(url: str) -> Any:
    """OpenRouter's public list of models, as its JSON; it takes no key, so none is sent.

    Raises:
        httpx.HTTPError: The list could not be read.
    """
    response = httpx.get(url, timeout=FETCH_SECONDS, headers={"Accept": "application/json"})
    response.raise_for_status()
    return response.json()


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
    except (InvalidOperation, ValueError):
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


class Models:
    """The models the deployment's keys reach, from the catalog and OpenRouter's live list.

    `catalog` is the catalog's data (`Catalog.data`), whose `agent` section
    names the providers and the featured models. `config` is read for the
    keys, the default model, and the Anthropic tiers, as it was when the
    registry was made. `fetch` reads OpenRouter's list from its address and
    returns its JSON (`fetch_list` where none is given); a test gives its own,
    with a `clock` that it moves.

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
    ) -> None:
        agent = catalog["agent"]
        self.config = config
        self.providers: dict[str, dict[str, Any]] = {entry["id"]: entry for entry in agent["providers"]}
        self.default_id: str = agent.get("default_model", "")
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
        self._fetch = fetch or fetch_list
        self._clock = clock
        # The last good copy of OpenRouter's list, as the models kept of it; nothing until one was had
        self._copy: dict[str, Model] | None = None
        # When the list is next read: at once at first, an hour after a good read, a minute after a failed one
        self._due = float("-inf")
        self._fetching = threading.Lock()

    def keyed(self, provider_id: str) -> bool:
        """Whether the deployment holds the key of a provider, without which none of its models is offered."""
        keys = {ANTHROPIC: self.config.anthropic_key, OPENROUTER: self.config.openrouter_key}
        return bool(keys.get(provider_id))

    def kept(self, model_id: str) -> bool:
        """Whether an OpenRouter model may be offered beside the Anthropic key: Claude goes to Anthropic directly where it can."""
        return not (self.keyed(ANTHROPIC) and vendor(model_id) == ANTHROPIC)

    def get(self, model_id: str) -> Model | None:
        """The model of an id where the deployment offers it: its provider has a key, and it is the catalog's or the list's.

        An id the catalog gives Anthropic is never looked for on OpenRouter,
        so only an id that could be OpenRouter's reads its list, and that once
        an hour. An id of a ChatGPT plan's form is never the deployment's
        (`planned_id`) and reads nothing.
        """
        if not isinstance(model_id, str) or not model_id or planned_id(model_id):
            return None
        if model_id in self.anthropic:
            return self.anthropic[model_id] if self.keyed(ANTHROPIC) else None
        if not self.keyed(OPENROUTER):
            return None
        return self.openrouter().get(model_id)

    def available(self) -> list[Model]:
        """Every model on offer: the catalog's first, in its order, then the rest by provider, as the catalog orders them, and name."""
        offered = [*self.anthropic.values()] if self.keyed(ANTHROPIC) else []
        if self.keyed(OPENROUTER):
            offered += self.openrouter().values()
        providers = {provider: index for index, provider in enumerate(self.providers)}

        def place(model: Model) -> tuple[int, int, str, str]:
            if model.id in self.rank:
                return (0, self.rank[model.id], "", "")
            return (1, providers.get(model.provider, len(providers)), model.label.casefold(), model.id)

        return sorted(offered, key=place)

    def default(self) -> Model | None:
        """The model a turn runs on where the person chose none, or nothing where no provider has a key.

        `Config.agent_model` where it is on offer, else the catalog's
        `agent.default_model` where that is, else the first model on offer,
        so a deployment with only OpenRouter's key still has a default.
        """
        for model_id in (self.config.agent_model, self.default_id):
            model = self.get(model_id)
            if model is not None:
                return model
        offered = self.available()
        return offered[0] if offered else None

    def tier(self, model: Model, tier: str) -> Model:
        """The model a subagent of a tier runs on under a parent on `model`.

        `inherit` is the parent's model. `balanced` and `light` are what the
        parent's provider names for them in the catalog, for Anthropic
        `Config.agent_model_balanced` and `Config.agent_model_light` where they
        name one, since the deployment sets those. A tier the provider leaves at
        `inherit`, or names a model that is not on offer or is another
        provider's, is the parent's model: a subagent runs where its parent's
        key and loop reach.

        Raises:
            ValueError: `tier` is none of `TIERS`.
        """
        if tier not in TIERS:
            raise ValueError(f"a subagent's model is {', '.join(TIERS)}, not {tier!r}")
        if tier == "inherit":
            return model
        named = self.providers.get(model.provider, {}).get("tiers", {}).get(tier, "inherit")
        if model.provider == ANTHROPIC:
            configured = {"balanced": self.config.agent_model_balanced, "light": self.config.agent_model_light}[tier]
            named = configured or named
        if named == "inherit":
            return model
        found = self.get(named)
        return found if found is not None and found.provider == model.provider else model

    def provider(self, provider_id: str) -> dict[str, Any]:
        """The catalog's entry of a provider: its label, its tiers, and for OpenRouter its API's address and its list's.

        Raises:
            KeyError: The catalog has no such provider.
        """
        return self.providers[provider_id]

    def openrouter(self) -> dict[str, Model]:
        """OpenRouter's models as offered, by id: the last good copy of its list, or the catalog's before any was had."""
        live = self.live()
        return self.stand_ins if live is None else live

    def live(self) -> dict[str, Model] | None:
        """The models kept of OpenRouter's list, read again where the copy is due, or nothing until one read succeeded.

        A reader that finds the copy current, or holds a copy while another
        thread reads the list, takes the copy it has. Only a reader with no
        copy at all waits for the read under way, which is the first read of
        the process, so that its first request does not see the catalog's few
        models where the whole list is a moment away.
        """
        if self._clock() < self._due:
            return self._copy
        if not self._fetching.acquire(blocking=self._copy is None):
            return self._copy
        try:
            if self._clock() < self._due:
                return self._copy
            try:
                self._copy = self.converted(self._fetch(self.providers[OPENROUTER]["models_url"]))
                self._due = self._clock() + LIST_SECONDS
            except Exception as error:  # whatever the list or its read does, a request goes on with what was had
                kept = "the last copy" if self._copy is not None else "the catalog's models"
                print(f"models: OpenRouter's list of models could not be read, offering {kept}: {error!r}")
                self._due = self._clock() + RETRY_SECONDS
            return self._copy
        finally:
            self._fetching.release()

    def converted(self, body: Any) -> dict[str, Model]:
        """The models kept of a body of OpenRouter's list, by id (`listed`, `kept`).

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
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            try:
                model = listed(entry, featured)
            except (AttributeError, TypeError, ValueError):
                continue
            if model is not None and self.kept(model.id):
                found[model.id] = model
        if not found:
            raise ValueError("the list has no model that calls tools")
        return found
