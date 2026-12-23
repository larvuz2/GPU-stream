# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The registry of the models the agent can run on, with OpenRouter's list stood in for.

`Listing` is OpenRouter's public list of models as `Models` reads it: a body
it hands back, or a failure, and a count of the reads, with a clock the test
moves. What is tested is this side: which entries of the list are kept and
what each becomes, that a provider's models are offered only where its key
is, the order the page shows them in, the default and a subagent's tier, and
that the list is read once an hour, kept when a read fails, read by one
thread at a time, and never read where no model of OpenRouter's is needed.
`Claude` is Anthropic's list the same way, shaped as its API reference writes
it, for the discovery of a newer Claude model: which are offered and at what
price, that a failed read keeps the last copy and says nothing of the key, and
the operator's choice of a default among them.
Run with `pytest moody/control`.
"""

from __future__ import annotations

import copy
import threading
from pathlib import Path
from typing import Any

import httpx
import pytest

import chatgpt_plan
import provider_chatgpt
from chatgpt_plan import Listed
from models import (
    ANTHROPIC_MODELS_URL,
    CHATGPT,
    CLAUDE_SDK,
    DEFAULT_CONTEXT,
    LIST_SECONDS,
    MOODY,
    PLAN_EFFORTS,
    PLAN_PREFIX,
    RETRY_SECONDS,
    Model,
    Models,
    Price,
    named_once,
    planned,
    planned_id,
    priced_as,
)
# The real reader, which `conftest.py` stands in for in every test
from models import fetch_anthropic
from service import Catalog, Config

CATALOG = Catalog(Path(__file__).resolve().parent.parent / "catalog.json")
# The catalog's agent section as these tests give it: two Claude models and two of OpenRouter's featured
AGENT: dict[str, Any] = {
    "default_model": "claude-big",
    "loops": [{"value": CLAUDE_SDK, "label": "Claude Code", "help": "."}, {"value": MOODY, "label": "Moody", "help": "."}],
    "providers": [
        {"id": "anthropic", "label": "Anthropic", "tiers": {"balanced": "claude-small", "light": "claude-small"}},
        {"id": "openrouter", "label": "OpenRouter", "base_url": "https://openrouter.example.test/api/v1",
         "models_url": "https://openrouter.example.test/api/v1/models", "tiers": {"balanced": "inherit", "light": "inherit"}},
    ],
    "models": [
        {"id": "claude-big", "provider": "anthropic", "label": "Claude Big", "context": 1000000, "max_output": 128000,
         "price": {"input": 8, "output": 40, "cache_read": 0.2, "cache_write": 10},
         "can": ["tools", "parallel_tools", "images", "thinking", "caching", "search", "fetch", "compaction"],
         "efforts": ["max", "xhigh", "high", "medium", "low"]},
        {"id": "claude-small", "provider": "anthropic", "label": "Claude Small", "context": 1000000, "max_output": 128000,
         "price": {"input": 0.1, "output": 0.5, "cache_read": 0.01, "cache_write": 0.125},
         "can": ["tools", "images", "thinking"], "efforts": ["high", "low"]},
        {"id": "zeta/strong", "provider": "openrouter", "label": "Zeta Strong"},
        {"id": "acme/fast", "provider": "openrouter"},
    ],
}


def entry(model_id: str, name: str = "", **changes: Any) -> dict[str, Any]:
    """One model of OpenRouter's list as its API writes it: a priced model that calls tools, unless `changes` say otherwise."""
    listed: dict[str, Any] = {
        "id": model_id,
        "name": name or model_id,
        "context_length": 200_000,
        "architecture": {"input_modalities": ["text"], "output_modalities": ["text"]},
        "pricing": {"prompt": "0.000002", "completion": "0.00001"},
        "top_provider": {"context_length": 200_000, "max_completion_tokens": 64_000},
        "supported_parameters": ["max_tokens", "temperature", "tool_choice", "tools"],
    }
    for name_of, value in changes.items():
        listed[name_of] = value
    return listed


def listing_body(*extra: dict[str, Any]) -> dict[str, Any]:
    """A body of the list: the two featured models, two others, and what a test adds."""
    return {
        "data": [
            entry("zeta/strong", "Zeta: Strong"),
            entry("acme/fast", "Acme: Fast"),
            entry("acme/plain", "Acme: Plain"),
            entry("beta/other", "Beta: Other"),
            *extra,
        ]
    }


class Listing:
    """OpenRouter's list as the registry reads it: what each read answers, the reads made, and the clock."""

    def __init__(self, body: Any = None) -> None:
        self.body = listing_body() if body is None else body
        self.failing: Exception | None = None
        self.reads: list[str] = []
        self.now = 1000.0

    def __call__(self, url: str) -> Any:
        self.reads.append(url)
        if self.failing is not None:
            raise self.failing
        return copy.deepcopy(self.body)

    def clock(self) -> float:
        return self.now


def config(**changes: Any) -> Config:
    values: dict[str, Any] = {
        "supabase_url": "", "supabase_key": "", "stripe_key": "", "stripe_webhook_secret": "", "site_url": "",
        "capacity": 1, "tiers": frozenset(), "pin_regions": False, "anthropic_key": "sk-ant-test", "openrouter_key": "sk-or-test",
    }
    return Config(**{**values, **changes})


def registry(listing: Listing, agent: dict[str, Any] | None = None, **changes: Any) -> Models:
    return Models({"agent": agent or AGENT}, config(**changes), fetch=listing, clock=listing.clock)


def ids(models: list[Model]) -> list[str]:
    return [model.id for model in models]


def test_openrouters_list_is_kept_to_priced_models_that_call_tools_with_claude_going_to_anthropic_where_it_can():
    listing = Listing(listing_body(
        entry("acme/quiet", supported_parameters=["max_tokens", "temperature"]),
        entry("acme/plain:batch"),
        entry("openrouter/auto", pricing={"prompt": "-1", "completion": "-1"}),
        entry("acme/unpriced", pricing={}),
        entry("anthropic/claude-big", "Anthropic: Claude Big"),
        entry("~anthropic/claude-latest", "Anthropic: Claude Latest"),
        "not an entry",
        entry("acme/odd", architecture="text only"),
    ))
    models = registry(listing)

    offered = ids(models.available())
    assert offered[:4] == ["claude-big", "claude-small", "zeta/strong", "acme/fast"], "the catalog's models first, in its order"
    assert set(offered[4:]) == {"acme/plain", "beta/other"}, (
        "no model that calls no tools, no batch variant, no model of no stated price, no Claude beside the Anthropic key, "
        "and nothing of an entry not shaped as the list's"
    )
    assert models.get("acme/plain:batch") is None and models.get("openrouter/auto") is None

    without_anthropic = registry(listing, anthropic_key="", agent_loops=frozenset({MOODY}), agent_loop=MOODY)
    assert {"anthropic/claude-big", "~anthropic/claude-latest"} <= set(ids(without_anthropic.available())), (
        "without the Anthropic key, Claude is OpenRouter's to offer"
    )
    assert without_anthropic.get("claude-big") is None and without_anthropic.get("anthropic/claude-big") is not None


def test_a_model_of_the_list_can_do_what_its_entry_says_at_the_prices_it_states():
    seeing = entry(
        "acme/seeing", "Acme: Seeing",
        architecture={"input_modalities": ["text", "image", "file"]},
        pricing={"prompt": "0.0000003", "completion": "0.0000025", "input_cache_read": "0.00000003", "input_cache_write": "0.000000375"},
        supported_parameters=["tools", "reasoning", "parallel_tool_calls"],
        reasoning={"mandatory": False, "supported_efforts": ["low", "none", "xhigh", "high", "unheard"]},
        top_provider={"context_length": 400_000, "max_completion_tokens": None},
        context_length=400_000,
    )
    plain = entry("acme/plainer", context_length=None, top_provider={"context_length": 8_000, "max_completion_tokens": None})
    models = registry(Listing(listing_body(seeing, plain)))

    model = models.get("acme/seeing")
    assert model is not None and (model.provider, model.label, model.featured) == ("openrouter", "Acme: Seeing", False)
    assert model.price == Price(input=0.3, output=2.5, cache_read=0.03, cache_write=0.375), "per token, in dollars per million, exactly"
    assert model.can == {"tools", "parallel_tools", "images", "thinking", "caching", "search", "fetch"}, "never compaction"
    assert model.efforts == ("xhigh", "high", "low", "none"), "highest first, and none kept: it is how reasoning is turned off"
    assert model.loops == {MOODY}, "the Claude Agent SDK runs Claude alone"
    assert model.context == 400_000 and 0 < model.max_output < model.context, "a model that names no most it writes is given one"

    bare = models.get("acme/plain")
    assert bare is not None and bare.can == {"tools", "parallel_tools", "search", "fetch"} and bare.efforts is None
    assert bare.max_output == 64_000 and bare.price.cache_read == 0
    smaller = models.get("acme/plainer")
    assert smaller is not None and smaller.context == 8_000 and smaller.max_output <= smaller.context, "the top provider's context where the entry names none"

    claude = models.get("claude-big")
    assert claude is not None and claude.loops == {CLAUDE_SDK, MOODY} and claude.featured and "compaction" in claude.can
    assert claude.price == Price(8, 40, 0.2, 10) and claude.efforts == ("max", "xhigh", "high", "medium", "low")


def test_a_providers_models_are_offered_only_where_its_key_is_and_the_list_is_read_only_for_one_of_them():
    listing = Listing()
    assert registry(listing, anthropic_key="", openrouter_key="").available() == []
    assert registry(listing, anthropic_key="", openrouter_key="").default() is None

    anthropic_only = registry(listing, openrouter_key="")
    assert ids(anthropic_only.available()) == ["claude-big", "claude-small"]
    assert anthropic_only.get("zeta/strong") is None and anthropic_only.default().id == "claude-big"
    assert listing.reads == [], "a deployment without OpenRouter's key never reads its list"

    both = registry(listing)
    assert both.get("claude-small") is not None and both.get("") is None and both.get(None) is None
    assert listing.reads == [], "nor does looking up a model of the catalog's Anthropic"
    assert both.get("acme/plain") is not None and listing.reads == [AGENT["providers"][1]["models_url"]]

    openrouter_only = registry(listing, anthropic_key="", agent_loops=frozenset({MOODY}), agent_loop=MOODY)
    assert openrouter_only.get("claude-big") is None and openrouter_only.default().id == "zeta/strong", (
        "a deployment's default it cannot reach gives way to the first model on offer"
    )


def test_the_list_is_read_once_an_hour_and_its_last_good_copy_kept_while_a_read_fails():
    listing = Listing()
    models = registry(listing)
    assert models.get("beta/other") is not None and models.get("acme/plain") is not None and len(listing.reads) == 1

    listing.now += LIST_SECONDS - 1
    models.available()
    assert len(listing.reads) == 1, "a copy is good for an hour"

    listing.now += 2
    listing.body = listing_body(entry("new/one", "New: One"))
    listing.failing = OSError("unreachable")
    assert models.get("beta/other") is not None and models.get("new/one") is None, "the last good copy stands"
    assert len(listing.reads) == 2
    models.available()
    listing.now += RETRY_SECONDS - 1
    models.available()
    assert len(listing.reads) == 2, "a failed read is not tried again for a minute, so no request waits on it each time"

    listing.now += 2
    listing.failing = None
    listing.body = {"data": []}
    assert models.get("beta/other") is not None and len(listing.reads) == 3, "a list that keeps no model is a failed read"

    listing.now += RETRY_SECONDS + 1
    listing.body = listing_body(entry("new/one", "New: One"))
    assert models.get("new/one") is not None and len(listing.reads) == 4


def test_before_any_copy_of_the_list_its_models_are_the_catalogs_own():
    listing = Listing()
    listing.failing = TimeoutError("timed out")
    models = registry(listing)

    assert ids(models.available()) == ["claude-big", "claude-small", "zeta/strong", "acme/fast"]
    strong, fast = models.get("zeta/strong"), models.get("acme/fast")
    assert strong is not None and fast is not None and models.get("acme/plain") is None
    assert (strong.label, fast.label) == ("Zeta Strong", "acme/fast"), "under the catalog's name, or its id"
    assert strong.loops == {MOODY} and "tools" in strong.can and strong.featured

    listing.now += RETRY_SECONDS + 1
    listing.failing = None
    assert ids(models.available())[2:] == ["zeta/strong", "acme/fast", "acme/plain", "beta/other"]
    assert models.get("zeta/strong").label == "Zeta: Strong", "the list's own name once a copy is had"


def test_the_catalogs_models_come_first_in_its_order_then_the_rest_by_name():
    listing = Listing({"data": [entry("acme/fast"), entry("b/two", "Bravo"), entry("a/one", "alpha"), entry("zeta/strong"), entry("c/three", "Charlie")]})
    models = registry(listing)
    assert ids(models.available()) == ["claude-big", "claude-small", "zeta/strong", "acme/fast", "a/one", "b/two", "c/three"]
    assert [model.featured for model in models.available()] == [True, True, True, True, False, False, False]

    gone = Listing({"data": [entry("acme/fast"), entry("b/two")]})
    assert ids(registry(gone).available())[2:] == ["acme/fast", "b/two"], "a featured model the list no longer has is not offered"


def test_the_default_model_is_the_deployments_then_the_catalogs_then_the_first_on_offer():
    listing = Listing()
    assert registry(listing).default().id == "claude-big"
    assert registry(listing, agent_model="claude-small").default().id == "claude-small"
    assert registry(listing, agent_model="beta/other").default().id == "beta/other"
    assert registry(listing, agent_model="gone/model").default().id == "claude-big", "a configured model not on offer gives way"
    assert registry(listing, agent={**AGENT, "default_model": "gone/too"}).default().id == "claude-big", "to the first on offer"


def test_a_subagents_tier_is_a_model_of_its_parents_provider():
    listing = Listing()
    models = registry(listing, agent_model_balanced="claude-big", agent_model_light="")
    big, strong = models.get("claude-big"), models.get("zeta/strong")

    assert models.tier(big, "inherit") is big and models.tier(strong, "inherit") is strong
    assert models.tier(big, "balanced") is big, "the deployment's tier"
    assert models.tier(models.get("claude-small"), "balanced").id == "claude-big"
    assert models.tier(big, "light").id == "claude-small", "the catalog's where the deployment names none"
    assert models.tier(strong, "balanced") is strong and models.tier(strong, "light") is strong, "OpenRouter's tiers are the parent's"

    elsewhere = registry(listing, agent_model_balanced="beta/other", agent_model_light="inherit")
    assert elsewhere.tier(big, "balanced") is big, "never another provider's model"
    assert elsewhere.tier(big, "light").id == "claude-big"
    unreachable = registry(listing, agent_model_light="claude-gone")
    assert unreachable.tier(unreachable.get("claude-small"), "light").id == "claude-small", "nor one not on offer"
    with pytest.raises(ValueError):
        models.tier(big, "heavy")
    assert models.provider("openrouter")["base_url"] == "https://openrouter.example.test/api/v1"


def test_the_list_is_read_by_one_thread_at_a_time_and_a_reader_with_a_copy_never_waits_on_it():
    listing = Listing()
    reading, release = threading.Event(), threading.Event()
    blocked = Listing()

    def slow(url: str) -> Any:
        reading.set()
        assert release.wait(10)
        return blocked(url)

    models = Models({"agent": AGENT}, config(), fetch=slow, clock=listing.clock)
    found: list[list[str]] = []
    first = [threading.Thread(target=lambda: found.append(ids(models.available()))) for _ in range(4)]
    for thread in first:
        thread.start()
    assert reading.wait(10)
    release.set()
    for thread in first:
        thread.join(10)
    assert len(blocked.reads) == 1, "readers without a copy wait for the one read under way rather than start their own"
    assert len(found) == 4 and all(len(offered) == 6 for offered in found), "and each sees the whole list"

    listing.now += LIST_SECONDS + 1
    reading.clear()
    release.clear()
    refresh = threading.Thread(target=models.available)
    refresh.start()
    assert reading.wait(10)
    assert len(models.available()) == 6, "a reader with a copy takes it while another thread reads the list again"
    release.set()
    refresh.join(10)
    assert len(blocked.reads) == 2


def test_the_catalog_names_only_loops_providers_and_capabilities_there_are():
    listing = Listing()
    for broken in (
        {**AGENT, "loops": AGENT["loops"][:1]},
        {**AGENT, "models": [*AGENT["models"], {"id": "x/y", "provider": "elsewhere"}]},
        {**AGENT, "models": [{**AGENT["models"][0], "can": ["tools", "telepathy"]}]},
    ):
        with pytest.raises(ValueError):
            registry(listing, agent=broken)


def test_the_catalogs_own_models_are_claudes_priced_and_a_few_of_openrouters_featured():
    models = Models(CATALOG.data, config(openrouter_key=""))
    claude = models.available()
    assert [model.provider for model in claude] == ["anthropic"] * len(claude) and len(claude) >= 4
    assert models.default().id == CATALOG.data["agent"]["default_model"]
    assert all(model.price.input > 0 and model.price.output > model.price.input and model.price.cache_read < model.price.input for model in claude)
    assert models.tier(models.default(), "light").price.input < models.default().price.input

    featured = [entry["id"] for entry in CATALOG.data["agent"]["models"] if entry["provider"] == "openrouter"]
    assert 6 <= len(featured) <= 8 and len({model_id.split("/")[0] for model_id in featured}) == len(featured), "one each of several companies"
    assert not any(model_id.endswith(":batch") or model_id.startswith("anthropic/") for model_id in featured)
    loops = [setting for setting in CATALOG.data["settings"] if setting["id"] == "agent_loop"]
    assert [option["value"] for option in loops[0]["options"]] == [loop["value"] for loop in CATALOG.data["agent"]["loops"]]


def test_a_listed_name_that_repeats_its_maker_shows_it_once_and_one_that_does_not_keeps_it():
    assert named_once("DeepSeek: DeepSeek V4.1 Flash") == "DeepSeek V4.1 Flash"
    assert named_once("OpenAI: GPT-6.2 Astra") == "OpenAI: GPT-6.2 Astra", "the maker is said nowhere else"
    assert (named_once("Plain"), named_once(None)) == ("Plain", "")


def test_the_plans_provider_and_its_id_prefix_are_one_name_in_each_module_that_says_it():
    assert CHATGPT == chatgpt_plan.NAME == provider_chatgpt.NAME
    assert PLAN_PREFIX == provider_chatgpt.PREFIX == f"{CHATGPT}:"
    assert planned_id("chatgpt:gpt-5.5") and not planned_id("openai/gpt-5.5") and not planned_id("claude-big")


def test_a_plans_model_costs_nothing_runs_only_on_moodys_loop_and_reads_pictures_unless_its_list_says_not():
    told = planned(Listed(slug="gpt-5.5", label="GPT-5.5", context=400_000, images=True, efforts=("high", "low")))
    assert told.id == "chatgpt:gpt-5.5" and told.provider == CHATGPT and told.label == "GPT-5.5"
    assert told.price == Price(0.0, 0.0) and told.loops == frozenset({MOODY})
    assert told.context == 400_000 and told.efforts == ("high", "low") and "images" in told.can and "tools" in told.can
    assert not told.featured

    silent = planned(Listed(slug="gpt-5.5-mini", label="", context=0, images=None, efforts=()))
    assert silent.label == "gpt-5.5-mini" and silent.context == DEFAULT_CONTEXT and silent.efforts == PLAN_EFFORTS
    assert "images" in silent.can, "a list that does not say takes pictures"
    assert "images" not in planned(Listed(slug="text", label="Text", context=0, images=False, efforts=())).can


def test_the_registry_never_answers_for_a_plans_model_nor_reads_the_list_to_look_for_one():
    listing = Listing()
    models = registry(listing)
    assert models.get("chatgpt:gpt-5.5") is None
    assert listing.reads == []


def test_a_subagent_of_a_plans_model_runs_on_that_model():
    models = Models(CATALOG.data, config(openrouter_key=""))
    plan = planned(Listed(slug="gpt-5.5", label="GPT-5.5", context=0, images=None, efforts=()))
    assert models.tier(plan, "balanced") is plan and models.tier(plan, "light") is plan
    assert models.provider(CHATGPT)["token_url"].startswith("https://auth.openai.com/")


def claude(model_id: str, **changes: Any) -> dict[str, Any]:
    """One model of Anthropic's list as its API reference writes it, with `changes` over it."""
    yes = {"supported": True}
    listed: dict[str, Any] = {
        "type": "model",
        "id": model_id,
        "display_name": "Whatever the list calls it",
        "lifecycle": "active",
        "max_input_tokens": 1_000_000,
        "max_tokens": 128_000,
        "capabilities": {
            "image_input": yes,
            "code_execution": yes,
            "server_tools": {"web_search": yes, "code_execution": yes},
            "context_management": {"supported": True, "compact_20260112": yes},
            "effort": {"supported": True, "low": yes, "medium": yes, "high": yes, "max": yes, "xhigh": None},
            "thinking": {"supported": True, "types": {"adaptive": yes, "enabled": {"supported": False}}},
        },
    }
    return {**listed, **changes}


def stated(**changes: Any) -> dict[str, Any]:
    """The prices OpenRouter states of a Claude model, per token."""
    pricing = {
        "prompt": "0.000004", "completion": "0.00002", "input_cache_read": "0.0000002",
        "input_cache_write": "0.000005", "input_cache_write_1h": "0.000008",
    }
    return {**pricing, **changes}


# The catalog's agent section with one curated model of each of two families, as its ids are written
FAMILIES: dict[str, Any] = {
    **AGENT,
    "default_model": "claude-opus-5-6",
    "providers": [
        {"id": "anthropic", "label": "Anthropic", "tiers": {"balanced": "claude-sonnet-5-6", "light": "claude-sonnet-5-6"}},
        AGENT["providers"][1],
    ],
    "models": [
        {**AGENT["models"][0], "id": "claude-opus-5-6", "label": "Claude Opus 5.6"},
        {**AGENT["models"][1], "id": "claude-sonnet-5-6", "label": "Claude Sonnet 5.6"},
    ],
}


class Claude(Listing):
    """Anthropic's list as the registry reads it, on the same clock as OpenRouter's, which prices what it holds."""

    def __init__(self, *entries: dict[str, Any], prices: dict[str, Any] | None = None) -> None:
        self.entries = [claude("claude-opus-5-6"), *entries]
        priced = {model["id"]: stated() for model in entries if isinstance(model.get("id"), str)} if prices is None else prices
        super().__init__(listing_body(*[entry(priced_as(model_id), pricing=price) for model_id, price in priced.items()]))
        self.asked: list[str] = []
        self.refusing: Exception | None = None

    def listed(self, key: str) -> Any:
        self.asked.append(key)
        if self.refusing is not None:
            raise self.refusing
        return {"data": copy.deepcopy(self.entries), "has_more": False}

    def registry(self, **changes: Any) -> Models:
        values = {"openrouter_key": "", "agent_model": "claude-opus-5-6", "agent_model_light": "", **changes}
        return Models({"agent": FAMILIES}, config(**values), fetch=self, clock=self.clock, fetch_claude=self.listed)


# A model newer than any the catalog holds, and what a turn of 100,000 tokens read, 200,000 read from the cache,
# 50,000 written to it for an hour, and 20 written out costs at its price
NEWER = "claude-opus-5-9"
NEWER_USD = (100_000 * 6 + 200_000 * 0.3 + 50_000 * 12 + 20 * 30) / 1_000_000


def with_a_newer_claude(catalog: dict[str, Any], settings: Config) -> Models:
    """The registry over a catalog, with `NEWER` on both lists."""
    price = stated(
        prompt="0.000006", completion="0.00003", input_cache_read="0.0000003",
        input_cache_write_1h="0.000012", input_cache_write="0.0000075",
    )
    listing = Claude(claude(NEWER), prices={NEWER: price})
    return Models(catalog, settings, fetch=listing, clock=listing.clock, fetch_claude=listing.listed)


def test_a_newer_claude_model_on_both_lists_is_offered_beside_the_catalogs_at_the_price_stated():
    listing = Claude(claude("claude-opus-5-7"), claude("claude-opus-6"))
    models = listing.registry()

    assert ids(models.available()) == ["claude-opus-6", "claude-opus-5-7", "claude-opus-5-6", "claude-sonnet-5-6"]
    newer = models.get("claude-opus-5-7")
    assert newer.price == Price(4, 20, 0.2, 8, 5), "an hour's write is what the Moody loop's requests make"
    assert (newer.label, newer.discovered, newer.featured, newer.filters) == ("Claude Opus 5.7", True, True, True)
    assert newer.loops == {CLAUDE_SDK, MOODY} and newer.efforts == ("max", "high", "medium", "low")
    assert newer.can == {"tools", "parallel_tools", "images", "thinking", "caching", "search", "fetch", "compaction"}
    assert models.default().id == "claude-opus-5-6", "the default never moves to a newer model by itself"
    assert listing.asked == ["sk-ant-test"] and len(listing.reads) == 1


@pytest.mark.parametrize(
    "newer, price",
    [
        (claude("claude-opus-5-7"), None),
        (claude("claude-opus-5-7"), stated(input_cache_write_1h=None)),
        (claude("claude-opus-5-7"), stated(completion="0")),
        (claude("claude-opus-5-7"), stated(prompt="-1")),
        (claude("claude-opus-5-7"), stated(prompt="0.01")),
        (claude("claude-opus-5-7"), stated(prompt="NaN")),
        (claude("claude-opus-5-7"), stated(overrides=[{"min_prompt_tokens": 100_000, "prompt": "0.00001"}])),
        (claude("claude-opus-5-7-20261201"), stated()),
        (claude("claude-opus-5-7-fast"), stated()),
        (claude("claude-mythos-6"), stated()),
        (claude("claude-haiku-6"), stated()),
        (claude("claude-opus-5-5"), stated()),
        (claude("claude-opus-5-7", lifecycle="deprecated"), stated()),
        (claude("claude-opus-5-7", capabilities=None), stated()),
        (claude("claude-opus-5-7", max_tokens="128000"), stated()),
        (claude("claude-opus-5-7", max_input_tokens=10**12), stated()),
        (claude("claude-opus-5-7", capabilities={"image_input": {"supported": True}}), stated()),
    ],
    ids=[
        "no price", "no hour's write price", "free output", "negative price", "price past the bound", "not a number",
        "price by length", "dated", "suffixed", "another family", "no curated model of its family", "older",
        "deprecated", "no capabilities", "size as text", "size past the bound", "no adaptive thinking",
    ],
)
def test_a_model_is_not_offered_without_a_whole_price_or_where_its_entry_is_odd_or_old(newer, price):
    listing = Claude(newer, prices={} if price is None else {newer["id"]: price})
    models = listing.registry()

    assert ids(models.available()) == ["claude-opus-5-6", "claude-sonnet-5-6"]
    assert models.get(newer["id"]) is None


def test_a_read_that_fails_keeps_the_last_copy_and_never_says_the_key(capsys):
    listing = Claude(claude("claude-opus-5-7"))
    listing.refusing = ValueError("illegal header value b'sk-ant-test'")
    models = listing.registry()
    assert ids(models.available()) == ["claude-opus-5-6", "claude-sonnet-5-6"], "nothing before a good read"

    listing.refusing, listing.now = None, listing.now + RETRY_SECONDS
    assert models.get("claude-opus-5-7") is not None
    listing.refusing, listing.now = ValueError("sk-ant-test"), listing.now + LIST_SECONDS
    assert models.get("claude-opus-5-7") is not None and len(listing.asked) == 3
    said = capsys.readouterr().out
    assert said.count("Anthropic's list") == 2 and "sk-ant" not in said


def test_anthropics_list_is_read_only_with_its_key_and_prices_only_where_something_is_newer():
    listing = Claude(claude("claude-opus-5-7"))
    assert ids(listing.registry(anthropic_key="").available()) == []
    assert not listing.asked and not listing.reads

    nothing_newer = Claude()
    models = nothing_newer.registry()
    assert models.default().id == "claude-opus-5-6" and not nothing_newer.asked, "the default reads no list"
    models.available()
    assert nothing_newer.asked and not nothing_newer.reads


def test_the_operators_choice_outranks_the_environment_and_falls_through_when_it_is_gone():
    listing = Claude(claude("claude-opus-5-7"))
    models = listing.registry(agent_model="claude-sonnet-5-6")
    chosen: dict[str, str] = {}
    models.choices = lambda: chosen
    assert models.default().id == "claude-sonnet-5-6" and models.tier_id("balanced") == "claude-sonnet-5-6"

    chosen.update(default="claude-opus-5-7", balanced="claude-opus-5-6")
    assert models.default().id == "claude-opus-5-7" and models.default(chosen=False).id == "claude-sonnet-5-6"
    assert models.tier(models.default(), "balanced").id == "claude-opus-5-6"
    assert models.tier(models.default(), "light").id == "claude-sonnet-5-6", "the light tier is not the operator's"

    listing.entries, listing.now = [claude("claude-opus-5-6")], listing.now + LIST_SECONDS
    assert models.default().id == "claude-sonnet-5-6", "gone from Anthropic's list"
    assert models.seen("claude-opus-5-7").price.output == 20, "a turn still on it is still priced"


def test_anthropics_list_is_asked_at_its_own_address_with_the_key_in_a_header(monkeypatch):
    asked: list[tuple[str, dict[str, Any]]] = []

    def get(url: str, **options: Any) -> httpx.Response:
        asked.append((url, options))
        return httpx.Response(200, json={"data": []}, request=httpx.Request("GET", url))

    monkeypatch.setattr(httpx, "get", get)
    assert fetch_anthropic("sk-ant-secret") == {"data": []}
    ((url, options),) = asked
    assert url == ANTHROPIC_MODELS_URL == "https://api.anthropic.com/v1/models"
    assert options["headers"] == {"x-api-key": "sk-ant-secret", "anthropic-version": "2023-06-01"}
    assert options["params"] == {"limit": 1000}
