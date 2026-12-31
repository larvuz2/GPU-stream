# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Calls of one message that build on each other (`turn.BaseTurn.link`), on both loops, with a fal that takes its time.

The message held to throughout is the one a film's story is shown with: its
key picture, a face for each lead made from that picture, and the card that
shows them all.
"""

from __future__ import annotations

import threading
import time
from types import SimpleNamespace
from typing import Any, Callable

import turn as turn_module
from models import CLAUDE_SDK, MOODY
from test_api import ALICE, auth, events, message, picture_entry, reply, say, use
from test_cinematic_opening import PAGE, page, whole_calls
from test_genui import written_cards
from test_own_loop import Loop, moody, played, results_by_call

__all__ = ["moody"]

# How long the slow fal takes over one picture: long beside the turn's own work, which the tests' bounds leave as long for
PICTURE = 1.0
CAST = {"@nell": "Nell", "@elias": "Elias", "@ruth": "Ruth"}


class SlowFal:
    """A fal that takes `PICTURE` seconds over a picture, and refuses one whose prompt says `broken`.

    `spans` is each run in order: its prompt, when it started and ended, and
    the reference links it was sent.
    """

    def __init__(self, studio: SimpleNamespace) -> None:
        self.answer = studio.fal.result
        self.spans: list[tuple[str, float, float, list[str]]] = []
        self.lock = threading.Lock()
        studio.fal.run = self.run

    def run(self, model: str, arguments: dict[str, Any], alive: Callable[[], bool], limit_seconds: float) -> tuple[dict[str, Any], None]:
        began = time.monotonic()
        time.sleep(PICTURE)
        with self.lock:
            self.spans.append((arguments["prompt"], began, time.monotonic(), arguments.get("image_urls", [])))
        if "broken" in arguments["prompt"]:
            raise RuntimeError("fal could not make this one")
        return self.answer(model, arguments), None

    def spent(self) -> float:
        """How long passed between the first run's start and the last one's end."""
        return max(end for _, _, end, _ in self.spans) - min(start for _, start, _, _ in self.spans)


def style(prompt: str = "The yard at dawn") -> dict[str, Any]:
    return use("generate_image", prompt=prompt, model="quick", aspect_ratio="9:16",
               save_to={"section": "Looks", "name": "Style", "tag": "@style"})


def face(tag: str, prompt: str | None = None, references: tuple[str, ...] = ("@style",)) -> dict[str, Any]:
    name = CAST.get(tag, tag.lstrip("@").title())
    return use("generate_image", prompt=prompt or f"{name}, head and shoulders, drawn as @style", references=list(references),
               model="quick", aspect_ratio="3:4", save_to={"section": "Characters", "name": name, "tag": tag})


def story_card(*tags: str) -> dict[str, Any]:
    shown = [{"type": "image", "src": tag.lstrip("@"), "caption": tag} for tag in tags]
    change = {"type": "field", "id": "change", "label": "Or say what to change"}
    return use("show_ui", title="The film", components={"type": "stack", "children": [*shown, change]}, submit="Lock it in",
               waits=True, media=[{"tag": tag} for tag in tags])


def of(log: list[dict[str, Any]], kind: str) -> dict[str, dict[str, Any]]:
    return {event["data"]["call_id"]: {**event["data"], "at": at} for at, event in enumerate(log) if event["kind"] == kind}


def test_a_picture_the_faces_made_from_it_and_the_card_that_shows_them_go_in_one_message_on_both_loops(moody):
    moody.store.profiles[ALICE.id]["credits"] = 10_000
    waits: dict[str, float] = {}
    calls: dict[str, list[dict[str, Any]]] = {}

    def scenario(loop: str, model: Loop, film: dict[str, Any]) -> None:
        slow = SlowFal(moody)
        key, faces, card = style(), [face(tag) for tag in CAST], story_card("@style", *CAST)
        calls[loop] = [key, *faces, card]
        model.script(reply(say("The film."), key, *faces, card))
        message(moody.client, film["id"], "A film about a pear yard")
        waits[loop] = slow.spent()
        (_, _, kept, _), *rest = slow.spans
        assert len(rest) == 3 and all(start >= kept for _, start, _, _ in rest), "no face starts before the picture it is made from"
        entries = {row["tag"]: row for row in moody.store.tables["assets"].values() if row["project_id"] == film["id"]}
        assert all(entries["@style"]["media"][0]["path"] in links[0] for _, _, _, links in rest), "made from the picture just kept"

    logs = played(moody, scenario)
    for loop, log in logs.items():
        assert 2 * PICTURE <= waits[loop] < 3 * PICTURE, f"two pictures long on {loop}, not four"
        starts, ends = of(log, "tool_start"), of(log, "tool_end")
        key, *faces, card = (call["id"] for call in calls[loop])
        assert all(ends[call]["ok"] for call in (key, *faces, card)), ends
        assert all(starts[one]["at"] > ends[key]["at"] for one in faces), "a call that waits is not shown running before it runs"
        assert starts[card]["at"] > max(ends[one]["at"] for one in faces)
        (shown,) = [event["data"] for event in log if event["kind"] == "ui"]
        assert [file["name"] for file in shown["media"]] == ["style", "nell", "elias", "ruth"]
    assert len(moody.provider.requests) == 1 == len(moody.model.requests), "one step of the model"


def test_the_message_the_opening_page_teaches_runs_as_it_is_written_and_its_button_approves_what_it_shows(moody):
    moody.store.profiles[ALICE.id]["credits"] = 10_000
    key, edda = (arguments for tool, arguments in whole_calls(page()) if tool == "generate_image")
    card = written_cards(PAGE)[-1]
    others = [{**edda, "save_to": {**edda["save_to"], "name": tag, "tag": tag}}
              for tag in card["approves"] if tag not in (key["save_to"]["tag"], edda["save_to"]["tag"])]
    waits: dict[str, float] = {}

    def scenario(loop: str, model: Loop, film: dict[str, Any]) -> None:
        slow = SlowFal(moody)
        message_calls = [use("generate_image", **one) for one in (key, edda, *others)]
        model.script(reply(say("The film."), *message_calls, use("show_ui", **card)))
        message(moody.client, film["id"], "A film about a lighthouse keeper and a dog")
        waits[loop] = slow.spent()
        (shown,) = [event["data"] for event in events(moody.client, film["id"])["events"] if event["kind"] == "ui"]
        model.script(reply(say("Making the sheets.")))
        locked = {"text": "", "ui": {"ui_id": shown["ui_id"], "value": {"change": ""}}}
        assert moody.client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json=locked).status_code == 202

    for loop, log in played(moody, scenario).items():
        assert all(end["ok"] for end in of(log, "tool_end").values()) and 2 * PICTURE <= waits[loop] < 3 * PICTURE
        entries = [row for row in moody.store.tables["assets"].values() if row["project_id"] == moody.films[loop]["id"]]
        assert {row["tag"]: row["metadata"].get("status") for row in entries} == dict.fromkeys(card["approves"], "approved")


def test_a_call_built_on_one_that_failed_is_refused_at_once_naming_it_and_the_card_after_it_names_every_one(moody):
    moody.store.profiles[ALICE.id]["credits"] = 10_000
    calls: dict[str, tuple[dict[str, Any], ...]] = {}
    ran: dict[str, list[str]] = {}

    def scenario(loop: str, model: Loop, film: dict[str, Any]) -> None:
        slow = SlowFal(moody)
        picture_entry(moody, film["id"], "@style", "Style")
        calls[loop] = (style("A broken yard"), face("@nell"), face("@elias", "Elias alone", ()), face("@ruth", "Ruth, broken", ()),
                       story_card("@style", "@nell", "@elias", "@ruth"))
        model.script(reply(*calls[loop]), reply(say("The yard did not come out.")))
        message(moody.client, film["id"], "A film about a pear yard")
        ran[loop] = [prompt for prompt, *_ in slow.spans]

    logs = played(moody, scenario)
    for loop, log in logs.items():
        key, nell, elias, ruth, card = (call["id"] for call in calls[loop])
        told, ends = results_by_call(moody, loop), of(log, "tool_end")
        assert sorted(ran[loop]) == ["A broken yard", "Elias alone", "Ruth, broken"], "a call built on nothing never reaches fal"
        assert "@style" in told[nell] and "did not run" in told[nell], told[nell]
        assert ends[elias]["ok"] and not ends[key]["ok"] and nell not in ends and nell not in of(log, "tool_start")
        assert all(tag in told[card] for tag in ("@style", "@nell", "@ruth")) and "@elias" not in told[card], told[card]
        assert not [event for event in log if event["kind"] == "ui"]


def test_two_calls_that_take_what_the_other_makes_never_wait_on_each_other(moody):
    moody.store.profiles[ALICE.id]["credits"] = 10_000
    calls: dict[str, tuple[dict[str, Any], ...]] = {}

    def scenario(loop: str, model: Loop, film: dict[str, Any]) -> None:
        SlowFal(moody)
        calls[loop] = (face("@nell", "Nell as @ruth", ("@ruth",)), face("@ruth", "Ruth as @nell", ("@nell",)), face("@elias", "Elias", ("@elias",)))
        model.script(reply(*calls[loop]), reply(say("Neither.")))
        message(moody.client, film["id"], "Two of them")

    played(moody, scenario)
    for loop in (CLAUDE_SDK, MOODY):
        nell, ruth, elias = (results_by_call(moody, loop)[call["id"]] for call in calls[loop])
        assert "No library entry is tagged @ruth" in nell, "the first written has nothing before it to wait for"
        assert "@nell" in ruth and "did not run" in ruth
        assert "No library entry is tagged @elias" in elias, "a call made from what it keeps waits for nothing"


def test_variations_of_one_entry_run_side_by_side_and_what_is_made_from_it_waits_for_them_all(moody):
    moody.store.profiles[ALICE.id]["credits"] = 10_000
    spans: dict[str, list[tuple[str, float, float, list[str]]]] = {}

    def scenario(loop: str, model: Loop, film: dict[str, Any]) -> None:
        slow = SlowFal(moody)
        picture_entry(moody, film["id"], "@nell", "Nell")
        varied = [face("@nell", f"Nell, take {n}", ("@nell",)) for n in range(2)]
        model.script(reply(*varied, face("@sheet", "Her sheet", ("@nell",))), reply(say("Done.")))
        message(moody.client, film["id"], "Two more of Nell and her sheet")
        spans[loop] = slow.spans

    played(moody, scenario)
    for loop, ((_, one, first, given), (_, two, second, same), (sheet, start, _, made)) in spans.items():
        assert max(one, two) < min(first, second), f"the takes ran at once on {loop}"
        assert len(given) == 1 and given == same and made != given, "both from the picture she had, the sheet from a new one"
        assert sheet.startswith("Her sheet") and start >= max(first, second)


def test_a_file_run_or_edited_after_its_maker_failed_is_refused_rather_than_run_on_the_old_one(moody):
    moody.store.profiles[ALICE.id]["credits"] = 10_000
    calls: dict[str, tuple[dict[str, Any], ...]] = {}

    def scenario(loop: str, model: Loop, film: dict[str, Any]) -> None:
        SlowFal(moody)
        picture_entry(moody, film["id"], "@nell", "Nell")
        calls[loop] = (
            face("@nell", "Nell, broken", ()),
            use("fal_run", endpoint="openai/gpt-image-2.5/flare/edit", input={"prompt": "x"}, references={"image_urls": ["@nell"]}),
            use("media_edit", operation="upscale", media={"source_image": "@nell"}),
        )
        model.script(reply(*calls[loop]), reply(say("She failed.")))
        message(moody.client, film["id"], "Sharpen Nell")

    played(moody, scenario)
    for loop in (CLAUDE_SDK, MOODY):
        _, ran, edited = (results_by_call(moody, loop)[call["id"]] for call in calls[loop])
        assert "@nell" in ran and "did not run" in ran and "@nell" in edited and "did not run" in edited


def test_a_turn_stopped_while_calls_wait_ends_at_once_and_none_of_them_runs(moody):
    moody.store.profiles[ALICE.id]["credits"] = 10_000
    moody.agent.heartbeat_seconds = 0.02
    calls: dict[str, list[dict[str, Any]]] = {}

    def scenario(loop: str, model: Loop, film: dict[str, Any]) -> None:
        slow = SlowFal(moody)
        run = slow.run

        def stopped_meanwhile(name: str, arguments: dict[str, Any], alive: Callable[[], bool], limit_seconds: float) -> tuple[dict[str, Any], None]:
            assert moody.client.post(f"/v1/projects/{film['id']}/stop", headers=auth("alice-token")).json() == {"stopped": True}
            until = time.monotonic() + 10
            while alive() and time.monotonic() < until:
                time.sleep(0.01)
            return run(name, arguments, alive, limit_seconds)

        moody.fal.run = stopped_meanwhile
        calls[loop] = [style(), *(face(tag) for tag in CAST), story_card("@style", *CAST)]
        model.script(reply(*calls[loop]))
        message(moody.client, film["id"], "A film about a pear yard")
        assert len(slow.spans) == 1, "nothing was made from it"

    logs = played(moody, scenario)
    for loop, log in logs.items():
        assert list(of(log, "tool_start")) == [calls[loop][0]["id"]], loop
        assert log[-1]["kind"] == "turn_end"


def test_a_maker_whose_input_is_wrong_never_runs_and_what_waits_on_it_is_told_so(moody):
    moody.store.profiles[ALICE.id]["credits"] = 10_000
    calls: dict[str, tuple[dict[str, Any], ...]] = {}

    def scenario(loop: str, model: Loop, film: dict[str, Any]) -> None:
        SlowFal(moody)
        wrong = use("generate_image", prompt="The yard", count=9, save_to={"section": "Looks", "name": "Style", "tag": "@style"})
        calls[loop] = (wrong, face("@nell"))
        model.script(reply(*calls[loop]), reply(say("Nine is too many.")))
        message(moody.client, film["id"], "Nine of them")

    played(moody, scenario)
    for loop in (CLAUDE_SDK, MOODY):
        wrong, nell = (results_by_call(moody, loop)[call["id"]] for call in calls[loop])
        assert "Input validation error" in wrong and "@style" in nell and "did not run" in nell


def test_a_wait_past_the_longest_a_maker_may_take_gives_up_on_it(moody, monkeypatch):
    monkeypatch.setattr(turn_module, "MAKER_SECONDS", PICTURE / 4)
    moody.store.profiles[ALICE.id]["credits"] = 10_000
    calls: dict[str, tuple[dict[str, Any], ...]] = {}

    def scenario(loop: str, model: Loop, film: dict[str, Any]) -> None:
        SlowFal(moody)
        calls[loop] = (style(), face("@nell"))
        model.script(reply(*calls[loop]), reply(say("Too slow.")))
        message(moody.client, film["id"], "A film")

    played(moody, scenario)
    for loop in (CLAUDE_SDK, MOODY):
        assert "@style" in results_by_call(moody, loop)[calls[loop][1]["id"]]


def test_what_a_message_of_calls_keeps_and_takes_is_read_from_any_input_the_model_writes(moody):
    agent = moody.agent
    read: dict[str, tuple[Any, ...]] = {
        "generate_image": ({"references": ["@Style", "nell"], "save_to": {"tag": "Ruth"}}, {"@style", "@nell"}, "@ruth"),
        "generate_video": ({"references": "@nell"}, {"@nell"}, None),
        "fal_run": ({"references": {"image_urls": ["@a", "@b"], "mask_url": "@c"}, "save_to": {"tag": "@d"}}, {"@a", "@b", "@c"}, "@d"),
        "media_edit": ({"media": {"source_image": "@a", "references": ["@b"]}}, {"@a", "@b"}, None),
        "show_ui": ({"media": [{"tag": "@a", "name": "x"}, {"engine_id": "e", "path": "p"}, "odd"]}, {"@a"}, None),
        "show_take": ({"takes": [{"references": [{"tag": "@a", "role": "place"}], "save_to": {"tag": "@t"}}, "odd"]}, {"@a"}, None),
        "library_list": ({"section": "@a"}, set(), None),
    }
    for name, (arguments, takes, keeps) in read.items():
        assert agent.builds(name, arguments) == (frozenset(takes), keeps), name
    for odd in ({"references": 4, "save_to": "x"}, {"references": [None, "not a tag!"], "save_to": {"tag": 3}}, {}):
        assert agent.builds("generate_image", odd) == (frozenset(), None)
    assert agent.builds("fal_run", {"references": "@a"}) == (frozenset({"@a"}), None)
