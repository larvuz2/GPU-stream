# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""An account's secrets: the routes that keep them, and the agent using them in commands and requests by name.

The backend is `test_api.py`'s; the one stand-in of this file is the web a
`http_request` reaches (`FakeWeb`), a transport that answers every request
with what it was sent, so what is checked is what actually left the control
plane, and a resolver that says which hosts are public.
"""

from __future__ import annotations

import json
import re
import socket
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx
import pytest

import account_secrets
import relay
from github_client import unseal
from launcher import ModalLauncher
from test_api import (
    ALICE, BOB, SECRET, FakeModal, FakeSandboxModule, answering, auth, events, message, new_project, reply, say, studio, tool_results, use,
)

# The backend a test runs on, which pytest finds by name in this module
__all__ = ["studio"]

NOTION = "ntn_" + "q" * 40
HOOK = "hk-" + "z" * 30


class FakeWeb:
    """The public web as `http_request` reaches it: every request kept, and answered with what it carried.

    `answer` replaces the echo with a status, headers, and a body; a host
    named in `private` resolves to a private address.
    """

    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []
        self.answer: tuple[int, dict[str, str], bytes] | None = None
        self.private = {"metadata.internal"}

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.answer is not None:
            status, headers, body = self.answer
            return httpx.Response(status, headers=headers, content=body)
        echoed = {"url": str(request.url), "headers": dict(request.headers), "body": request.content.decode()}
        return httpx.Response(200, json=echoed)

    def resolve(self, host: str, port: int, **_: Any) -> list[tuple[Any, ...]]:
        address = "10.0.0.7" if host in self.private else "93.184.216.34"
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (address, port))]


@pytest.fixture
def web(studio: SimpleNamespace) -> SimpleNamespace:
    """The backend, with `http_request` sending to `FakeWeb`."""
    studio.web = FakeWeb()
    studio.agent.web = account_secrets.Web(httpx.MockTransport(studio.web.handle), studio.web.resolve)
    return studio


def put(studio: SimpleNamespace, name: str, value: Any, token: str = "alice-token") -> httpx.Response:
    return studio.client.put(f"/v1/secrets/{name}", headers=auth(token), json={"value": value})


def listed(studio: SimpleNamespace, token: str = "alice-token") -> list[dict[str, Any]]:
    response = studio.client.get("/v1/secrets", headers=auth(token))
    assert response.status_code == 200, response.text
    return response.json()["secrets"]


def test_a_secret_is_kept_sealed_listed_by_name_alone_replaced_in_place_and_deleted(studio):
    client, store = studio.client, studio.store
    assert listed(studio) == []
    kept = put(studio, "NOTION_TOKEN", NOTION)
    assert kept.status_code == 200 and set(kept.json()["secret"]) == {"name", "updated_at"} and NOTION not in kept.text
    assert put(studio, "DISCORD_HOOK", HOOK).status_code == 200
    assert [one["name"] for one in listed(studio)] == ["DISCORD_HOOK", "NOTION_TOKEN"], "sorted by name"

    (row,) = [row for row in store.tables["account_secrets"].values() if row["name"] == "NOTION_TOKEN"]
    assert row["user_id"] == ALICE.id and NOTION not in json.dumps(row), "the row keeps no clear value"
    assert unseal(SECRET, row["value_encrypted"], account_secrets.PURPOSE) == NOTION
    assert unseal(SECRET, row["value_encrypted"]) is None, "sealed for its own purpose, it opens as no GitHub token"

    before = row["updated_at"]
    assert put(studio, "NOTION_TOKEN", NOTION + "2").status_code == 200
    assert len(store.tables["account_secrets"]) == 2, "a name set again replaces its value"
    assert studio.sessions.secret_values(ALICE.id)["NOTION_TOKEN"] == NOTION + "2"
    assert next(one for one in listed(studio) if one["name"] == "NOTION_TOKEN")["updated_at"] > before

    assert client.delete("/v1/secrets/NOTION_TOKEN", headers=auth("alice-token")).status_code == 204
    assert client.delete("/v1/secrets/NOTION_TOKEN", headers=auth("alice-token")).status_code == 204, "none such is no error"
    assert [one["name"] for one in listed(studio)] == ["DISCORD_HOOK"]
    assert all(NOTION not in str(answer) for answer in (listed(studio), client.get("/v1/me", headers=auth("alice-token")).text))
    assert client.get("/v1/secrets").status_code == 401, "only the signed-in person"


def test_a_name_or_value_a_secret_cannot_have_and_the_platforms_own_names_are_refused(studio):
    for name in ("notion_token", "1TOKEN", "_TOKEN", "A" * 65, "NO-DASH"):
        refused = put(studio, name, "value")
        assert refused.status_code == 422 and "capitals" in refused.json()["detail"], name
    for name in ("PATH", "HOME", "LD_PRELOAD", "MOODY_GIT_TOKEN", "SELKIES_MODAL_PROJECT", "HTTPS_PROXY", "FAL_KEY",
                 "TREG_TOKEN", "SSL_CERT_FILE", "DISPLAY", "PULSE_SERVER", "XDG_RUNTIME_DIR"):
        refused = put(studio, name, "value")
        assert refused.status_code == 409 and "Moody sets on machines" in refused.json()["detail"], name
    assert put(studio, "EMPTY", "").status_code == 422
    assert put(studio, "WIDE", "é" * (account_secrets.VALUE_MOST_BYTES // 2 + 1)).status_code == 422, "counted in UTF-8 bytes"
    assert put(studio, "WIDE", "é" * (account_secrets.VALUE_MOST_BYTES // 2)).status_code == 200
    assert put(studio, "NULL", "a\x00b").status_code == 422
    assert put(studio, "NUMBER", 5).status_code == 422, "a value is text"
    assert [one["name"] for one in listed(studio)] == ["WIDE"]


def test_the_reserved_names_cover_every_variable_a_machine_is_given_and_its_session_writes():
    assert all(account_secrets.reserved(name) for name in relay.machine_names())
    entrypoint = Path(__file__).resolve().parents[2] / "addons" / "base" / "container-entrypoint.sh"
    exported = set(re.findall(r"^\s*export ([A-Z_][A-Z0-9_]*)", entrypoint.read_text(), re.MULTILINE))
    assert exported and not {name for name in exported if name[0].isalpha() and not account_secrets.reserved(name)}
    assert not account_secrets.reserved("NOTION_TOKEN") and not account_secrets.reserved("OPENAI_API_KEY")


def test_an_account_keeps_up_to_its_limit_and_may_still_replace_one(studio):
    for index in range(account_secrets.SECRETS_MOST):
        assert put(studio, f"KEY_{index}", "value").status_code == 200
    over = put(studio, "ONE_MORE", "value")
    assert over.status_code == 409 and str(account_secrets.SECRETS_MOST) in over.json()["detail"]
    assert put(studio, "KEY_0", "again").status_code == 200, "replacing one is not adding one"
    assert put(studio, "ONE_MORE", "value", token="bob-token").status_code == 200, "the limit is each account's"


def test_one_accounts_secrets_never_reach_anothers_routes_or_agent(studio):
    client, model, launcher = studio.client, studio.model, studio.launcher
    put(studio, "NOTION_TOKEN", NOTION)
    assert listed(studio, "bob-token") == [] and studio.sessions.secret_values(BOB.id) == {}
    assert client.delete("/v1/secrets/NOTION_TOKEN", headers=auth("bob-token")).status_code == 204
    assert [one["name"] for one in listed(studio)] == ["NOTION_TOKEN"], "another account's delete reaches none of hers"

    film = new_project(client, token="bob-token")
    model.script(reply(use("workspace", command="env", description="Listing")), reply(say("Done.")))
    message(client, film["id"], "Show the environment", token="bob-token")
    assert launcher.envs[-1] == {} and "Secrets: none" in model.requests[0]["messages"][0]["content"][-1]["text"]


def test_the_agent_knows_the_names_and_its_commands_have_the_values_which_are_redacted_from_what_it_reads(studio):
    client, model, launcher = studio.client, studio.model, studio.launcher
    put(studio, "NOTION_TOKEN", NOTION)
    put(studio, "SHORT", "abc")
    film = new_project(client)
    launcher.answers.append(("printenv", (0, f"NOTION_TOKEN={NOTION}\nSHORT=abc\n")))
    leaky = use("workspace", command="printenv", description="Reading the variables")
    model.script(reply(leaky), reply(say("Done.")))
    message(client, film["id"], "Use my NOTION_TOKEN")

    state = model.requests[0]["messages"][0]["content"][-1]["text"]
    assert "NOTION_TOKEN, SHORT" in state and NOTION not in state, "names alone, never a value"
    assert launcher.envs[-1] == {"NOTION_TOKEN": NOTION, "SHORT": "abc"}, "the command has each as a variable"
    told = tool_results(model.requests[1])[leaky["id"]]["content"]
    assert NOTION not in told and "NOTION_TOKEN=[secret:NOTION_TOKEN]" in told
    assert "SHORT=abc" in told, "a value too short to tell from ordinary text is not redacted"
    assert NOTION not in json.dumps(events(client, film["id"])["events"]), "nor does the log keep it"

    # A deleted or replaced secret is gone from, or changed in, the very next command
    client.delete("/v1/secrets/SHORT", headers=auth("alice-token"))
    put(studio, "NOTION_TOKEN", NOTION + "v2")
    model.script(reply(use("engine_exec", engine_id="workspace", command="true")), reply(say("Done.")))
    message(client, film["id"], "Again")
    assert launcher.envs[-1] == {"NOTION_TOKEN": NOTION + "v2"}


def test_a_request_places_secrets_by_name_on_the_way_out_and_its_answer_is_redacted(web):
    client, model = web.client, web.model
    put(web, "NOTION_TOKEN", NOTION)
    film = new_project(web.client)
    call = use(
        "http_request", url="https://api.notion.test/v1/search?key={{secret:NOTION_TOKEN}}", method="POST",
        headers={"Authorization": "Bearer {{ secret:NOTION_TOKEN }}", "Host": "elsewhere.test"},
        body={"query": "pages", "token": "{{secret:NOTION_TOKEN}}"},
    )
    model.script(reply(call), reply(say("Searched.")))
    message(client, film["id"], "Search my Notion")

    (sent,) = web.web.requests
    assert sent.url.host == "api.notion.test" and sent.url.params["key"] == NOTION
    assert sent.headers["authorization"] == f"Bearer {NOTION}" and sent.headers["host"] == "api.notion.test"
    assert json.loads(sent.content) == {"query": "pages", "token": NOTION}
    told = tool_results(model.requests[1])[call["id"]]["content"]
    assert NOTION not in told and "[secret:NOTION_TOKEN]" in told, "the echo of the value comes back redacted"
    assert "{{secret:NOTION_TOKEN}}" in json.loads(told)["request"], "the request is told as written"
    assert NOTION not in json.dumps(events(client, film["id"])["events"])


def test_a_request_naming_no_secret_of_the_accounts_or_an_address_that_is_not_public_never_leaves(web):
    client, model = web.client, web.model
    put(web, "NOTION_TOKEN", NOTION)
    put(web, "OTHER", "o" * 20, token="bob-token")
    film = new_project(client)
    missing = use("http_request", url="https://api.example.test/", headers={"X-Key": "{{secret:OTHER}}"})
    inside = use("http_request", url="https://metadata.internal/latest", headers={"X-Key": "{{secret:NOTION_TOKEN}}"})
    plain = use("http_request", url="http://api.example.test/?k={{secret:NOTION_TOKEN}}")
    model.script(reply(missing), reply(inside), reply(plain), reply(say("Stopped.")))
    message(client, film["id"], "Try them")
    assert web.web.requests == [], "nothing was sent"
    results = [next(iter(tool_results(request).values())) for request in model.requests[1:]]
    assert all(result["is_error"] for result in results)
    assert "no secret named OTHER" in results[0]["content"] and "theirs: NOTION_TOKEN" in results[0]["content"]
    assert "not a public address" in results[1]["content"] and "https://" in results[2]["content"]


def test_a_request_that_is_not_a_read_waits_for_the_person_and_names_the_secrets_it_carries(web):
    client, model = web.client, web.model
    put(web, "NOTION_TOKEN", NOTION)
    film = new_project(client, asks=True)
    model.script(reply(use("http_request", url="https://api.notion.test/v1/search")), reply(say("Read.")))
    message(client, film["id"], "Read it")
    assert [e for e in events(client, film["id"])["events"] if e["kind"] == "approval"] == [], "a read is not asked about"
    write = use("http_request", url="https://api.notion.test/v1/pages", method="POST",
                headers={"Authorization": "Bearer {{secret:NOTION_TOKEN}}"})
    model.script(reply(write), reply(say("Then I will not.")))
    waiter = answering(web, film["id"], "deny")
    message(client, film["id"], "Write it")
    waiter.join()
    (asked,) = [e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "approval"]
    assert (asked["tool"], asked["detail"]) == ("http_request", "To api.notion.test, with your secret NOTION_TOKEN.")
    assert not any(request.method == "POST" for request in web.web.requests), "declined, so nothing was sent"


def test_redaction_takes_out_a_value_and_its_json_escaped_form_and_the_longest_first():
    values = {'pa"ss\\word-1': "QUOTED", "abcd": "SHORT", "abcdefgh": "LONG"}
    text = json.dumps({"a": 'pa"ss\\word-1', "b": "xx abcdefgh yy abcd"})
    redacted = account_secrets.redact(text, values)
    assert redacted == '{"a": "[secret:QUOTED]", "b": "xx [secret:LONG] yy [secret:SHORT]"}'


def test_the_launcher_hands_a_commands_secrets_in_an_ephemeral_secret_of_that_command_alone(monkeypatch):
    modal = FakeModal()
    monkeypatch.setitem(sys.modules, "modal", modal.module)
    runs: list[dict[str, Any]] = []

    def exec_(*arguments: str, **settings: Any) -> Any:
        runs.append(settings)
        return SimpleNamespace(stdout=SimpleNamespace(read=lambda: "ok\n"), stderr=SimpleNamespace(read=lambda: ""), wait=lambda: 0)

    launcher = ModalLauncher(FakeSandboxModule(), app="modal-app")
    launcher.sandbox = lambda sandbox_id: SimpleNamespace(exec=exec_)
    assert launcher.exec("sb-1", "env", 30, {"NOTION_TOKEN": NOTION}) == (0, "ok\n")
    assert launcher.exec("sb-1", "env", 30) == (0, "ok\n")
    (given,), plain = runs[0]["secrets"], runs[1]
    assert given.ephemeral == {"NOTION_TOKEN": NOTION} and "secrets" not in plain and "env" not in runs[0]
