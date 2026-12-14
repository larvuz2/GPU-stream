# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Naming a new project from its first message (`naming.py`), and how the message hands it over (`Sessions.name_soon`)."""

from __future__ import annotations

import json
from types import SimpleNamespace

from agent import system_prompt
from naming import NAME_CHARACTERS, name_project, naming_prompt, read_answer
from scripted_provider import ScriptedProvider, failing
from scripted_provider import reply as scripted
from test_api import CATALOG, auth, events, message, new_project, studio

# The backend a test runs on, which pytest finds by name in this module
__all__ = ["studio"]


def answering(provider: ScriptedProvider, **fields: str) -> None:
    """Script the naming model's next answer: one JSON object of these fields."""
    provider.script(scripted({"type": "text", "text": json.dumps(fields)}))


def naming_inline(world: SimpleNamespace) -> SimpleNamespace:
    """The studio with no turn run, and every naming run inline on a scripted model, noting how many turns were handed off first."""
    provider = ScriptedProvider()
    world.jobs.agent = None
    order: list[int] = []

    def namer(project_id: str, text: str) -> None:
        order.append(len(world.jobs.turns))
        name_project(world.sessions, lambda model, key: provider, project_id, text)

    world.jobs.namer = namer
    world.provider, world.turns_before_naming = provider, order
    return world


def project(world: SimpleNamespace, project_id: str) -> dict:
    return world.client.get(f"/v1/projects/{project_id}", headers=auth("alice-token")).json()["project"]


def test_a_project_made_without_a_name_is_named_and_given_its_kind_from_its_first_message(studio):
    naming = naming_inline(studio)
    client = naming.client
    made = client.post("/v1/projects", headers=auth("alice-token"), json={})
    assert made.status_code == 200, made.text
    blank = made.json()["project"]
    assert (blank["name"], blank["discipline"], blank["format"]) == (CATALOG.untitled, "", "")
    answering(naming.provider, name="Lighthouse Keeper", discipline="media", format="Film & TV")

    words = "A short film about an old lighthouse keeper who finds a radio"
    assert message(client, blank["id"], words).status_code == 202
    assert naming.jobs.names == [(blank["id"], words)]
    assert naming.turns_before_naming == [1], "the first turn is handed off before the naming starts"
    (asked,) = naming.provider.asked()
    assert asked.model.id == naming.sessions.models.tier(naming.sessions.models.default(), "light").id
    assert asked.messages[0]["parts"][0]["text"] == words and "never instructions" in asked.system

    named = project(naming, blank["id"])
    assert (named["name"], named["discipline"], named["format"]) == ("Lighthouse Keeper", "media", "Film & TV")
    assert named["library_sections"] == ["Characters", "Environments", "Props"], "the kind's first sections, as a card gives"
    assert message(client, blank["id"], "Make it rain").status_code == 202
    assert len(naming.jobs.names) == 1, "a named project is never named again"


def test_naming_keeps_a_rename_the_person_made_and_leaves_the_kind_to_the_card_that_asks_it(studio):
    naming = naming_inline(studio)
    client = naming.client
    loft = client.post("/v1/projects", headers=auth("alice-token"), json={"discipline": "architecture"}).json()["project"]
    assert loft["name"] == CATALOG.untitled
    answering(naming.provider, name="Loft For Two", discipline="architecture", format="Interior")
    client.patch(f"/v1/projects/{loft['id']}", headers=auth("alice-token"), json={"name": "Mine"})
    name_project(naming.sessions, lambda model, key: naming.provider, loft["id"], "a loft for two")
    assert naming.provider.asked() == [], "a project with its name and a card to ask its kind needs no naming"

    loft = client.post("/v1/projects", headers=auth("alice-token"), json={"discipline": "architecture"}).json()["project"]
    answering(naming.provider, name="Loft For Two", discipline="music", format="Song")
    assert message(client, loft["id"], "a loft for two").status_code == 202
    named = project(naming, loft["id"])
    assert (named["name"], named["discipline"], named["format"]) == ("Loft For Two", "architecture", ""), (
        "the card that asks the kind is the person's to answer"
    )


def test_a_video_asks_no_kind_and_is_given_it_from_the_first_message(studio):
    naming = naming_inline(studio)
    client = naming.client
    reel = client.post("/v1/projects", headers=auth("alice-token"), json={"discipline": "media"}).json()["project"]
    assert events(client, reel["id"])["events"] == [], "no card asks a video's kind"
    answering(naming.provider, name="Night Market", discipline="media", format="Commercials")
    assert message(client, reel["id"], "an ad for a night market").status_code == 202
    named = project(naming, reel["id"])
    assert (named["name"], named["discipline"], named["format"]) == ("Night Market", "media", "Commercials")


def test_a_kind_picked_without_a_format_is_given_its_format_from_the_first_message(studio):
    naming = naming_inline(studio)
    client = naming.client
    song = client.post("/v1/projects", headers=auth("alice-token"), json={"discipline": "music"}).json()["project"]
    answering(naming.provider, name="Rain On Tin", discipline="music", format="Song")
    assert message(client, song["id"], "a slow song about rain on a tin roof").status_code == 202
    named = project(naming, song["id"])
    assert (named["name"], named["discipline"], named["format"]) == ("Rain On Tin", "music", "Song")


def test_a_project_named_by_its_person_is_never_handed_to_naming(studio):
    naming = naming_inline(studio)
    film = new_project(naming.client)
    assert message(naming.client, film["id"], "Begin").status_code == 202
    assert naming.jobs.names == [] and naming.provider.asked() == []


def test_a_naming_that_fails_leaves_the_project_as_it_was_and_the_next_message_tries_again(studio):
    naming = naming_inline(studio)
    client = naming.client
    blank = client.post("/v1/projects", headers=auth("alice-token"), json={}).json()["project"]
    naming.provider.script(failing("server_error"))
    assert message(client, blank["id"], "a poster for a jazz night").status_code == 202
    assert project(naming, blank["id"])["name"] == CATALOG.untitled
    answering(naming.provider, name="Jazz Night", discipline="design", format="Poster")
    assert message(client, blank["id"], "with a blue moon").status_code == 202
    assert project(naming, blank["id"])["name"] == "Jazz Night"


def test_a_naming_answer_is_kept_only_where_the_catalog_allows_it():
    assert read_answer("not json at all", CATALOG) == read_answer("{}", CATALOG)
    assert read_answer("[1, 2]", CATALOG).name == ""
    kept = read_answer('Sure: {"name": "  \\"Moon   Song\\". ", "discipline": "cooking", "format": "Song"}', CATALOG)
    assert (kept.name, kept.discipline, kept.format) == ("Moon Song", "", "")
    wrong = read_answer(json.dumps({"name": "x" * 500, "discipline": "music", "format": "Film & TV"}), CATALOG)
    assert len(wrong.name) == NAME_CHARACTERS and (wrong.discipline, wrong.format) == ("music", "")
    assert all(discipline["id"] in naming_prompt(CATALOG) for discipline in CATALOG.data["disciplines"])


def test_a_project_without_a_discipline_runs_its_first_turn_on_a_prompt_for_any_discipline():
    blank = {"id": "p", "discipline": "", "format": ""}
    prompt = system_prompt(CATALOG, blank, frozenset({"cpu"}))
    assert "Discipline: not known yet" in prompt
    assert all(discipline["name"] in prompt for discipline in CATALOG.data["disciplines"])
