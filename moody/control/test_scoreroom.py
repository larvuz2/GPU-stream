# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""The Score Room as the control plane and its skill know it: an app of the person's browser alone, and the commands both name."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

import agent_browser
import browser
from service import BROWSER_TIER, Catalog, Refused, User, machine_of
from definitions import read_skills, skills_directory
from test_api import Tab, message, new_project, reply, say, start_engine, studio, tool_results, use  # noqa: F401

MOODY = Path(__file__).resolve().parents[1]
CATALOG = Catalog(MOODY / "catalog.json")
SKILL = MOODY / "skills" / "scoreroom"
MOODS = MOODY / "web" / "src" / "engines" / "scoreroom" / "moods.json"
FILM_MOODS = MOODS.with_name("moods-film.json")
PAGE = MOODY / "web" / "src" / "engines" / "scoreroom"

# The names the program's own tool list holds (`window.ambientLive`). A command the skill or a mood names must be one of
# these or one of the page's (`page_commands`); regenerate the list from the built program when it is updated.
PROGRAM_COMMANDS = frozenset("""
    add_chain add_cue add_effect add_strokes add_visual answer_loop_offer answer_piece ask_app_permission
    audition_effect_preset audition_instrument audition_instrument_preset audition_patch audition_sound audition_tuning
    bend_note capture_scene clean_sound clear_local_sounds clear_strokes copy_shared_session create_sound deal_hand
    delete_effect_preset delete_instrument delete_kept_export delete_library_sound delete_patch delete_saved_session
    delete_sound delete_take delete_visual_look drop_sketches duplicate_strokes edit_instrument_sounds edit_scene edit_span
    erase_span export_audio export_instrument fill_sketch find_tools freeze_moment generate_chords generate_sound
    get_audio_output get_channel get_chords get_device get_guide get_hand get_kept_exports get_live_input get_map get_midi_map
    get_mix get_notes get_patch get_perform get_performance get_picks get_plugins get_published get_push get_sound
    get_soundcloud get_state get_stations get_visual_sync get_visuals go_to_marker go_to_scene import_instrument invite_person
    keep_answer keep_cleaned keep_frozen keep_grains keep_moment keep_played keep_sung keep_tape lay_pedal lift_pedal
    list_devices list_instruments list_local_folders list_note_makers list_packs list_patches list_proposals
    list_saved_sessions list_sketches list_sounds list_stroke_passes list_stroke_ways list_strokes list_tunings
    list_visual_looks list_visual_presets list_visual_styles listen load_chain load_instrument load_preset map_control
    map_midi_control map_voice measure_latency measure_patch merge_channels merge_strokes move_effect new_session note_off
    note_on open_device_window open_grains open_session open_session_file open_window play_cue play_grains play_notes
    play_stroke_pass propose_strokes pull_instrument randomize_visual redo remove_cue remove_effect remove_knob_lfo
    remove_local_folder remove_marker remove_scene remove_strokes remove_visual rename_instrument render_audio_preview
    replace_effect reset_peaks reset_performance resolve_proposals sample_instrument save_chain save_effect_preset
    save_kept_export save_now save_preset save_session save_session_file save_sound_to_library save_take save_visual_look
    scan_plugins scatter_hand scrub_grains seek select_span select_stroke set_account_name set_age set_agent_key
    set_agent_model set_app_update set_audio_output set_brush set_channel_mix set_chords set_clean set_control set_depth
    set_desk set_dial set_glass set_hand set_input_source set_instrument set_instrument_params set_keep_exports
    set_keep_source set_knob_lfo set_layout set_length set_link set_live_input set_loop set_loop_brace set_map_mode set_marker
    set_note_maker set_outside_agent set_paint_tool set_pass set_perform_options set_plate_look set_play_tools
    set_plugin_buffer set_published set_push set_realign set_record_mode set_recording set_second_input set_seed set_sing
    set_sound_in set_sound_mix set_soundcloud set_starred set_start set_station set_strip_tools set_stroke_chords
    set_stroke_stay set_stroke_way set_tape_speed set_tempo set_theme set_time set_timeline_view set_transport set_tuning
    set_vibe set_visual_look set_watched_folder settle_newer_save shadow_playing share_session show_channel show_prompt
    show_visuals sketch_sound split_channel split_strokes start_audio stop_audition stop_plugin_scan swap_chord sync_session
    take_catch tape_reel undo unmap_control unmap_midi_control unmap_voice unpublish_piece update_effect update_sound
    update_strokes update_visual upload_to_soundcloud vary_strokes walk_catch
""".split())


def page_commands() -> set[str]:
    """The commands the Score Room page and its parts add, as their sources declare them, with the engine verbs it answers."""
    sources = "\n".join(source.read_text() for source in sorted(PAGE.glob("*.ts")))
    declared = set(re.findall(r"command\(\s*'([a-zA-Z_]+\.[a-zA-Z_.]+)'", sources))
    return declared | {"engine.commands", "engine.describe", "engine.guide", "engine.execute", "engine.run"}


def named_in(text: str) -> set[str]:
    """The commands a document of the skill names: those written with their arguments, or as a step's `call`."""
    written = re.findall(r"(?<![\w./\"$-])([a-z]+(?:[_.][a-zA-Z]+)+)\s+\{", text)
    return set(written) | set(re.findall(r'"call": "([a-zA-Z_.]+)"', text))


def test_every_command_the_skill_names_is_one_the_score_room_has():
    known = PROGRAM_COMMANDS | page_commands()
    named: set[str] = set()
    for document in sorted(SKILL.rglob("*.md")):
        found = named_in(document.read_text())
        assert found <= known, f"{document.name} names what the Score Room has not: {sorted(found - known)}"
        named |= found
    assert {"mood.paint", "engine.run", "score.render", "create_sound", "add_strokes"} <= named, "the check reads the documents"


def test_every_mood_is_painted_with_commands_there_are_and_names_only_what_it_has_kept():
    moods = json.loads(MOODS.read_text())
    assert len(moods) == 12 and len({mood["id"] for mood in moods}) == 12
    guide = (SKILL / "references" / "palettes.md").read_text()
    for mood in moods:
        assert f"`{mood['id']}`" in guide and len(mood["line"]) < 45, mood["id"]
        kept: set[str] = set()
        for step in mood["steps"]:
            assert step["call"] in PROGRAM_COMMANDS, (mood["id"], step["call"])
            used = set(re.findall(r'"\$([A-Za-z0-9_-]+)"', json.dumps(step["args"])))
            assert used <= kept, f"{mood['id']} names {sorted(used - kept)} before keeping it"
            if "as" in step:
                kept.add(step["as"])


def test_the_skill_names_every_mood_and_says_how_many_there_are():
    moods = [*json.loads(MOODS.read_text()), *json.loads(FILM_MOODS.read_text())]
    guide = (SKILL / "references" / "palettes.md").read_text()
    assert set(re.findall(r"^\| `([a-z-]+)` \|", guide, re.MULTILINE)) == {mood["id"] for mood in moods}
    assert len(moods) == 24
    for text in (SKILL / "SKILL.md", SKILL / "references" / "commands.md"):
        assert "twenty-four moods" in " ".join(text.read_text().split()), text.name


def test_the_catalog_runs_the_score_room_in_the_browser_alone_and_offers_it_for_film_and_music():
    app = CATALOG.apps["scoreroom"]
    assert app["machine"] is False and app["browser"]["version"]
    assert "scoreroom" in CATALOG.tab_only_apps and "soundcraft" not in CATALOG.tab_only_apps
    engines = {d["id"]: d.get("engines", []) for d in CATALOG.data["disciplines"]}
    assert all("scoreroom" in engines[d] for d in ("media", "music", "animation"))
    assert engines["music"].index("soundcraft") < engines["music"].index("scoreroom"), "SoundCraft stays first"
    assert "scoreroom" in browser.MEASURED and "scoreroom" in {skill.name for skill in read_skills(skills_directory())}


@pytest.mark.parametrize("entry", [{"machine": "no"}, {"machine": False}])
def test_an_app_that_runs_on_no_machine_says_so_truly_and_has_a_browser_build(entry):
    with pytest.raises(ValueError):
        machine_of({"id": "x", **entry})


def test_no_machine_is_started_for_the_score_room(studio):  # noqa: F811
    with pytest.raises(Refused, match=f"tier {BROWSER_TIER}"):
        studio.sessions.startable(User("alice", "alice@example.test"), "scoreroom", "cpu", "us")


@pytest.mark.parametrize("tier", [BROWSER_TIER, "cpu", "t4"])
def test_a_start_of_the_score_room_on_any_tier_opens_it_in_the_persons_tab(studio, tier):  # noqa: F811
    client, model, launcher = studio.client, studio.model, studio.launcher
    film = new_project(client, discipline="music", format="Song")
    Tab(studio, film["id"], app="scoreroom")
    started = use("engine_start", app="scoreroom", tier=tier)
    model.script(reply(started), reply(say("The Score Room is open in your tab.")))
    message(client, film["id"], "Score it with me")

    opened = json.loads(tool_results(model.requests[1])[started["id"]]["content"])
    assert opened["id"] == "browser:scoreroom" and opened["tier"] == BROWSER_TIER and browser.MEASURED["scoreroom"] in opened["note"]
    assert ("in the person's browser alone" in opened["note"]) == (tier != BROWSER_TIER)
    assert not launcher.started and not studio.store.sessions
    system = json.dumps(model.requests[0]["system"])
    assert "in their tab alone" in system and browser.MEASURED["scoreroom"] not in system, "the prompt stays short"


def test_nothing_is_sent_to_the_score_room_and_a_shell_is_refused_in_words_that_say_what_works(studio):  # noqa: F811
    client, model = studio.client, studio.model
    film = new_project(client)
    machine = start_engine(studio, film["id"])
    Tab(studio, film["id"], app="scoreroom")
    sent = use("engine_send", from_engine_id=machine["id"], to_engine_id="browser:scoreroom")
    shell = use("engine_exec", engine_id="browser:scoreroom", command="ls")
    model.script(reply(use("engine_start", app="scoreroom", tier=BROWSER_TIER), sent, shell), reply(say("Done.")))
    message(client, film["id"], "Move it over")

    results = tool_results(model.requests[1])
    assert results[sent["id"]]["is_error"] and results[shell["id"]]["is_error"]
    assert agent_browser.NO_MACHINE_EVER.format(name="Score Room") == results[shell["id"]]["content"]
