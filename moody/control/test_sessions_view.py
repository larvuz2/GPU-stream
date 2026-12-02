# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""How the page reads a session: its log from the end first, and which sessions need the person.

The database keeps a project's `attention` with a trigger on its log
(`20261205000000_attention.sql`); `AttentiveStore` does what that trigger does,
so these tests read the column as the control plane would.
"""

from __future__ import annotations

from typing import Any

import pytest
from fastapi.testclient import TestClient

from api import create_app
from service import EVENTS_PAGE, EVENTS_TAIL, Sessions
from test_api import CATALOG, FakeLauncher, FakeStore, InlineJobs, auth, config, new_project


class AttentiveStore(FakeStore):
    """The fake database, with the trigger that keeps a project's `attention` as its log is written."""

    def insert(self, table: str, row: dict[str, Any]) -> dict[str, Any]:
        stored = super().insert(table, row)
        if table == "project_events":
            project, kind = self.tables["projects"][stored["project_id"]], stored["kind"]
            if kind in ("ask", "approval") or (kind == "ui" and stored["data"].get("waits") is True):
                project["attention"] = "input"
            elif kind in ("user_message", "approval_result"):
                project["attention"] = None
            elif kind == "turn_end":
                waits = any(
                    row["turn_id"] == stored["turn_id"] and (row["kind"] == "ask" or (row["kind"] == "ui" and row["data"].get("waits") is True))
                    for row in self.tables["project_events"].values()
                )
                if not waits:
                    project["attention"] = "done"
        return stored


@pytest.fixture
def world() -> tuple[TestClient, Sessions, AttentiveStore]:
    store, launcher, jobs = AttentiveStore(), FakeLauncher(), InlineJobs()
    sessions = Sessions(config(), CATALOG, store, launcher, jobs)
    jobs.sessions = sessions
    with TestClient(create_app(sessions, sessions.config, CATALOG)) as client:
        yield client, sessions, store


def turn(sessions: Sessions, project_id: str, number: int, steps: int) -> None:
    """Write one turn of the agent's: the message that opens it, `steps` lines of its work, and its end."""
    sessions.add_event(project_id, f"turn-{number}", "user_message", {"text": f"Step {number}"})
    for step in range(steps):
        sessions.add_event(project_id, f"turn-{number}", "text", {"text": f"Line {step}"})
    sessions.add_event(project_id, f"turn-{number}", "turn_end", {})


def read(client: TestClient, project_id: str, token: str = "alice-token", **params: Any) -> dict[str, Any]:
    response = client.get(f"/v1/projects/{project_id}/events", headers=auth(token), params=params)
    assert response.status_code == 200, response.text
    return response.json()


def project_of(client: TestClient, project_id: str) -> dict[str, Any]:
    (found,) = [p for p in client.get("/v1/projects", headers=auth("alice-token")).json()["projects"] if p["id"] == project_id]
    return found


def test_a_project_opens_on_the_end_of_its_log_from_where_its_oldest_turn_there_started(world) -> None:
    client, sessions, _ = world
    film = new_project(client)
    for number in range(4):
        turn(sessions, film["id"], number, 150)
    everything = read(client, film["id"])["events"] + read(client, film["id"], after=EVENTS_PAGE)["events"]
    end = read(client, film["id"], tail=True)
    shown = end["events"]
    assert len(shown) > EVENTS_TAIL
    assert shown[0]["kind"] == "user_message" and shown[0]["turn_id"] == shown[-EVENTS_TAIL]["turn_id"]
    assert shown == everything[-len(shown):]
    assert end["running"] is False


def test_a_turn_longer_than_a_page_opens_on_its_newest_page_and_fills_in_its_start(world) -> None:
    client, sessions, _ = world
    film = new_project(client)
    turn(sessions, film["id"], 0, EVENTS_PAGE + 200)
    shown = read(client, film["id"], tail=True)["events"]
    assert len(shown) == EVENTS_PAGE and shown[-1]["kind"] == "turn_end", "one page at most, however long the turn"
    earlier = read(client, film["id"], before=shown[0]["id"])["events"]
    assert earlier[0]["kind"] == "user_message" and earlier[-1]["id"] < shown[0]["id"]


def test_the_pages_before_the_end_fill_in_the_log_back_to_its_start(world) -> None:
    client, sessions, _ = world
    film = new_project(client)
    for number in range(6):
        turn(sessions, film["id"], number, 150)
    held = read(client, film["id"], tail=True)["events"]
    while True:
        page = read(client, film["id"], before=held[0]["id"])["events"]
        if not page:
            break
        assert len(page) <= EVENTS_PAGE and page[-1]["id"] < held[0]["id"]
        held = page + held
    ids = [event["id"] for event in held]
    assert ids == sorted(ids) and len(ids) == 6 * 152
    assert held[0]["data"] == {"text": "Step 0"}


def test_a_short_log_is_read_whole_from_its_end_and_an_empty_one_is_empty(world) -> None:
    client, sessions, _ = world
    film = new_project(client)
    assert read(client, film["id"], tail=True)["events"] == []
    turn(sessions, film["id"], 0, 3)
    assert [event["kind"] for event in read(client, film["id"], tail=True)["events"]] == ["user_message", "text", "text", "text", "turn_end"]


def test_another_account_cannot_read_a_project_from_its_end_or_mark_it_seen(world) -> None:
    client, _, _ = world
    film = new_project(client)
    assert client.get(f"/v1/projects/{film['id']}/events", headers=auth("bob-token"), params={"tail": True}).status_code == 404
    assert client.post(f"/v1/projects/{film['id']}/seen", headers=auth("bob-token")).status_code == 404


def test_a_session_waits_on_the_person_until_they_answer_or_look_at_it(world) -> None:
    client, sessions, _ = world
    film = new_project(client)
    assert project_of(client, film["id"])["attention"] is None
    sessions.add_event(film["id"], "t1", "user_message", {"text": "Make the opening"})
    sessions.add_event(film["id"], "t1", "ask", {"question": "Day or night?", "options": ["Day", "Night"]})
    sessions.add_event(film["id"], "t1", "turn_end", {})
    assert project_of(client, film["id"])["attention"] == "input"
    sessions.add_event(film["id"], "t2", "user_message", {"text": "Night"})
    assert project_of(client, film["id"])["attention"] is None
    sessions.add_event(film["id"], "t2", "approval", {"approval_id": "ap-1", "tool": "engine_start"})
    assert project_of(client, film["id"])["attention"] == "input"
    sessions.add_event(film["id"], "t2", "approval_result", {"approval_id": "ap-1", "decision": "once"})
    sessions.add_event(film["id"], "t2", "turn_end", {})
    assert project_of(client, film["id"])["attention"] == "done"


def test_an_approval_left_open_when_its_turn_ends_no_longer_asks_for_the_person(world) -> None:
    client, sessions, _ = world
    film = new_project(client)
    sessions.add_event(film["id"], "t1", "user_message", {"text": "Start the engine"})
    sessions.add_event(film["id"], "t1", "approval", {"approval_id": "ap-1", "tool": "engine_start"})
    assert project_of(client, film["id"])["attention"] == "input"
    sessions.add_event(film["id"], "t1", "turn_end", {})
    assert project_of(client, film["id"])["attention"] == "done", "stopped while it waited: nothing is asked any more"


def test_only_a_card_that_waits_asks_for_the_person(world) -> None:
    client, sessions, _ = world
    film = new_project(client)
    sessions.add_event(film["id"], "t1", "ui", {"ui_id": "c1", "title": "Palette", "waits": False})
    assert project_of(client, film["id"])["attention"] is None
    sessions.add_event(film["id"], "t1", "ui", {"ui_id": "c2", "title": "Pick a look", "waits": True})
    sessions.add_event(film["id"], "t1", "turn_end", {})
    assert project_of(client, film["id"])["attention"] == "input"


def test_looking_at_a_session_clears_it_and_keeps_its_place_in_the_list(world) -> None:
    client, sessions, _ = world
    film = new_project(client)
    later = new_project(client, name="Later")
    turn(sessions, film["id"], 0, 1)
    before = project_of(client, film["id"])
    assert before["attention"] == "done"
    response = client.post(f"/v1/projects/{film['id']}/seen", headers=auth("alice-token"))
    assert response.status_code == 200 and response.json()["project"]["attention"] is None
    after = project_of(client, film["id"])
    assert after["attention"] is None and after["updated_at"] == before["updated_at"]
    assert [p["id"] for p in client.get("/v1/projects", headers=auth("alice-token")).json()["projects"]][:2] == [later["id"], film["id"]]
