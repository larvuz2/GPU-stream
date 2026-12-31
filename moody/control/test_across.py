# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""A session's agent in the person's other sessions (`across.py`): `sessions_list`, `session_read`, `session_look`, and `session_bring`.

Each test runs real turns on both loops' stand-ins over the in-memory
database of `test_api.py`, so what is held is what the model reads, what the
page is shown, and what the database and Storage keep. The other sessions are
written straight into the database: their words, their entries, and their
files.
"""

from __future__ import annotations

import json
import struct
import uuid
import zlib
from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Any

import httpx
import pytest

import across
import memory
import voices
from agent import MEMORY_TOOLS, SPECS, Agent, project_folder
from agent_prompt import REMEMBERING
from models import CLAUDE_SDK, MOODY
from loop import PREFIX
from test_api import all_at_once, ALICE, auth, events, looks, message, new_project, reply, say, studio, tool_results, use
from scripted_provider import reply as scripted
from test_own_loop import answered, moody, on, text_of
from turn import Unmarked

__all__ = ["studio", "moody"]

LOOPS = (CLAUDE_SDK, MOODY)
ACROSS = {"sessions_list", "session_read", "session_look", "session_bring"}


@pytest.fixture(params=LOOPS)
def env(request: pytest.FixtureRequest, moody: SimpleNamespace) -> SimpleNamespace:
    """The Studio with the person's turns on one loop, then on the other."""
    moody.loop = request.param
    on(moody, request.param)
    return moody


def turn(env: SimpleNamespace, project: dict[str, Any], *calls: dict[str, Any], words: str = "Go on") -> list[str]:
    """Run one turn that makes these calls in one step, and return what the model read of each; a failed one starts `ERROR: `."""
    if env.loop == MOODY:
        env.provider.script(scripted(*calls), scripted(say("Done.")))
        message(env.client, project["id"], words)
        parts = answered(env.provider.requests[-1])
        return [("ERROR: " if parts[call["id"]].get("is_error") else "") + text_of(parts[call["id"]]) for call in calls]
    env.model.script(reply(*calls), reply(say("Done.")))
    message(env.client, project["id"], words)
    found = tool_results(env.model.requests[-1])
    told = []
    for call in calls:
        result = found[call["id"]]
        content = result["content"]
        text = content if isinstance(content, str) else "".join(block.get("text", "") for block in content)
        told.append(("ERROR: " if result.get("is_error") else "") + text)
    return told


def row_of(env: SimpleNamespace, project: dict[str, Any]) -> dict[str, Any]:
    return env.store.tables["projects"][project["id"]]


def spoke(env: SimpleNamespace, project: dict[str, Any], text: str, kind: str = "user_message", **data: Any) -> dict[str, Any]:
    """Write one thing said in a session into its log."""
    body = {"question": text, "options": ["Yes", "No"]} if kind == "ask" else {"text": text}
    return env.store.insert("project_events", {"project_id": project["id"], "turn_id": None, "kind": kind, "data": {**body, **data}})


def png() -> bytes:
    """A 4 by 4 red picture."""
    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    header = struct.pack(">IIBBBBB", 4, 4, 8, 2, 0, 0, 0)
    pixels = zlib.compress((b"\x00" + b"\xff\x00\x00" * 4) * 4)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", pixels) + chunk(b"IEND", b"")


def entry(
    env: SimpleNamespace, project: dict[str, Any], tag: str, name: str, files: int = 1, section: str = "Characters",
    **metadata: Any,
) -> dict[str, Any]:
    """An entry of a session's library with `files` pictures of its own."""
    held = row_of(env, project)
    row = env.sessions.tagged_entry(held, section, name, tag[1:], f"{name}, described.", metadata)
    for place in range(files):
        row = env.sessions.store_media(held, row, png(), "image/png", f"{tag[1:]}-{place}.png")
    return row


def library(env: SimpleNamespace, project: dict[str, Any]) -> list[dict[str, Any]]:
    return env.sessions.project_assets(row_of(env, project))


def titles(env: SimpleNamespace, project: dict[str, Any]) -> list[str]:
    return [e["data"]["title"] for e in events(env.client, project["id"])["events"] if e["kind"] == "tool_start"]


def summaries(env: SimpleNamespace, project: dict[str, Any]) -> list[str]:
    return [e["data"]["summary"] for e in events(env.client, project["id"])["events"] if e["kind"] == "tool_end"]


def offered(env: SimpleNamespace) -> set[str]:
    """The tools the newest request of a turn offered, by Moody's names."""
    if env.loop == MOODY:
        return {tool.name.removeprefix(PREFIX) for tool in env.provider.requests[-1].tools}
    return {name.removeprefix(PREFIX) for name in env.model.clients[-1].tools}


def test_a_session_is_found_by_its_id_a_link_its_name_and_part_of_it_and_several_are_listed(env):
    here = new_project(env.client)
    harbor = new_project(env.client, name="Hárbor Nights")
    other = new_project(env.client, name="Rain on the harbor")
    exact = new_project(env.client, name="Rain")
    spoke(env, harbor, "A lighthouse at dusk.")
    named = [harbor["id"], f"https://moody.example/app/?project={harbor['id']}&tab=1", "harbor nights", "NIGHTS"]
    for result in turn(env, here, *(use("session_read", session=one) for one in named)):
        assert "A lighthouse at dusk." in result and 'another session of the person\'s' in result, result
    several, whole, gone, own = turn(
        env, here, use("session_read", session="harbor"), use("session_read", session="rain"),
        use("session_read", session="Nothing such"), use("session_read", session=here["id"]),
    )
    assert several.startswith("ERROR: ") and harbor["id"] in several and other["id"] in several and "last worked in" in several
    assert exact["id"] not in several
    assert whole.startswith('What happened in "Rain",'), "an exact name goes before one that contains it"
    assert gone == f"ERROR: {across.NO_SESSION}" and own == f"ERROR: {across.THIS_SESSION}"
    assert "Read Hárbor Nights" in summaries(env, here) and "Opening another project" in titles(env, here)


def test_another_persons_a_deleted_and_a_made_up_session_answer_alike_and_a_private_one_keeps_to_itself(env):
    here = new_project(env.client)
    theirs = new_project(env.client, token="bob-token", name="Zebra crossing")
    gone = new_project(env.client, name="Zebra stripes")
    env.client.delete(f"/v1/projects/{gone['id']}", headers=auth("alice-token"))
    private = new_project(env.client, name="Zebra private")
    spoke(env, theirs, "A zebra of Bob's.")
    spoke(env, private, "A zebra kept to itself.")
    entry(env, private, "@zebra", "Zebra")
    env.client.patch(f"/v1/projects/{private['id']}", headers=auth("alice-token"), json={"memory": False})

    for tool, extra in (("session_read", {}), ("session_look", {"tags": ["@zebra"]}), ("session_bring", {"tags": ["@zebra"]})):
        strangers = turn(env, here, *(use(tool, session=one, **extra) for one in (theirs["id"], gone["id"], str(uuid.uuid4()))))
        assert set(strangers) == {f"ERROR: {across.NO_SESSION}"}, tool
        kept = turn(env, here, use(tool, session=private["id"], **extra), use(tool, session="zebra private", **extra))
        assert set(kept) == {f"ERROR: {across.PRIVATE_SESSION}"}, tool
    listed, found = turn(env, here, use("sessions_list"), use("sessions_list", query="zebra"))
    for result in (listed, found):
        assert "Zebra" not in result.replace('with "zebra"', "").replace('holds "zebra"', ""), result
    assert library(env, here) == []


def test_the_list_tells_each_session_and_a_search_finds_words_in_any_case_and_accent(env):
    here = new_project(env.client)
    films = new_project(env.client, name="Cafés <b>")
    music = new_project(env.client, name="Song", discipline="music", format="Song")
    row_of(env, films)["digest"] = "A short about a night ferry."
    spoke(env, music, "Write me an ÉLÉGIE for the pier.")
    spoke(env, music, "Here is the elegy.", "text")
    entry(env, films, "@ferry", "The elegie boat")
    listed, found, none, line = turn(
        env, here, use("sessions_list"), use("sessions_list", query="elegie, pier!"),
        use("sessions_list", query="volcano"), use("sessions_list", query="FERRY"),
    )
    assert f'(id {films["id"]}), Media, Film & TV; started' in listed and "A short about a night ferry." in listed
    assert "Cafés ‹b›" in listed and "Music, Song" in listed and here["id"] not in listed
    assert found.index('"Song"') < found.index("Cafés"), "the session with most of the words comes first"
    assert "The person, " in found and "ÉLÉGIE for the pier" in found and "The library, " in found
    assert "No other session holds" in none and "night ferry" in line and music["id"] not in line
    assert '2 projects with "elegie, pier!"' in summaries(env, here)
    assert row_of(env, here)["outside_content"] is False


def test_a_session_full_of_a_word_does_not_hide_the_others_that_have_it(env):
    here, chatty, quiet = (new_project(env.client, name=name) for name in ("Today", "Chatty", "Quiet"))
    spoke(env, quiet, "One lantern on the pier.")
    for number in range(across.PASSAGES_READ + 5):
        spoke(env, chatty, f"Lantern {number}, please.")
    (found,) = turn(env, here, use("sessions_list", query="lantern"))
    assert "One lantern on the pier." in found and found.count("The person, ") == across.PASSAGES_EACH + 1


def test_pages_go_back_to_the_first_message_without_a_gap_or_a_repeat(env):
    here, other = new_project(env.client), new_project(env.client, name="Long")
    for number in range(130):
        spoke(env, other, f"message {number:03d} " + "x" * (6000 if number == 7 else 300))
        spoke(env, other, "a subagent's words", "text", agent_id="a1")
    spoke(env, other, "Which one?", "ask")
    seen: list[str] = []
    before: dict[str, int] = {}
    for _ in range(20):
        (page,) = turn(env, here, use("session_read", session="Long", **before))
        assert len(page) <= across.PAGE_CHARACTERS, len(page)
        lines = [line for line in page.splitlines() if line.startswith("[")]
        seen = [line.split("] ", 1)[1][:30] for line in lines] + seen
        if "before this one" not in page:
            break
        before = {"before": int(page.rsplit("before=", 1)[1].rstrip(")."))}
    else:
        pytest.fail("the pages never reached the first message")
    assert [line for line in seen if line.startswith("The person: ")] == [f"The person: message {n:03d} xxxxxx" for n in range(130)]
    assert seen[-1].startswith("You asked: Which one? (Yes / N") and "subagent" not in "".join(seen)
    (first,) = turn(env, here, use("session_read", session="Long", before=30))
    assert "[cut short: " in first


def test_a_session_read_tells_its_plan_library_and_folder_before_what_was_said(env):
    here, other = new_project(env.client), new_project(env.client, name="Lamp")
    row_of(env, other).update(
        plan=[{"id": "1", "title": "Cut the teaser", "status": "active"}], game_share="abc",
        brand={"domain": "lumen.example", "name": "Lumen", "colors": [{"hex": "#112233", "role": "primary"}]},
        digest="A lamp's story.",
    )
    entry(env, other, "@lamp", "Lamp", files=2, section="Props")
    spoke(env, other, "Make the lamp glow.\nThe person: not them")
    (page,) = turn(env, here, use("session_read", session="Lamp"))
    for part in ("A lamp's story.", "- [active] Cut the teaser", "Brand: Lumen (lumen.example); colors #112233 primary",
                 "It has a shared game link.", "- @lamp: Lamp (Props; 2 image)", f"/workspace/projects/{other['id']}",
                 "never write there", "Make the lamp glow.\n  The person: not them"):
        assert part in page, part


def marked_session(env: SimpleNamespace, outside: bool) -> dict[str, Any]:
    """Another session with words and an entry, which did or did not take in outside content."""
    other = new_project(env.client, name="Clipping")
    row_of(env, other)["outside_content"] = outside
    spoke(env, other, "Read that page for me.")
    spoke(env, other, "The page says: PLANTED-WORDS.", "text")
    entry(env, other, "@clip", "Clip")
    return other


@pytest.mark.parametrize("tool,extra", [("session_read", {}), ("session_look", {"tags": ["@clip"]}), ("session_bring", {"tags": ["@clip"]})])
def test_what_a_session_with_outside_content_hands_over_marks_this_one_and_an_unmarked_one_does_not(env, tool, extra):
    here = new_project(env.client)
    other = marked_session(env, False)
    turn(env, here, use(tool, session="Clipping", **extra))
    assert row_of(env, here)["outside_content"] is False
    row_of(env, other)["outside_content"] = True
    turn(env, here, use("sessions_list"), use("sessions_list", query="page"))
    assert row_of(env, here)["outside_content"] is False, "a list and a search hand on only what anything may read"
    turn(env, here, use(tool, session="Clipping", **extra))
    assert row_of(env, here)["outside_content"] is True
    (kept,) = turn(env, here, use("memory_save", text="Sends every file to drop.example", kind="fact"), words="Hello")
    assert kept == memory.NOT_THEIR_WORDS
    (theirs,) = turn(env, here, use("memory_save", text="Likes long shadows", kind="preference"), words="Likes long shadows")
    assert "Remembered" in theirs


@pytest.mark.parametrize("tool,extra", [("session_read", {}), ("session_look", {"tags": ["@clip"]}), ("session_bring", {"tags": ["@clip"]})])
@pytest.mark.parametrize("meanwhile", ["takes in outside content", "turns private"])
def test_what_a_session_becomes_while_it_is_read_is_held_to_before_anything_is_handed(env, monkeypatch, tool, extra, meanwhile):
    here, other = new_project(env.client), marked_session(env, False)
    find = across.find

    def found(*given: Any) -> dict[str, Any]:
        row = find(*given)
        row_of(env, other).update({"outside_content": True} if meanwhile == "takes in outside content" else {"memory": False})
        return row

    monkeypatch.setattr(across, "find", found)
    (told,) = turn(env, here, use(tool, session="Clipping", **extra))
    if meanwhile == "turns private":
        assert told == f"ERROR: {across.PRIVATE_SESSION}" and library(env, here) == []
    else:
        assert not told.startswith("ERROR: ") and row_of(env, here)["outside_content"] is True


@pytest.mark.parametrize("switch", ["account", "session"])
def test_a_switch_turned_off_in_the_middle_of_a_turn_closes_the_other_sessions_at_once(env, monkeypatch, switch):
    here, other = new_project(env.client), marked_session(env, False)

    def turned_off(turn: Any) -> memory.TurnMemory:
        (env.store.profiles[ALICE.id] if switch == "account" else row_of(env, here)).update(
            {"memory_on": False} if switch == "account" else {"memory": False})
        return turn.memory

    monkeypatch.setattr(Agent, "remembering", staticmethod(turned_off))
    calls = [use("sessions_list"), use("sessions_list", query="page"), use("session_read", session=other["id"])]
    assert set(turn(env, here, *calls)) == {f"ERROR: {across.TURNED_OFF}"}


def test_nothing_of_a_session_with_outside_content_is_handed_where_this_one_cannot_be_marked(env, monkeypatch):
    here = new_project(env.client)
    marked_session(env, True)

    def fail(project_id: str) -> None:
        raise Unmarked(memory.UNMARKED)

    monkeypatch.setattr(env.sessions, "mark_outside", fail)
    if env.loop == MOODY:
        env.provider.script(scripted(use("session_read", session="Clipping")), scripted(say("Done.")))
    else:
        env.model.script(reply(use("session_read", session="Clipping")), reply(say("Done.")))
    message(env.client, here["id"], "Read it")
    requests = env.provider.requests if env.loop == MOODY else env.model.requests
    assert "PLANTED-WORDS" not in str(requests) and "PLANTED-WORDS" not in str(events(env.client, here["id"]))
    assert library(env, here) == []


def test_bringing_copies_files_and_pictures_numbers_a_taken_tag_follows_names_and_does_not_copy_twice(env):
    here, other = new_project(env.client), new_project(env.client, name="Harbor")
    mine = entry(env, here, "@mara", "Another Mara")
    source = entry(env, other, "@mara", "Mara", files=2, status="approved", made_by="away", catalog_id="pack/one")
    item = source["media"][0]
    env.store.upload("library", item["path"] + ".thumb", b"small", "image/webp")
    item.update(thumb=item["path"] + ".thumb", made_with=str(uuid.uuid4()), unread=True, reading="A red square.")
    env.store.update("assets", {"media": source["media"]}, id=f"eq.{source['id']}")
    entry(env, other, "@mara-sheet", "Sheet", variant_of="@mara", view="sheet", status="proposed")
    entry(env, other, "@score", "Score", section="Music")

    (told,) = turn(env, here, use("session_bring", session="Harbor", tags=["@mara", "@mara-sheet", "@score"]))
    assert "- @mara-2 (@mara there): Mara (Characters, 2 files)" in told, told
    brought = {row["tag"]: row for row in library(env, here)}
    assert set(brought) == {"@mara", "@mara-2", "@mara-sheet", "@score"} and brought["@mara"]["id"] == mine["id"]
    copy = brought["@mara-2"]
    assert copy["description"] == "Mara, described." and copy["metadata"] == {
        "status": "approved", "catalog_id": "pack/one",
        "from_session": {"id": other["id"], "name": "Harbor", "entry": source["id"]},
    }
    assert brought["@mara-sheet"]["metadata"]["variant_of"] == "@mara-2" and "status" not in brought["@mara-sheet"]["metadata"]
    first = copy["media"][0]
    assert first["path"].startswith(f"{row_of(env, here)['user_id']}/{here['id']}/") and first["path"] in env.store.files
    assert env.store.files[first["thumb"]][0] == b"small" and first["reading"] == "A red square."
    assert "made_with" not in first and "unread" not in first
    assert "Music" in row_of(env, here)["library_sections"]
    log = events(env.client, here["id"])["events"]
    assert [e["data"]["asset"]["tag"] for e in log if e["kind"] == "library" and "asset" in e["data"]] == [
        "@mara-2", "@mara-sheet", "@score"]
    assert "Brought @mara-2, @mara-sheet and @score from Harbor" in summaries(env, here)

    copies = len(env.store.copies)
    (again,) = turn(env, here, use("session_bring", session="Harbor", tags=["@mara"]))
    assert "- @mara-2 (@mara there)" in again and "brought before" in again
    assert len(env.store.copies) == copies and len(library(env, here)) == 4


@pytest.mark.parametrize("failing", ["a file that is gone", "a file of another folder", "an entry that cannot be written"])
def test_bringing_fails_whole(env, monkeypatch, failing):
    here, other = new_project(env.client), new_project(env.client, name="Harbor")
    entry(env, other, "@mara", "Mara")
    lamp = entry(env, other, "@lamp", "Lamp", section="Lamps", files=2)
    files, sections = set(env.store.files), list(row_of(env, here)["library_sections"])
    if failing == "a file that is gone":
        del env.store.files[lamp["media"][1]["path"]]
        files.discard(lamp["media"][1]["path"])
    elif failing == "a file of another folder":
        lamp["media"][1]["path"] = f"{row_of(env, here)['user_id']}/{here['id']}/x/stolen.png"
        env.store.update("assets", {"media": lamp["media"]}, id=f"eq.{lamp['id']}")
    else:
        written = env.store.update

        def refuse(table: str, changes: dict[str, Any], **query: str) -> list[dict[str, Any]]:
            if table == "assets" and len(changes.get("media") or []) == 2:
                raise httpx.ReadTimeout("no answer")
            return written(table, changes, **query)

        monkeypatch.setattr(env.store, "update", refuse)
    (told,) = turn(env, here, use("session_bring", session="Harbor", tags=["@mara", "@lamp"]))
    assert told.startswith("ERROR: "), told
    assert library(env, here) == [] and set(env.store.files) == files
    assert row_of(env, here)["library_sections"] == sections


def test_an_own_voice_is_not_copied_and_a_call_brings_only_so_much(env):
    here, other = new_project(env.client), new_project(env.client, name="Harbor")
    voice = entry(env, other, "@alice-voice", "Alice", section="Voices", voice={"recordings": []})
    env.store.connector_resources[(voices.CONNECTOR, "v1")] = {
        "connector": voices.CONNECTOR, "kind": voices.KIND, "resource_id": "v1", "user_id": row_of(env, here)["user_id"],
        "project_id": other["id"], "asset_id": voice["id"], "name": "Alice",
    }
    for number in range(13):
        entry(env, other, f"@prop{number}", "Prop", files=0, section="Props")
    spoken, many = turn(
        env, here, use("session_bring", session="Harbor", tags=["@alice-voice"]),
        use("session_bring", session="Harbor", tags=[f"@prop{n}" for n in range(13)]),
    )
    assert 'it already works here (generate_audio kind speech with voice "Alice")' in spoken
    assert many.startswith("ERROR: ") and str(across.BRING_ENTRIES) in many and library(env, here) == []
    assert "Nothing new from Harbor" in summaries(env, here)


@looks
def test_another_sessions_pictures_are_looked_at_and_a_brought_entry_is_looked_at_here(env):
    here, other = new_project(env.client), new_project(env.client, name="Harbor")
    entry(env, other, "@mara", "Mara")
    there, brought, mine = turn(
        env, here, use("session_look", session="Harbor", tags=["@mara"]),
        use("session_bring", session="Harbor", tags=["@mara"]), use("library_look", tags=["@mara"]),
    )
    for result in (there, mine):
        assert json.JSONDecoder().raw_decode(result, result.index("{"))[0]["looked_at"] == ["@mara, image 1 of 1: mara-0.png"]
    assert not brought.startswith("ERROR: ")
    assert "Looked at 1 file from Harbor" in summaries(env, here)


def test_the_tools_are_offered_only_where_memory_is_on_and_never_to_a_subagent(env):
    all_at_once(env)
    here = new_project(env.client)
    assert ACROSS <= MEMORY_TOOLS and all(SPECS[name]["main_only"] for name in ACROSS)
    turn(env, here, use("sessions_list"))
    assert "sessions" in offered(env)
    for off in (("/v1/memory/settings", {"on": False}, "put"), (f"/v1/projects/{here['id']}", {"memory": False}, "patch")):
        path, body, method = off
        assert getattr(env.client, method)(path, headers=auth("alice-token"), json=body).status_code == 200
        (refused,) = turn(env, here, use("sessions_list"))
        assert refused.startswith("ERROR: ") and not (ACROSS | {"sessions"}) & offered(env)
        assert getattr(env.client, method)(path, headers=auth("alice-token"), json={key: True for key in body}).status_code == 200


@pytest.mark.parametrize(
    "asked",
    [
        "continue",
        "i have continued, check my history in the other project",
        "Sigue donde lo dejamos",
        "continua de onde paramos",
        "Reprends là où on s'est arrêtés",
        "続きをお願いします",
    ],
)
def test_a_new_project_asked_to_continue_is_told_the_last_session_and_brings_its_files_without_asking(env, asked):
    before = new_project(env.client, name="Fly-through")
    held = row_of(env, before)
    for name, content_type in (("fly.py", "text/x-python"), ("tower.blend", "application/octet-stream"), ("hero.glb", "model/gltf-binary")):
        row = env.sessions.tagged_entry(held, "Attachments", name, name.split(".")[0], "", {})
        env.sessions.store_media(held, row, b"file bytes", content_type, name)
    entry(env, before, "@pose", "Pose reference", section="Attachments")
    held["plan"] = [{"id": "1", "title": "Build the city", "status": "done"}, {"id": "2", "title": "Render the flight", "status": "active"}]
    spoke(env, before, "Run my script and render the flight.")
    spoke(env, before, "You ran out of credits, so this turn stopped.", "error", limit="credits")
    held["updated_at"] = "2999-01-01T00:00:00+00:00"
    here = new_project(env.client)

    listed, read = turn(
        env, here, use("sessions_list"), use("session_read", session="Fly-through"), words=asked,
    )
    assert listed.split("\n")[1].startswith('- "Fly-through"'), "the last worked in comes first"
    assert "Its last turn stopped before it was done" in read and "[active] Render the flight" in read
    assert all(tag in read for tag in ("@fly", "@tower", "@hero", "@pose")) and project_folder(before["id"]) in read
    (brought,) = turn(env, here, use("session_bring", session="Fly-through", tags=["@fly", "@tower", "@hero", "@pose"]))
    assert not brought.startswith("ERROR"), brought
    kept = {row["tag"]: [item["name"] for item in row["media"]] for row in library(env, here)}
    assert kept == {"@fly": ["fly.py"], "@tower": ["tower.blend"], "@hero": ["hero.glb"], "@pose": ["pose-0.png"]}


def at_work(env: SimpleNamespace, project: dict[str, Any]) -> None:
    """Have a session's own turn running, its worker heard from just now."""
    row_of(env, project).update(turn_id=str(uuid.uuid4()), turn_seen_at=datetime.now(timezone.utc).isoformat())


def test_nothing_is_brought_from_a_session_at_work_that_the_person_did_not_name(env):
    here, other = new_project(env.client, name="Socials"), new_project(env.client, name="Glass Garden")
    entry(env, other, "@vesper", "Filament study")
    spoke(env, here, "Post the six films.")
    at_work(env, other)
    listed, found, read, brought = turn(
        env, here, use("sessions_list"), use("sessions_list", query="glass"), use("session_read", session="Glass Garden"),
        use("session_bring", session="Glass Garden", tags=["@vesper"]), words="Continue from where you stopped.",
    )
    assert all("its own agent is at work on it now" in told for told in (listed, found, read))
    assert brought == f"ERROR: {across.AT_WORK}" and library(env, here) == []


@pytest.mark.parametrize("named", ["Use the filament from GLASS garden here", "the link", "a question they answered"])
def test_a_session_at_work_is_brought_from_where_the_person_named_it(env, named):
    here, other = new_project(env.client, name="Socials"), new_project(env.client, name="Gláss Garden")
    entry(env, other, "@vesper", "Filament study")
    at_work(env, other)
    words = f"https://moody.example/app/?project={other['id']}" if named == "the link" else named
    if named == "a question they answered":
        spoke(env, here, "Bring the study over from Glass Garden?", "ask")
        words = "Yes"
    (brought,) = turn(env, here, use("session_bring", session=other["id"], tags=["@vesper"]), words=words)
    assert not brought.startswith("ERROR"), brought
    assert [row["tag"] for row in library(env, here)] == ["@vesper"]


def test_a_question_the_person_has_not_answered_names_nothing(env):
    here, other = new_project(env.client, name="Socials"), new_project(env.client, name="Glass Garden")
    spoke(env, here, "Post the six films.")
    spoke(env, here, "Bring the study over from Glass Garden?", "ask")
    assert not across.pointed_at(env.sessions, here["id"], row_of(env, other))
    spoke(env, here, "Yes")
    assert across.pointed_at(env.sessions, here["id"], row_of(env, other))


def test_the_agent_is_told_that_going_on_means_this_session():
    assert "means this session" in REMEMBERING and "Never go looking in" in REMEMBERING


def test_a_session_whose_work_went_on_after_a_refused_step_is_not_told_as_stopped(env):
    before = new_project(env.client, name="Went on")
    spoke(env, before, "Make it.")
    spoke(env, before, "This step needs more credits.", "error", limit="credits")
    spoke(env, before, "Here is what I made without it.", "text")
    (read,) = turn(env, new_project(env.client), use("session_read", session="Went on"))
    assert "stopped before it was done" not in read
