# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Epic's license for Unreal Engine (`Sessions.unreal_license`): what an account agrees to, and what waits on it.

A person uses the hosted engine under Moody's own Terms, so Unreal starts
without the license; what waits on it is a game with Epic's engine code
leaving Moody: a publish to the web and the link that shares it. The accounts
here have not agreed as they are made (`FakeStore.unreal_agreed` off), and are
exempt from the plan (`FakeStore.plan_free`, as every test account is), so the
gate they meet is the license's alone, which no plan exemption opens. What the
agent is told is read from the tool results the scripted model is sent, and
what the page is shown from the project's log. A new version of Epic's text is
stood in for by moving the current version (`UNREAL_LICENSE_VERSION`), which
leaves every earlier acceptance behind.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import service
from service import UNREAL_LICENSE_CALL, UNREAL_LICENSE_NEEDED, UNREAL_LICENSE_URL, UNREAL_LICENSE_VERSION
from test_api import (
    ALICE, auth, events, message, new_project, reply, running_unreal, say, studio, tool_results, turn_state, unreal_for_everyone, use,
)

# The backends a test runs on, which pytest finds by name in this module
__all__ = ["studio", "unreal_for_everyone"]


def agree(studio: SimpleNamespace, version: str = UNREAL_LICENSE_VERSION) -> Any:
    return studio.client.post("/v1/me/licenses/unreal", headers=auth("alice-token"), json={"version": version})


def license_of(studio: SimpleNamespace) -> dict[str, Any]:
    return studio.client.get("/v1/me", headers=auth("alice-token")).json()["unreal_license"]


def acceptances(studio: SimpleNamespace) -> list[dict[str, Any]]:
    return list(studio.store.tables["license_acceptances"].values())


def limits_shown(studio: SimpleNamespace, project_id: str) -> list[str]:
    """The limits the page was shown in a project's log, in order."""
    return [e["data"]["limit"] for e in events(studio.client, project_id)["events"] if e["kind"] == "error" and "limit" in e["data"]]


def unagreed_unreal(studio: SimpleNamespace) -> tuple[dict[str, Any], str]:
    """An account that has not agreed to Epic's license, with an Unreal project whose engine runs: the project, its Sandbox."""
    studio.store.unreal_agreed = False
    game, engine, sandbox = running_unreal(studio)
    assert engine["app"] == "unreal" and acceptances(studio) == []
    return game, sandbox


def publishes(studio: SimpleNamespace) -> list[str]:
    return [command for _, command in studio.launcher.commands if "web-publish" in command]


def test_unreal_starts_without_epics_license_and_me_says_it_is_not_agreed_yet(studio, unreal_for_everyone):
    client = studio.client
    studio.store.unreal_agreed = False
    game = new_project(client, name="Ember Ridge", discipline="games", format="Unreal Engine game")
    assert license_of(studio) == {"version": UNREAL_LICENSE_VERSION, "url": UNREAL_LICENSE_URL, "accepted": False}
    for path in (f"/v1/projects/{game['id']}/engines", "/v1/sessions"):
        started = client.post(path, headers=auth("alice-token"), json={"app": "unreal", "tier": "t4"})
        assert started.status_code == 200, started.text
    assert len(studio.launcher.started) == 2


def test_publishing_and_sharing_an_unreal_game_wait_on_the_agreement_and_go_through_after_it(studio, unreal_for_everyone):
    client, store = studio.client, studio.store
    game, _ = unagreed_unreal(studio)
    assert store.profiles[ALICE.id]["plan_free"], "an account exempt from the plan meets the gate all the same"
    for path in (f"/v1/projects/{game['id']}/web/publish", f"/v1/projects/{game['id']}/game/share"):
        refused = client.post(path, headers=auth("alice-token"))
        assert refused.status_code == 409 and refused.json()["detail"] == UNREAL_LICENSE_NEEDED, refused.text
    project = store.tables["projects"][game["id"]]
    assert publishes(studio) == [] and project["web_build"] is None and project["game_share"] is None, "nothing was built or shared"

    agreed = agree(studio)
    assert agreed.status_code == 200 and agreed.json() == {"version": UNREAL_LICENSE_VERSION, "url": UNREAL_LICENSE_URL, "accepted": True}
    assert license_of(studio)["accepted"] is True
    assert client.post(f"/v1/projects/{game['id']}/web/publish", headers=auth("alice-token")).status_code == 202
    assert len(publishes(studio)) == 1
    assert client.post(f"/v1/projects/{game['id']}/game/share", headers=auth("alice-token")).status_code == 200


def test_an_acceptance_of_another_version_is_refused_and_recorded_nowhere_and_agreeing_again_is_harmless(studio):
    studio.store.unreal_agreed = False
    for stale in ("2025-01-01", "", "latest"):
        refused = agree(studio, stale)
        assert refused.status_code == 409 and acceptances(studio) == [] and license_of(studio)["accepted"] is False
    assert agree(studio).status_code == 200 and agree(studio).json()["accepted"] is True
    (kept,) = acceptances(studio)
    assert (kept["user_id"], kept["license"], kept["version"]) == (ALICE.id, "unreal", UNREAL_LICENSE_VERSION), "one row, the first"


def test_a_new_version_of_epics_license_is_agreed_to_again_before_the_next_publish(studio, unreal_for_everyone, monkeypatch):
    game, _, _ = running_unreal(studio)
    monkeypatch.setattr(service, "UNREAL_LICENSE_VERSION", "2027-06-01")
    assert license_of(studio) == {"version": "2027-06-01", "url": UNREAL_LICENSE_URL, "accepted": False}
    assert studio.client.post(f"/v1/projects/{game['id']}/web/publish", headers=auth("alice-token")).status_code == 409
    assert publishes(studio) == []


def test_the_in_browser_game_is_shared_without_epics_license(studio):
    studio.store.unreal_agreed = False
    three = new_project(studio.client, discipline="games", format="Three.js game")
    assert studio.client.post(f"/v1/projects/{three['id']}/game/share", headers=auth("alice-token")).status_code == 200


def test_the_agent_is_told_a_publish_waits_on_the_person_and_builds_nothing(studio, unreal_for_everyone):
    client, model = studio.client, studio.model
    game, _ = unagreed_unreal(studio)
    published = use("unreal_publish")
    model.script(reply(published), reply(say("Publishing waits on you agreeing to Epic's license.")))
    assert message(client, game["id"], "Put it on the web").status_code == 202
    assert tool_results(model.requests[1])[published["id"]]["content"] == UNREAL_LICENSE_CALL
    assert publishes(studio) == [], "nothing was built on the machine"
    assert limits_shown(studio, game["id"]) == ["unreal_license"], "the page is shown the license once a turn"
    assert "Epic's license: not agreed yet" in turn_state(model.requests[0])
    for said in ("Only they can agree; you cannot.", "Say so once, in one plain sentence", "Make no more calls that"):
        assert said in UNREAL_LICENSE_CALL, said

    agree(studio)
    model.script(reply(say("Ready when you are.")))
    assert message(client, game["id"], "Thanks").status_code == 202
    assert "Epic's license" not in turn_state(model.requests[2]), "an agreed license needs no line"


def test_no_tool_of_the_agent_agrees_to_epics_license():
    from agent import SPECS

    assert not [name for name in SPECS if "license" in name or "eula" in name]


def test_the_turn_end_sync_publishes_nothing_for_an_account_whose_agreement_is_not_current(studio, unreal_for_everyone, monkeypatch):
    game, _, _ = running_unreal(studio)
    project = studio.store.tables["projects"][game["id"]]
    project.update(game_share="Ab3_-x9QzRt7LmN2pK8wYv", web_build={"state": "live", "id": "20261206-181500", "started": "x"})
    assert studio.sessions.sync_web(game["id"]) is True, "with the agreement, the sync runs"
    monkeypatch.setattr(service, "UNREAL_LICENSE_VERSION", "2027-06-01")
    assert studio.sessions.sync_web(game["id"]) is False


def test_one_accounts_agreement_is_not_anothers(studio):
    studio.store.unreal_agreed = False
    agree(studio)
    assert studio.client.get("/v1/me", headers=auth("bob-token")).json()["unreal_license"]["accepted"] is False
