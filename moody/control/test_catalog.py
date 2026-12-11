# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The ready-made catalog: published from a staging folder, searched, and added to a project by the route and the agent.

A small shelf is published into the stand-in Supabase (`FakeStore`) from a
staging folder these tests write, through the same `catalog.publish` the
operator runs, so every test reads what a publish leaves. The search's
stemming and ranking are Postgres's, which the migration's checks hold
(`moody/supabase/test.ts`); the stand-in matches each word as the start of
one. What is held here: who may read the shelf and add from it, that an add
copies inside Storage into one entry that says where it came from and is made
once, that a piece put in a game is sized for the world and stands clear of
what is there, that the agent's tools do what the route does without a word
of cost, that a model built meanwhile keeps the piece, and that a publish
checks the whole folder before it uploads anything and runs again to the
same shelf. Run with `pytest moody/control`.
"""

from __future__ import annotations

import json
import struct
from pathlib import Path
from typing import Any

import httpx
import pytest

import catalog
import game
from scripted_fal import PROP
from service import Store
from test_api import (
    ALICE,
    auth,
    ended,
    fal_catalog,
    log_of,
    message,
    new_project,
    picture_entry,
    reply,
    say,
    studio,
    tool_results,
    use,
)

# The backends a test runs on, which pytest finds by name in this module
__all__ = ["fal_catalog", "studio"]

THREE = {"discipline": "games", "format": "Three.js game"}
CITY, FOREST = "kenney/city-kit", "kaykit/forest"
BUILDING, OAK, PEBBLE = f"{CITY}/building-a", f"{FOREST}/tree-oak", f"{FOREST}/pebble"
PACKS = [
    {"id": CITY, "source": "kenney", "name": "City Kit (Commercial)", "theme": "city", "license": "CC0-1.0",
     "source_url": "https://kenney.nl/assets/city-kit-commercial", "author": "Kenney", "fetched": "2026-12-11"},
    {"id": FOREST, "source": "kaykit", "name": "Forest Pack", "theme": "nature", "license": "CC0-1.0",
     "source_url": "https://kaylousberg.itch.io/kaykit-forest", "author": "KayKit", "fetched": "2026-12-11"},
]
# Each piece's name, tags, and bounds: a building in meters, a tree in centimeters, a pebble that would vanish
PIECES = {
    BUILDING: ("Building A", ["building", "city"], [2.0, 3.1, 2.0]),
    OAK: ("Tree Oak", ["tree", "oak", "nature"], [40.0, 80.0, 40.0]),
    PEBBLE: ("Pebble", ["pebble", "rock", "nature"], [0.02, 0.01, 0.02]),
}


def glb(document: dict[str, Any] | None = None) -> bytes:
    """A binary glTF 2.0 file: a JSON chunk (an empty scene's, or `document`) and a four-byte binary chunk."""
    words = json.dumps(document or {"asset": {"version": "2.0"}, "buffers": [{"byteLength": 4}]}).encode()
    words += b" " * (-len(words) % 4)
    body = struct.pack("<II", len(words), 0x4E4F534A) + words + struct.pack("<II", 4, 0x004E4942) + b"\0\0\0\0"
    return b"glTF" + struct.pack("<II", 2, 12 + len(body)) + body


WEBP = b"RIFF" + struct.pack("<I", 12) + b"WEBPVP8L" + b"\0" * 4


def staging(folder: Path, pieces: dict[str, tuple[str, list[str], list[float]]] | None = None, **changes: Any) -> Path:
    """A staging folder as builder tooling leaves one: each piece's model and picture at its id's path, and the index.

    `changes` replaces a piece's fields in the index by id (`{OAK: {"file": ...}}` as `changes={...}`).
    """
    assets = []
    for asset_id, (name, tags, size) in (pieces or PIECES).items():
        model = glb()
        (folder / asset_id).parent.mkdir(parents=True, exist_ok=True)
        (folder / f"{asset_id}.glb").write_bytes(model)
        (folder / f"{asset_id}.webp").write_bytes(WEBP)
        asset = {
            "id": asset_id, "pack": asset_id.rsplit("/", 1)[0], "kind": "model", "name": name, "tags": tags,
            "file": f"{asset_id}.glb", "thumb": f"{asset_id}.webp", "bytes": len(model), "triangles": 12, "size": size,
        }
        assets.append({**asset, **changes.get("changes", {}).get(asset_id, {})})
    (folder / "index.json").write_text(json.dumps({"packs": changes.get("packs", PACKS), "assets": assets}))
    return folder


def shelf(studio: Any, tmp_path: Path) -> dict[str, int]:
    """Publish the three pieces onto the stand-in's shelf, as the operator's publish does."""
    return catalog.publish(studio.store, staging(tmp_path / "staging"), say=lambda _: None)


def items(client: Any, **params: Any) -> dict[str, Any]:
    response = client.get("/v1/catalog", headers=auth("alice-token"), params=params)
    assert response.status_code == 200, response.text
    return response.json()


def add(client: Any, project_id: str, asset_id: str, place: bool = False, token: str = "alice-token") -> Any:
    return client.post(f"/v1/projects/{project_id}/catalog", headers=auth(token), json={"id": asset_id, "place": place})


def test_the_shelf_is_found_by_words_and_their_starts_and_listed_by_pack_then_name_with_addresses_anyone_reads(studio, tmp_path):
    client = studio.client
    assert client.get("/v1/catalog").status_code == 401, "only someone signed in reads the shelf"
    assert items(client) == {"items": [], "total": 0, "packs": []}, "an empty catalog is a page with nothing on it"
    shelf(studio, tmp_path)

    listed = items(client)
    assert [item["id"] for item in listed["items"]] == [BUILDING, PEBBLE, OAK], "by pack name, then name"
    assert listed["total"] == 3 and [(pack["id"], pack["count"]) for pack in listed["packs"]] == [(CITY, 1), (FOREST, 2)]
    first = listed["items"][0]
    assert set(first) == {"id", "kind", "name", "pack", "pack_name", "source", "tags", "thumb", "file", "triangles", "size"}
    assert first["thumb"] == f"https://storage.example.test/public/catalog/{BUILDING}.webp" and first["file"].endswith(f"{BUILDING}.glb")
    assert first["pack_name"] == "City Kit (Commercial)" and first["source"] == "kenney" and first["size"] == [2.0, 3.1, 2.0]

    assert [item["id"] for item in items(client, q="buildi")["items"]] == [BUILDING], "a partial word finds the start of one"
    assert [item["id"] for item in items(client, q="nature")["items"]] == [PEBBLE, OAK], "a tag finds its pieces"
    assert [item["id"] for item in items(client, q="forest")["items"]] == [PEBBLE, OAK], "and so does a pack's name"
    narrowed = items(client, q="nature", pack=FOREST, limit=1, offset=1)
    assert [item["id"] for item in narrowed["items"]] == [OAK] and narrowed["total"] == 2
    assert items(client, q="spaceship")["items"] == []
    assert client.get("/v1/catalog", headers=auth("alice-token"), params={"limit": 61}).status_code == 422
    assert client.get("/v1/catalog", headers=auth("alice-token"), params={"q": "x" * 201}).status_code == 422


def test_an_add_copies_inside_storage_into_one_entry_that_says_where_it_came_from_and_a_second_add_gives_it_again(studio, tmp_path):
    client, store = studio.client, studio.store
    shelf(studio, tmp_path)
    film = new_project(client)
    uploads = dict(store.files)

    first = add(client, film["id"], BUILDING)
    assert first.status_code == 200, first.text
    entry = first.json()["entry"]
    assert first.json()["placed"] is None
    assert entry["section"] == catalog.SECTION and entry["name"] == "Building A" and entry["tag"] == "@building-a"
    assert "Ready-made" in entry["description"] and "Kenney" in entry["description"] and "CC0" in entry["description"]
    assert entry["metadata"]["catalog_id"] == BUILDING and entry["metadata"]["license"] == "CC0-1.0"
    assert entry["metadata"]["source_url"] == PACKS[0]["source_url"] and entry["metadata"]["bounds"] == [2.0, 3.1, 2.0]
    model, picture = entry["media"]
    assert (model["kind"], model["name"], picture["kind"], picture["name"]) == ("file", "building-a.glb", "image", "building-a.webp")
    assert entry["thumbnail_url"] == picture["url"] == picture["thumb_url"], "the catalog's picture is its own small picture"
    assert [(copied[0], copied[1], copied[2]) for copied in store.copies] == [
        ("catalog", f"{BUILDING}.glb", "library"), ("catalog", f"{BUILDING}.webp", "library")]
    assert all(to.startswith(f"{ALICE.id}/{film['id']}/{entry['id']}/") for *_, to in store.copies)
    assert set(store.files) - set(uploads) == {to for *_, to in store.copies}, "nothing was uploaded through the control plane"

    again = add(client, film["id"], BUILDING).json()["entry"]
    assert again["id"] == entry["id"] and len(store.copies) == 2, "the same piece is the same entry, copied once"
    library = client.get(f"/v1/projects/{film['id']}/library", headers=auth("alice-token")).json()
    assert [asset["id"] for asset in library["assets"]] == [entry["id"]] and catalog.SECTION in library["sections"]


def test_an_add_refuses_another_persons_project_and_any_piece_the_shelf_lacks_alike(studio, tmp_path):
    client = studio.client
    shelf(studio, tmp_path)
    film = new_project(client)
    for project_id, asset_id, token in (
        (film["id"], BUILDING, "bob-token"),
        (film["id"], f"{CITY}/no-such-piece", "alice-token"),
        (film["id"], "../../library/elsewhere", "alice-token"),
        (film["id"], "Kenney/City", "alice-token"),
    ):
        refused = add(client, project_id, asset_id, token=token)
        assert refused.status_code == 404, (asset_id, token, refused.text)
    assert studio.store.copies == [] and studio.store.tables["assets"] == {}


def test_a_piece_is_placed_only_where_asked_in_a_game_sized_to_its_model_ahead_of_the_start_and_beside_what_stands_there(studio, tmp_path):
    client = studio.client
    shelf(studio, tmp_path)
    film, quest = new_project(client), new_project(client, **THREE)

    elsewhere = add(client, film["id"], OAK, place=True)
    assert elsewhere.status_code == 200 and elsewhere.json()["placed"] is None, "a project that plays no game only keeps it"
    kept = add(client, quest["id"], OAK)
    assert kept.json()["placed"] is None and log_of(studio, quest["id"], "game") == [], "nothing is placed unless asked"

    placed = add(client, quest["id"], OAK, place=True).json()
    assert placed["placed"] == "tree-oak" and placed["entry"]["id"] == kept.json()["entry"]["id"]
    (manifest,) = log_of(studio, quest["id"], "game")
    thing = next(one for one in manifest["world"]["things"] if one["id"] == "tree-oak")
    assert thing["shape"] == game.prop()["shape"] and thing["size"] == [0.4, 0.8, 0.4], "a model in centimeters arrives at its size"
    assert thing["at"] == [0.0, 0.0, game.PLACE_AHEAD], "ahead of where the player starts"
    files = {file["name"]: file["path"] for file in manifest["files"]}
    assert files[thing["model"]].endswith("-tree-oak.glb") and files[thing["image"]].endswith("-tree-oak.webp")

    second = add(client, quest["id"], OAK, place=True).json()
    *_, after = log_of(studio, quest["id"], "game")
    oaks = [one for one in after["world"]["things"] if one["id"] in ("tree-oak", second["placed"])]
    assert second["placed"] != "tree-oak" and len(oaks) == 2 and oaks[0]["at"] != oaks[1]["at"], "a second stands beside the first"
    shown = client.get(f"/v1/projects/{quest['id']}/game", headers=auth("alice-token")).json()["game"]
    assert all(file["url"].startswith("https://storage.example.test/") for file in shown["files"])


def test_a_models_size_in_the_world_is_its_bounds_in_meters_scaled_evenly_only_far_out_of_range():
    assert catalog.world_size([2.0, 3.1, 2.0]) == [2.0, 3.1, 2.0], "meters, glTF's unit, as they are"
    assert catalog.world_size([40.0, 80.0, 40.0]) == [0.4, 0.8, 0.4], "centimeters, a hundredth"
    tall = catalog.world_size([10.0, 4000.0, 10.0])
    assert tall is not None and max(tall) == catalog.SIDE_RANGE[1] and tall[0] == tall[2] < 1, "too tall either way: to the range's end"
    small = catalog.world_size([0.02, 0.01, 0.02])
    assert small is not None and max(small) == catalog.SIDE_RANGE[0] and small[1] == pytest.approx(0.125), "a pebble does not vanish"
    flat = catalog.world_size([2.0, 0.0, 2.0])
    assert flat is not None and flat[1] > 0, "a flat piece keeps a thickness"
    for wrong in (None, [1, 2], [0, 0, 0], [1, -1, 1], ["1", 1, 1], [float("nan"), 1, 1]):
        assert catalog.world_size(wrong) is None, wrong


def test_the_agent_looks_on_the_shelf_and_adds_a_piece_into_its_game_and_says_nothing_of_cost(studio, tmp_path):
    client, model, store = studio.client, studio.model, studio.store
    shelf(studio, tmp_path)
    quest = new_project(client, **THREE)
    ledger = list(store.ledger)
    look, none, put = use("catalog_search", query="buildi"), use("catalog_search", query="spaceship"), use("catalog_add", id=BUILDING)
    model.script(reply(look, none), reply(put), reply(say("A ready-made building is in.")))
    message(client, quest["id"], "add a building")

    found = json.loads(tool_results(model.requests[1])[look["id"]]["content"])
    (piece,) = found["pieces"]
    assert piece["id"] == BUILDING and piece["size_m"] == [2.0, 3.1, 2.0] and "ready-made" in found["said"]
    assert "Nothing on the shelf" in tool_results(model.requests[1])[none["id"]]["content"]
    text = tool_results(model.requests[2])[put["id"]]["content"]
    text = text if isinstance(text, str) else " ".join(part.get("text", "") for part in text if part["type"] == "text")
    assert "@building-a" in text and "building-a" in text and "ready-made" in text.lower()
    *_, manifest = log_of(studio, quest["id"], "game")
    assert any(one["id"] == "building-a" and one["size"] == [2.0, 3.1, 2.0] for one in manifest["world"]["things"])
    assert any(event["asset"]["metadata"].get("catalog_id") == BUILDING for event in log_of(studio, quest["id"], "library"))
    words = json.dumps([tool_results(request) for request in model.requests[1:]]).lower()
    assert not any(word in words for word in ("credit", "price", "cost", "charge")), "the shelf never speaks of money"
    assert store.ledger == ledger, "and charges nothing"
    ends = ended(client, quest["id"])
    assert [end["ok"] for end in ends] == [True, True, True] and ends[-1]["media"], "the conversation shows what came in"


def test_the_agent_keeps_a_piece_in_the_library_alone_where_the_project_plays_no_game(studio, tmp_path):
    client, model = studio.client, studio.model
    shelf(studio, tmp_path)
    film = new_project(client)
    put = use("catalog_add", id=OAK, thing={"at": [1, 0, 1]})
    model.script(reply(put), reply(say("Kept.")))
    message(client, film["id"], "keep an oak")
    text = tool_results(model.requests[1])[put["id"]]["content"]
    assert "@tree-oak" in text and "plays no game" in text and log_of(studio, film["id"], "game") == []


def test_a_piece_added_while_a_prop_is_built_stays_in_the_world_once_the_build_ends(studio, fal_catalog, monkeypatch, tmp_path):
    client, model, sessions = studio.client, studio.model, studio.sessions
    shelf(studio, tmp_path)
    quest = new_project(client, **THREE)
    picture_entry(studio, quest["id"], "@cat-statue", "Cat statue")
    keep = studio.agent.keep
    added: list[dict[str, Any]] = []

    def meanwhile(*arguments: Any, **named: Any) -> Any:
        # The person adds a piece from the shelf while the prop's model is being kept
        added.append(sessions.add_from_catalog(ALICE, quest["id"], BUILDING, True))
        return keep(*arguments, **named)

    monkeypatch.setattr(studio.agent, "keep", meanwhile)
    model.script(reply(use("game_prop", image="@cat-statue", thing={"at": [-8.5, 0, 5]})), reply(say("A cat.")))
    message(client, quest["id"], "a cat statue")
    assert fal_catalog.runs and fal_catalog.runs[0][0] == PROP and added and added[0]["placed"] == "building-a"
    rows = sorted(studio.store.tables["project_events"].values(), key=lambda row: row["id"])
    games = [row for row in rows if row["project_id"] == quest["id"] and row["kind"] == "game"]
    building_turn, piece, built = games[-3:]
    assert piece["turn_id"] == building_turn["turn_id"], "the piece's change carries the turn whose build is under way"
    things = {one["id"]: one for one in built["data"]["world"]["things"]}
    assert "building-a" in things, "the build's end keeps the piece added meanwhile"
    assert things["cat-statue"]["model"].endswith(".glb") and "failed" not in things["cat-statue"]


def test_a_publish_runs_again_to_the_same_shelf_and_removes_what_its_packs_no_longer_list(studio, tmp_path):
    store = studio.store
    assert shelf(studio, tmp_path) == {"packs": 2, "pieces": 3, "files": 6, "removed": 0}
    assert set(store.buckets["catalog"]) == {f"{piece}{ending}" for piece in PIECES for ending in (".glb", ".webp")}
    assert store.buckets["catalog"][f"{OAK}.glb"][1] == catalog.MODEL_TYPE and store.buckets["catalog"][f"{OAK}.webp"][1] == catalog.THUMB_TYPE
    rows = json.dumps(store.tables["catalog_assets"], sort_keys=True, default=str)
    assert shelf(studio, tmp_path)["removed"] == 0
    again = json.dumps(store.tables["catalog_assets"], sort_keys=True, default=str)
    assert json.loads(again).keys() == json.loads(rows).keys(), "a publish run again leaves the same shelf"

    fewer = {piece: spec for piece, spec in PIECES.items() if piece != PEBBLE}
    said = catalog.publish(store, staging(tmp_path / "fewer", fewer), say=lambda _: None)
    assert said["removed"] == 1 and set(store.tables["catalog_assets"]) == {BUILDING, OAK}


def test_a_publish_checks_the_whole_folder_before_it_uploads_anything(studio, tmp_path):
    store = studio.store
    outside = tmp_path / "outside.glb"
    outside.write_bytes(glb())
    folder = staging(tmp_path / "staging")
    (folder / FOREST / "escape.glb").symlink_to(outside)
    (folder / f"{CITY}/draco.glb").write_bytes(glb({"asset": {"version": "2.0"}, "extensionsRequired": ["KHR_draco_mesh_compression"]}))
    (folder / f"{CITY}/linked.glb").write_bytes(glb({"asset": {"version": "2.0"}, "buffers": [{"uri": "https://elsewhere.test/a.bin"}]}))
    (folder / f"{CITY}/fake.webp").write_bytes(b"\x89PNG not a webp")
    sizes = {name: (folder / f"{CITY}/{name}.glb").stat().st_size for name in ("draco", "linked")}
    staging(folder, changes={
        OAK: {"file": f"{FOREST}/escape.glb"},
        PEBBLE: {"file": "../outside.glb"},
        BUILDING: {"thumb": f"{CITY}/fake.webp"},
    }, packs=[*PACKS, {**PACKS[0], "id": "kenney/attributed", "license": "CC-BY-4.0"}])
    index = json.loads((folder / "index.json").read_text())
    index["assets"] += [
        {**index["assets"][0], "id": f"{CITY}/draco", "file": f"{CITY}/draco.glb", "thumb": f"{BUILDING}.webp", "bytes": sizes["draco"]},
        {**index["assets"][0], "id": f"{CITY}/linked", "file": f"{CITY}/linked.glb", "thumb": f"{BUILDING}.webp", "bytes": sizes["linked"]},
        {**index["assets"][0], "id": f"{CITY}/huge", "bytes": catalog.MODEL_BYTES + 1},
        {**index["assets"][0], "id": "kenney/other-pack/piece"},
        {**index["assets"][1], "id": f"{FOREST}/Bad Name"},
        index["assets"][1],
    ]
    (folder / "index.json").write_text(json.dumps(index))
    with pytest.raises(catalog.Unpublishable) as raised:
        catalog.publish(store, folder, say=lambda _: None)
    said = raised.value.problems
    for expected in (
        "license 'CC-BY-4.0'", f"piece {OAK}: file {FOREST}/escape.glb is no file inside the staging folder",
        f"piece {PEBBLE}: file is not a path", f"piece {BUILDING}: thumb {CITY}/fake.webp is not a WebP picture",
        "needs a decoder the game does not run (KHR_draco_mesh_compression)", "names a file outside itself (buffers)",
        f"piece {CITY}/huge has no size in bytes", "piece kenney/other-pack/piece is not of a pack the index lists",
        "piece 'kaykit/forest/Bad Name' has no id", f"piece {OAK} is listed twice",
    ):
        assert any(expected in problem for problem in said), (expected, said)
    assert store.buckets == {} and store.tables["catalog_assets"] == {} and store.tables["catalog_packs"] == {}, "nothing was uploaded"
    with pytest.raises(catalog.Unpublishable, match="does not read"):
        catalog.publish(store, tmp_path, say=lambda _: None)


def test_the_store_copies_inside_storage_upserts_in_one_request_and_reads_public_files_without_a_signature():
    seen: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=[] if request.url.path.startswith("/rest/") else {"Key": "library/u/p/a.glb"})

    store = Store("https://project.example.test", "sb_secret_key")
    store.http = httpx.Client(base_url="https://project.example.test", headers=store.http.headers, transport=httpx.MockTransport(answer))
    store.copy("catalog", "kenney/city-kit/a.glb", "library", "u/p/e/1-a.glb")
    assert seen[-1].url.path == "/storage/v1/object/copy" and json.loads(seen[-1].content) == {
        "bucketId": "catalog", "sourceKey": "kenney/city-kit/a.glb", "destinationBucket": "library", "destinationKey": "u/p/e/1-a.glb"}
    assert store.public_url("catalog", "kenney/city kit/a.glb") == "https://project.example.test/storage/v1/object/public/catalog/kenney/city%20kit/a.glb"
    store.upsert_many("catalog_assets", [{"id": "a"}, {"id": "b"}], "id")
    assert seen[-1].url.params["on_conflict"] == "id" and json.loads(seen[-1].content) == [{"id": "a"}, {"id": "b"}]
    assert seen[-1].headers["prefer"] == "resolution=merge-duplicates,return=minimal"
    catalog.held(store, {"id": "p"}, BUILDING)
    assert seen[-1].url.params["metadata->>catalog_id"] == f"eq.{BUILDING}", "a piece's entry is found by its id in the metadata"
