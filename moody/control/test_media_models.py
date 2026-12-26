"""`media_models`: the list of models a person chooses from, who makes a call that names none, and what the page reads."""

from __future__ import annotations

import time
from types import SimpleNamespace

import pytest

import media_models
from generation import VIDEO_PRESETS, CatalogUnreachable, Fal, Unfit, endpoint_input
from media_models import Need, Offer, settle
from scripted_fal import ENDPOINTS, KLING, KLING_WORDS, ScriptedFal, TEXT_TO_IMAGE
from test_api import auth, events, new_project, studio

__all__ = ["studio"]


def client() -> tuple[Fal, ScriptedFal]:
    scripted = ScriptedFal()
    return Fal("fal-key-that-never-shows", transport=scripted.transport), scripted


def test_the_list_leads_with_the_presets_and_names_no_model_twice_and_no_provider():
    fal, _ = client()
    answer = media_models.listing(fal)
    for made, kind in answer.items():
        rows = kind["models"]
        assert rows[0]["id"] == kind["default"], made
        names = [row["name"] for row in rows]
        assert len(names) == len(set(names)) and not any("fal" in name.lower() for name in names), names
        assert not any(row["id"] in (KLING, KLING_WORDS) for row in rows), "a preset's family is not listed again"
    assert [row["id"] for row in answer["video"]["models"][:3]] == ["kling-draft", "kling", "happy-wan"]


def test_the_list_is_the_presets_where_the_catalog_cannot_be_read():
    answer = media_models.listing(None)
    assert all(row["featured"] for kind in answer.values() for row in kind["models"])
    assert [row["id"] for row in answer["video"]["models"]] == ["kling-draft", "kling", "happy-wan", "standard", "fast", "long"]


def test_a_call_that_names_no_model_goes_to_the_persons_then_moodys_then_the_one_that_takes_it():
    first = settle(None, "", Need("video", film=True, seconds=10, pictures=3))
    assert (first.offer.id, first.resolution, first.line) == ("kling-draft", "480p", "")
    assert settle(None, "kling", Need("video", film=True, pictures=3)).offer.id == "kling"
    for need in (Need("video", film=True, pictures=10), Need("video", film=True, sounds=1), Need("video", film=True, clips=1),
                 Need("video", film=True, silent=True)):
        made = settle(None, "", need)
        assert made.offer.id == "happy-wan" and "so Happy Wan makes this one" in made.line, need
    with pytest.raises(Unfit, match="No model here can make this"):
        settle(None, "", Need("video", film=True, seconds=60))


def test_a_resolution_the_model_lacks_keeps_the_model_and_is_said():
    made = settle(None, "", Need("video", resolution="1080p"))
    assert (made.offer.id, made.resolution) == ("kling-draft", "480p") and "finish_draft" in made.line


def test_a_persons_saved_id_is_text_that_is_held_to_its_form():
    assert not media_models.well_formed("https://evil.example/x", "video")
    assert not media_models.well_formed("best", "video")
    assert media_models.well_formed("", "video") and media_models.well_formed("kling/v4/text-to-video", "video")
    assert settle(None, "../../x", Need("video")).offer.id == "kling-draft"


def test_a_choice_is_saved_only_where_the_catalog_can_run_it():
    fal, _ = client()
    assert media_models.check(fal, "image", TEXT_TO_IMAGE) is None
    assert media_models.check(fal, "video", "kling") is None
    assert media_models.check(fal, "video", "nobody/nothing") == media_models.GONE
    assert media_models.check(None, "video", "nobody/nothing") == media_models.UNREAD


def test_an_offer_comes_back_from_a_cards_entry_as_it_went_and_an_old_entry_takes_its_presets_limits():
    offer = media_models.preset_offer("kling-draft")
    assert Offer.from_data(offer.as_data()) == offer
    old = Offer.from_data({"id": "cinematic", "label": "Cinematic", "seconds": [2, 45], "resolutions": ["720p"]})
    assert old.pictures == VIDEO_PRESETS["happy-wan"].most["image"] and old.silent


def test_the_state_tells_the_model_and_its_limits():
    video, image = media_models.chosen_lines(None, {})
    assert "Kling 4.5 draft (Moody's choice)" in video and "up to 9 pictures" in video and "finish_draft" in video
    assert "Nano Banana 2" in image
    assert "the person's choice" in media_models.chosen_lines(None, {"video_model": "happy-wan"})[0]


def test_a_line_for_the_page_names_models_and_never_the_provider_or_its_links():
    said = media_models.shown("fal said fal-ai/veo3.1/fast failed; see https://docs.fal.ai/errors#x. A fall stays a fall.")
    assert "fal-ai" not in said and "http" not in said and "Veo 3.1 Fast" in said
    assert said.startswith("The model said") and said.endswith("A fall stays a fall.")
    assert media_models.shown(said) == said


def test_the_pages_line_leaves_a_persons_repositories_folders_and_files_as_they_are():
    for line in (
        "Cloned openai/whisper", "Linked meta/llama to the project", "Read google/fonts", "Wrote wan/notes.md",
        "Opened heygen/index.html", "Edited google/edit/page.html", "Saved topaz/falls.png", "Pushed to me/fal-tools",
    ):
        assert media_models.shown(line) == line


def test_the_pages_line_says_no_id_no_provider_and_leaves_no_hole_where_a_link_was():
    assert media_models.shown("fal did not answer.") == "The model service did not answer."
    assert media_models.shown("fal has no price for kling/v4/text-to-video") == "The model service has no price for Kling 4"
    assert media_models.shown("Running a FAL model on fal") == "Running a model"
    assert media_models.shown("Searching fal models on fal.ai.") == "Searching models."
    assert media_models.shown("https://v3.fal.media/files/a.png is ready.") == "The file is ready."
    assert media_models.shown("Ran fal-ai/veo3.1 and bytedance/seedream/v5.5/edit") == "Ran Veo 3.1 and Seedream 5.5"


def test_a_thought_that_names_the_provider_before_a_noun_reads_without_it():
    for thought, said in (
        ("which would keep the native quality, and I'll look up which fal model does that.",
         "which would keep the native quality, and I'll look up which model does that."),
        ("how to mix the audio: a fal ffmpeg compose or merge-audios call could do it",
         "how to mix the audio: a ffmpeg compose or merge-audios call could do it"),
        ("and searching fal's models for an audio-mixing endpoint.",
         "and searching the model service's models for an audio-mixing endpoint."),
        ("I'll go with the fal_run route. A fal_run costs less, and the FAL_KEY is set for the fal_models call.",
         "I'll go with the model run route. A model run costs less, "
         "and the service key is set for the model search call."),
        ("Which fal endpoint id takes audio?", "Which model id takes audio?"),
        ("I'd use a fal-ai model for my fal call.", "I'd use a model for my call."),
        ("It keeps a fal-hosted copy.", "It keeps a hosted copy."),
        ("The error says 'fal' and nothing more.", "The error says 'the model service' and nothing more."),
        ("The fal queue is slow, so I'll try another fal endpoint.", "The queue is slow, so I'll try another model."),
    ):
        assert media_models.shown(thought) == said
    kept = "That is false: the falcon shot in src/fal/client.py stays."
    assert media_models.shown(kept) == kept


def test_a_long_run_of_blanks_or_of_links_is_read_at_once():
    for text in (" " * 40_000, "https://" * 5_000):
        began = time.monotonic()
        media_models.shown(text)
        assert time.monotonic() - began < 1, text[:8]


def test_a_log_read_back_says_no_provider_in_thoughts_or_model_calls_and_keeps_what_it_holds(studio: SimpleNamespace):
    film = new_project(studio.client)
    words, clean = "I'll look up which fal model does that.", "I'll look up which model does that."
    title = "Running fal-ai/kling-video/v3/pro/image-to-video"
    stored = [
        ("thinking", {"text": words, "block": "m:0"}),
        ("thinking", {"text": words, "block": "m:1", "partial": True}),
        ("thinking", {"text": words, "agent_id": "a1"}),
        ("tool_start", {"call_id": "c1", "tool": "fal_run", "title": title}),
        ("text", {"text": words, "block": "m:2"}),
        ("tool_start", {"call_id": "c2", "tool": "read_file", "title": "Reading src/fal/client.py"}),
    ]
    for kind, data in stored:
        row = {"project_id": film["id"], "turn_id": None, "kind": kind, "data": dict(data)}
        studio.store.insert("project_events", row)

    read = [event["data"] for event in events(studio.client, film["id"])["events"]]
    path = f"/v1/projects/{film['id']}/events"
    before = studio.client.get(path, headers=auth("alice-token"), params={"before": 10**9})
    assert [event["data"] for event in before.json()["events"]] == read
    assert [data["text"] for data in read[:3]] == [clean] * 3 and "fal" not in read[3]["title"].lower(), read
    assert read[4:] == [data for _, data in stored[4:]]
    assert [row["data"] for row in studio.store.tables["project_events"].values()] == [data for _, data in stored]


def test_a_person_reads_the_list_and_saves_a_model_that_can_run_here_and_no_other(studio: SimpleNamespace):
    scripted = ScriptedFal()
    studio.sessions.fal_client = Fal("fal-key-that-never-shows", transport=scripted.transport)
    client = studio.client
    assert client.get("/v1/media/models").status_code == 401
    listed = client.get("/v1/media/models", headers=auth("alice-token")).json()
    assert listed["video"]["default"] == "kling-draft" and listed["image"]["default"] == "nano-banana-2"

    def change(settings: dict) -> tuple[int, dict]:
        answer = client.patch("/v1/me", headers=auth("alice-token"), json={"settings": settings})
        return answer.status_code, answer.json()

    status, me = change({"video_model": "happy-wan", "image_model": TEXT_TO_IMAGE})
    assert status == 200 and (me["settings"]["video_model"], me["settings"]["image_model"]) == ("happy-wan", TEXT_TO_IMAGE)
    status, refused = change({"video_model": "nobody/nothing"})
    assert status == 400 and refused["detail"] == media_models.GONE
    status, refused = change({"video_model": "best"})
    assert status == 400 and "GET /v1/media/models" in refused["detail"]
    status, me = change({"video_model": None})
    assert status == 200 and me["settings"]["video_model"] == "" and me["settings"]["image_model"] == TEXT_TO_IMAGE


def listed(monkeypatch: pytest.MonkeyPatch, endpoint: str, category: str, inputs: dict, required: tuple = ("prompt",)) -> None:
    """Add a video endpoint to the stand-in's catalog for one test."""
    monkeypatch.setitem(ENDPOINTS, endpoint, {
        "entry": (endpoint, category, "A video model.", "active"), "price": (0.1, "seconds"),
        "schema": ({"prompt": {"type": "string"}, **inputs}, list(required), {"video": {"$ref": "#/components/schemas/File"}}),
    })


PICTURE = {"image_url": {"type": "string"}}
SPELLED = {"duration": {"type": "string", "enum": ["4s", "6s", "8s"], "default": "8s"}}


def test_a_choice_is_saved_by_its_schema_alone_and_one_that_cannot_run_from_a_call_is_not(monkeypatch: pytest.MonkeyPatch):
    listed(monkeypatch, "fal-ai/tuned/text-to-video", "text-to-video", {**SPELLED, "finetune_id": {"type": "string"}},
           ("prompt", "finetune_id"))
    listed(monkeypatch, "fal-ai/spelled/text-to-video", "text-to-video", SPELLED)
    fal, _ = client()

    def refused(endpoint: str) -> None:
        raise CatalogUnreachable("the pricing service is refusing")

    monkeypatch.setattr(fal, "price", refused)
    assert media_models.check(fal, "video", "fal-ai/spelled/text-to-video") is None, "no price is asked"
    assert media_models.check(fal, "video", "fal-ai/tuned/text-to-video") == media_models.GONE
    made = settle(fal, "fal-ai/tuned/text-to-video", Need("video"))
    assert made.offer.id == "kling-draft" and "cannot run here" in made.line


def test_a_length_is_sent_as_the_schema_writes_it_and_the_next_one_made_is_used_and_said(monkeypatch: pytest.MonkeyPatch):
    listed(monkeypatch, "fal-ai/spelled/text-to-video", "text-to-video", SPELLED)
    listed(monkeypatch, "fal-ai/plain/text-to-video", "text-to-video",
           {"duration": {"type": "string", "enum": ["5", "10"], "default": "5"}})
    fal, _ = client()
    for endpoint, asked, sent in (("fal-ai/spelled/text-to-video", 6, "6s"), ("fal-ai/plain/text-to-video", 10, "10")):
        assert endpoint_input(fal.schema(endpoint), "A dog.", {}, {"duration_seconds": asked}, None)["duration"] == sent
    made = settle(fal, "fal-ai/spelled/text-to-video", Need("video", seconds=5))
    assert made.offer.id == "fal-ai/spelled/text-to-video" and made.seconds == 6
    assert made.line.endswith("makes 4, 6, or 8 seconds, so this one is 6 seconds.")
    assert settle(fal, "fal-ai/spelled/text-to-video", Need("video", seconds=2)).line.endswith("makes at least 4 seconds, so this one is 4 seconds.")
    assert "makes at most 8 seconds" in settle(fal, "fal-ai/spelled/text-to-video", Need("video", seconds=9)).line
    assert Offer.from_data(made.offer.as_data()) == made.offer
    assert "4, 6, or 8 seconds" in media_models.chosen_lines(fal, {"video_model": "fal-ai/spelled/text-to-video"})[0]
    short = settle(None, "", Need("video", seconds=1))
    assert short.offer.id == "kling-draft" and short.seconds == 3 and settle(None, "", Need("video")).seconds is None


def test_one_picture_goes_to_the_one_picture_endpoint_where_the_other_takes_it_in_a_form_not_filled(monkeypatch: pytest.MonkeyPatch):
    listed(monkeypatch, "fal-ai/opener/text-to-video", "text-to-video", {})
    listed(monkeypatch, "fal-ai/opener/image-to-video", "image-to-video", PICTURE, ("prompt", "image_url"))
    listed(monkeypatch, "fal-ai/opener/reference-to-video", "image-to-video", {"elements": {"type": "array", "items": {"type": "object"}}},
           ("prompt", "elements"))
    fal, _ = client()
    own = "fal-ai/opener/text-to-video"
    made = settle(fal, own, Need("video", pictures=1))
    assert made.offer.id == "fal-ai/opener/image-to-video" and not made.line
    assert "one picture, which it opens on" in media_models.chosen_lines(fal, {"video_model": own})[0]
    assert "keeps the picture's own shape" in settle(fal, own, Need("video", pictures=1, shape="9:16")).line
    assert "takes one picture at most" in settle(fal, own, Need("video", pictures=3)).line
    assert "has no switch for its sound" in settle(fal, own, Need("video", silent=True)).line
    assert "sound" not in media_models.chosen_lines(fal, {"video_model": own})[0].split("made with it:")[1].replace("sounds", "")


def test_a_family_that_does_not_run_from_words_says_so_and_states_no_number_it_was_not_told(monkeypatch: pytest.MonkeyPatch):
    listed(monkeypatch, "fal-ai/gathered/reference-to-video", "image-to-video",
           {**SPELLED, "image_urls": {"type": "array", "items": {"type": "string"}}}, ("prompt", "image_urls"))
    fal, _ = client()
    rows = {row["id"]: row for row in media_models.listing(fal)["video"]["models"]}
    assert rows["fal-ai/gathered/reference-to-video"]["note"] == "Starts from pictures"
    assert media_models.check(fal, "video", "fal-ai/gathered/reference-to-video") is None
    line = media_models.chosen_lines(fal, {"video_model": "fal-ai/gathered/reference-to-video"})[0]
    assert "several pictures as references" in line and "30" not in line


def test_the_two_families_that_cannot_run_from_words_are_left_out():
    assert {"fal-ai/flux-pro/v1.1-ultra-finetuned", "fal-ai/illusion-diffusion"} <= media_models.LEFT_OUT
