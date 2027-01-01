# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A project that links several repositories: the list, its main one, and the agent's GitHub tools in each.

The database keeps `github_repo` the first of `github_repos` with a trigger
(`20261206000000_linked_repos.sql`), and the control plane writes both, so the
fake database of `test_api.py` holds what the real one would. GitHub is its
`FakeGitHub`, here answering a name in any letter case as GitHub does.
"""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any

import pytest

from github_client import agent_branch
from service import Refused
from service_github import LINKED_REPO_LIMIT
from test_api import (
    ALICE, auth, connect, connect_alice, events, link_repo, message, new_project, reply, said, say, studio, tool_results, use,
)

# The backend a test runs on, which pytest finds by name in this module
__all__ = ["studio"]

FILM, ART, SOUND = "alice-gh/film", "alice-gh/art", "alice-gh/sound"


@pytest.fixture
def linked(studio: SimpleNamespace) -> tuple[SimpleNamespace, dict[str, Any]]:
    """Alice's film project, connected to GitHub and linked to three repositories she can push to, the film's first."""
    github = studio.github
    found = github.repo
    # GitHub finds a repository by its name in any letter case and answers with the name it has
    github.repo = lambda token, full_name: found(
        token, next((name for name in github.repositories if name.lower() == full_name.lower()), full_name)
    )
    for name in (ART, SOUND):
        github.add_repository(name, push=True, files={"README.md": f"# {name}\n", "notes.md": f"{name} notes"})
    film = new_project(studio.client)
    connect_alice(studio)
    for name in (FILM, ART, SOUND):
        project = link_repo(studio, film["id"], name)
    return studio, project


def unlink(studio: SimpleNamespace, project_id: str, repo: str | None = None, token: str = "alice-token") -> Any:
    return studio.client.delete(
        f"/v1/projects/{project_id}/github", headers=auth(token), params={"repo": repo} if repo else {}
    )


def ask(studio: SimpleNamespace, project_id: str, *calls: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Have the agent make these calls in one step of a turn, and return what each call answered."""
    studio.model.script(reply(*calls), reply(say("Done.")))
    message(studio.client, project_id, "Go on")
    return tool_results(studio.model.requests[-1])


def test_a_second_and_a_third_repository_are_added_in_order_and_each_is_introduced_by_the_agent(linked):
    studio, project = linked
    assert (project["github_repos"], project["github_repo"], project["github_branch"]) == ([FILM, ART, SOUND], FILM, None)
    notes = [e["data"] for e in events(studio.client, project["id"])["events"] if e["kind"] == "user_message"]
    assert [note["linked"] for note in notes] == [FILM, ART, SOUND], "one short turn for each new repository"
    assert all(f"github_read (repo {note['linked']})" in note["text"] for note in notes), "each looks at its own repository"


def test_a_project_links_at_most_eight_repositories(linked):
    studio, project = linked
    for number in range(LINKED_REPO_LIMIT - 3):
        studio.github.add_repository(f"alice-gh/more-{number}", push=True)
        project = link_repo(studio, project["id"], f"alice-gh/more-{number}")
    assert len(project["github_repos"]) == LINKED_REPO_LIMIT
    studio.github.add_repository("alice-gh/one-too-many", push=True)
    refused = studio.client.post(f"/v1/projects/{project['id']}/github", headers=auth("alice-token"), json={"repo": "alice-gh/one-too-many"})
    assert refused.status_code == 409 and str(LINKED_REPO_LIMIT) in refused.json()["detail"]
    assert studio.store.tables["projects"][project["id"]]["github_repos"] == project["github_repos"]


def test_a_repository_linked_again_in_another_letter_case_changes_nothing_and_starts_no_turn(linked):
    studio, project = linked
    turns = len(studio.jobs.turns)
    for name in ("Alice-GH/Art", "ALICE-GH/FILM"):
        again = studio.client.post(f"/v1/projects/{project['id']}/github", headers=auth("alice-token"), json={"repo": name})
        assert again.status_code == 200 and again.json()["project"]["github_repos"] == [FILM, ART, SOUND], name
    assert len(studio.jobs.turns) == turns
    branch = studio.client.post(f"/v1/projects/{project['id']}/github", headers=auth("alice-token"), json={"repo": ART, "branch": "main"})
    assert branch.status_code == 400, "only the main repository has a branch an engine clones"


def test_unlinking_one_repository_keeps_the_rest_and_unlinking_the_main_one_makes_the_next_main(linked):
    studio, project = linked
    studio.github.commit(FILM, "release", {"README.md": "release"})
    assert link_repo(studio, project["id"], FILM, branch="release")["github_branch"] == "release"
    kept = unlink(studio, project["id"], ART).json()["project"]
    assert (kept["github_repos"], kept["github_repo"], kept["github_branch"]) == ([FILM, SOUND], FILM, "release")
    assert unlink(studio, project["id"], "someone/theirs").json()["project"]["github_repos"] == [FILM, SOUND], "one not linked"
    assert unlink(studio, project["id"], "not a repo").status_code == 400
    moved = unlink(studio, project["id"], "Alice-GH/Film").json()["project"]
    assert (moved["github_repos"], moved["github_repo"], moved["github_branch"]) == ([SOUND], SOUND, None), (
        "the next is main, at its default branch"
    )


def test_unlinking_without_naming_a_repository_unlinks_every_one(linked):
    studio, project = linked
    gone = unlink(studio, project["id"]).json()["project"]
    assert (gone["github_repos"], gone["github_repo"], gone["github_branch"]) == ([], None, None)


def test_another_accounts_project_and_a_repository_the_connection_cannot_reach_are_refused(linked):
    studio, project = linked
    client, github = studio.client, studio.github
    connect(studio, "github", "bob-code", "bob-token")
    base = f"/v1/projects/{project['id']}/github"
    assert client.post(base, headers=auth("bob-token"), json={"repo": "bob-gh/drafts"}).status_code == 404
    assert unlink(studio, project["id"], ART, token="bob-token").status_code == 404
    assert unlink(studio, project["id"], token="bob-token").status_code == 404
    listed = client.get("/v1/projects", headers=auth("bob-token")).json()["projects"]
    assert all(ART not in found["github_repos"] for found in listed), "one account's links are never another's"
    bobs = client.post("/v1/projects", headers=auth("bob-token"), json={"name": "B", "discipline": "media", "format": "Film & TV"}).json()["project"]
    assert client.post(f"/v1/projects/{bobs['id']}/github", headers=auth("bob-token"), json={"repo": ART}).status_code == 404, (
        "Alice's private repository is not Bob's to link"
    )
    github.add_repository("someone/sealed", push=False, pull=False)
    github.add_repository("other-org/private", push=True, installation=None)
    assert client.post(base, headers=auth("alice-token"), json={"repo": "someone/sealed"}).status_code == 403
    assert client.post(base, headers=auth("alice-token"), json={"repo": "other-org/private"}).status_code == 404
    assert studio.store.tables["projects"][project["id"]]["github_repos"] == [FILM, ART, SOUND]


def test_the_agents_state_names_every_linked_repository_the_main_one_first(linked):
    studio, project = linked
    studio.model.script(reply(say("Hello.")))
    message(studio.client, project["id"], "Hi")
    _, state = said(studio.model.requests[-1])
    assert f"GitHub: linked to {FILM}, {ART}, {SOUND} (the first is the main one" in state


def test_each_github_tool_acts_on_the_main_repository_without_repo_and_on_the_named_one_with_it(linked):
    studio, project = linked
    github, branch = studio.github, agent_branch(project["id"])
    films_main, arts_main = dict(github.branch_files(FILM, "main")), dict(github.branch_files(ART, "main"))
    saved, saved_art = (
        use("github_save", path="script.fountain", content="FADE IN:", message="Script"),
        use("github_save", path="palette.md", content="teal", message="Palette", repo=ART),
    )
    results = ask(studio, project["id"], saved, saved_art)
    assert (json.loads(results[saved["id"]]["content"])["repo"], json.loads(results[saved_art["id"]]["content"])["repo"]) == (FILM, ART)
    assert github.branch_files(FILM, branch) == {**films_main, "script.fountain": "FADE IN:"}
    assert github.branch_files(ART, branch) == {**arts_main, "palette.md": "teal"}, "the same branch name, a branch in each"

    read, read_art = use("github_read", path="README.md"), use("github_read", path="notes.md", repo="alice-gh/ART")
    mine = use("github_read", path="palette.md", ref="agent", repo=ART)
    github.binaries[(ART, "notes.md")] = b"\x89PNG\r\n\x1a\n" + bytes(64)
    brought = use("github_import", path="notes.md", repo=ART, save_to={"section": "Characters", "name": "Notes", "tag": "@notes"})
    checks, checks_art = use("github_checks"), use("github_checks", repo=ART)
    results = ask(studio, project["id"], read, read_art, mine, brought, checks, checks_art)
    assert results[read["id"]]["content"] == f"# {FILM}\n" and results[read_art["id"]]["content"] == f"{ART} notes"
    assert results[mine["id"]]["content"] == "teal"
    assert not results[brought["id"]].get("is_error"), results[brought["id"]]
    assert (json.loads(results[checks["id"]]["content"])["repo"], json.loads(results[checks_art["id"]]["content"])["repo"]) == (FILM, ART)
    starts = [e["data"]["title"] for e in events(studio.client, project["id"])["events"] if e["kind"] == "tool_start"]
    assert f"Saving palette.md to the agent's branch in {ART}" in starts and f"Saving script.fountain to the agent's branch in {FILM}" in starts, (
        "with several repositories, each call names its own"
    )


def test_a_repo_the_project_does_not_link_is_refused_with_the_ones_it_does(linked):
    studio, project = linked
    elsewhere = use("github_read", path="README.md", repo="someone/theirs")
    results = ask(studio, project["id"], elsewhere)
    assert results[elsewhere["id"]]["is_error"] and all(name in results[elsewhere["id"]]["content"] for name in (FILM, ART, SOUND))
    unlink(studio, project["id"], ART)
    gone = use("github_save", path="x.md", content="x", message="x", repo=ART)
    results = ask(studio, project["id"], gone)
    assert results[gone["id"]]["is_error"] and agent_branch(project["id"]) not in [b for (r, b) in studio.github.refs if r == ART], (
        "a repository unlinked is not written to"
    )


def test_a_pull_request_and_its_merge_in_one_repository_never_touch_anothers(linked):
    studio, project = linked
    github, branch = studio.github, agent_branch(project["id"])
    ask(
        studio, project["id"],
        use("github_save", path="script.fountain", content="FADE IN:", message="Script"),
        use("github_save", path="palette.md", content="teal", message="Palette", repo=ART),
    )
    opened, opened_art = use("github_pr", title="Script", body="The script."), use("github_pr", title="Palette", body="Teal.", repo=ART)
    results = ask(studio, project["id"], opened, opened_art)
    film_pull, art_pull = json.loads(results[opened["id"]]["content"]), json.loads(results[opened_art["id"]]["content"])
    assert {(repo, found["branch"]) for (repo, _), found in github.pull_requests.items()} == {(FILM, branch), (ART, branch)}
    assert film_pull["number"] != art_pull["number"]
    github.check_results[art_pull["head"]] = [{"name": "build", "state": "passed", "url": None}]
    github.check_results[film_pull["head"]] = [{"name": "build", "state": "pending", "url": None}]
    films_main = github.refs[(FILM, "main")]

    crossed = use("github_merge", head=art_pull["head"])
    results = ask(studio, project["id"], crossed)
    assert results[crossed["id"]]["is_error"] and not github.merges, "the head agreed to in one repository merges nothing in another"
    waiting = use("github_merge", head=film_pull["head"])
    results = ask(studio, project["id"], waiting)
    assert results[waiting["id"]]["is_error"] and not github.merges, "the main one's own check still runs"

    merged = use("github_merge", head=art_pull["head"], repo=ART)
    results = ask(studio, project["id"], merged)
    outcome = json.loads(results[merged["id"]]["content"])
    assert outcome["repo"] == ART and github.merges == [(ART, art_pull["number"], art_pull["head"], outcome["merge_commit"])]
    assert (ART, branch) not in github.refs and (FILM, branch) in github.refs, "only the merged repository's branch is deleted"
    assert github.refs[(FILM, "main")] == films_main and github.pull_requests[(FILM, film_pull["number"])]["state"] == "open"
    checked = use("github_checks")
    results = ask(studio, project["id"], checked)
    assert json.loads(results[checked["id"]]["content"])["state"] == "open", "the main one's pull request is as it was"


def test_a_call_that_names_no_repository_is_refused_once_the_main_one_changed_during_its_turn(linked):
    studio, project = linked
    began = SimpleNamespace(user=ALICE, project_id=project["id"], project={"github_repos": [FILM, ART, SOUND]})
    assert studio.agent.repository(began)[1] == FILM
    unlink(studio, project["id"], FILM)
    with pytest.raises(Refused) as refusal:
        studio.agent.repository(began)
    assert refusal.value.status == 409 and ART in refusal.value.message, "what an approval named is never swapped for the next repository"
    assert studio.agent.repository(began, ART)[1] == ART, "naming one still reaches it"
