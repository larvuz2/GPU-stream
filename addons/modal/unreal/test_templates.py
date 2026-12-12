# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The game templates and `selkies-modal-unreal-tool new`, without an editor: the registry, names, assembly, the store, and the answer.

The engine here is a folder laid out as Epic's 5.9 download lays out its
templates (`Templates/<template>/Config/TemplateDefs.ini`, and the shared packs
under `Templates/TemplateResources/<level>/<pack>` with their
`FeaturePack/manifest.json`), holding empty files in place of Epic's.
The assembled projects were opened and played in the editor on a T4 (the
launcher's README, A new project from a template).
"""

from __future__ import annotations

import errno
import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import templates  # noqa: E402

DEFS = """﻿[/Script/GameProjectGeneration.TemplateProjectDefs]
FoldersToIgnore=Binaries
FoldersToIgnore=Media
FilesToIgnore="%TEMPLATENAME%.uproject"
FilesToIgnore="Config/TemplateDefs.ini"
SharedContentPacks=(MountName="Characters",DetailLevels=("High"))
Variants=(Name="Jumping",LocalizedDisplayNames=((Language="en",Text="All (of them)")),SharedContentPacks=((DetailLevels=(Standard),MountName="Variant_Jumping"),(MountName="Input",DetailLevels=("High"))))
"""


def pack(engine: Path, level: str, mount: str, destination: str, folders: dict[str, list[str]]) -> None:
    """A shared content pack with its manifest, each folder holding the files named."""
    root = engine / "Templates" / "TemplateResources" / level / mount
    listed = []
    for folder, files in folders.items():
        for name in files:
            (root / folder / name).parent.mkdir(parents=True, exist_ok=True)
            (root / folder / name).write_text("asset")
        listed.append(f"Templates/TemplateResources/{level}/{mount}/{folder}/*.*")
    (root / "FeaturePack").mkdir(parents=True)
    manifest = {"AdditionalFiles": {"DestinationFilesFolder": destination, "AdditionalFilesList": listed}}
    (root / "FeaturePack" / "manifest.json").write_text("﻿" + json.dumps(manifest))


@pytest.fixture
def engine(tmp_path: Path) -> Path:
    """An engine with one template, TP_JumpBP, a variant of it, and the packs both name."""
    root = tmp_path / "unreal"
    (root / "Engine" / "Build").mkdir(parents=True)
    (root / "Engine" / "Build" / "Build.version").write_text(
        json.dumps({"MajorVersion": 5, "MinorVersion": 9, "PatchVersion": 0, "Changelist": 123})
    )
    template = root / "Templates" / "TP_JumpBP"
    for folder in ("Config", "Content/Jump", "Media", "Binaries"):
        (template / folder).mkdir(parents=True)
    (template / "Config" / "TemplateDefs.ini").write_text(DEFS)
    (template / "Config" / "DefaultEngine.ini").write_text(
        "[URL]\nGameName=TP_JumpBP\n\n[/Script/EngineSettings.GameMapsSettings]\n"
        "EditorStartupMap=/Game/Jump/Lvl_Jump.Lvl_Jump\nGameDefaultMap=/Game/Jump/Lvl_Jump.Lvl_Jump\n"
    )
    (template / "Config" / "DefaultGame.ini").write_text("[/Script/EngineSettings.GeneralProjectSettings]\nProjectID=(A=1,B=2,C=3,D=4)\n")
    (template / "Content" / "Jump" / "Lvl_Jump.umap").write_text("map")
    (template / "Media" / "picture.png").write_text("png")
    (template / "TP_JumpBP.uproject").write_text(json.dumps({"FileVersion": 3, "EngineAssociation": "", "Plugins": []}))
    pack(root, "High", "Characters", "Characters", {"Content": ["Mannequins/SKM_Body.uasset"]})
    pack(root, "High", "Input", "Input", {"Content": ["IA_Jump.uasset"]})
    pack(root, "Standard", "Variant_Jumping", "Variant_Jumping", {
        "Content": ["Lvl_Jumping.umap", "Blueprints/BP_Jumper.uasset"],
        "__ExternalActors__": ["Lvl_Jumping/0/AB/actor.uasset"],
        "__ExternalObjects__": ["Lvl_Jumping/1/CD/object.uasset"],
    })
    return root


@pytest.fixture
def registry(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A registry of the plain template and its variant, read in place of the real one."""
    path = tmp_path / "templates.json"
    entries = [
        {"id": "jump", "name": "Jump", "line": "Jump.", "template": "TP_JumpBP", "variant": None, "default": True, "words": ["jump"]},
        {"id": "jumping", "name": "Jumping", "line": "More.", "template": "TP_JumpBP", "variant": "Jumping", "default": False, "words": []},
    ]
    path.write_text(json.dumps(entries))
    monkeypatch.setattr(templates, "REGISTRY", path)
    monkeypatch.setattr(templates.find, "__defaults__", (path,))
    monkeypatch.setattr(templates.registry, "__defaults__", (path,))
    return path


def test_the_registry_holds_the_six_templates_with_third_person_the_one_default() -> None:
    found = templates.registry()
    assert [t.id for t in found] == ["third-person", "top-down", "racing", "shooter", "platformer", "side-scroller"]
    assert [t.id for t in found if t.default] == ["third-person"]
    assert all(t.line and t.name and t.words and t.template.startswith("TP_") and t.template.endswith("BP") for t in found)


def test_a_registry_without_exactly_one_default_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "templates.json"
    path.write_text(json.dumps([{"id": "a", "name": "A", "line": "", "template": "TP_A", "default": False}]))
    with pytest.raises(templates.Refused, match="exactly one default"):
        templates.registry(path)


def test_an_unknown_template_is_refused_naming_those_there_are(registry: Path) -> None:
    with pytest.raises(templates.Refused, match="jump, jumping"):
        templates.find("racing")


@pytest.mark.parametrize("name", ["", "../Escape", "My Game", "a/b", ".hidden", "1Game", "Game.uproject", "x" * 21, "Spiel-Eins"])
def test_a_name_that_is_not_a_plain_unreal_project_name_is_refused(name: str) -> None:
    assert templates.name_refusal(name)


@pytest.mark.parametrize("name", ["G", "MyGame", "Racer_2", "x" * 20])
def test_a_plain_unreal_project_name_is_taken(name: str) -> None:
    assert templates.name_refusal(name) is None


def test_template_defs_finds_a_variants_packs_past_parentheses_in_its_texts() -> None:
    defs = templates.template_defs(DEFS)
    assert defs["packs"] == [("Characters", "High")]
    assert defs["variants"] == {"Jumping": [("Variant_Jumping", "Standard"), ("Input", "High")]}
    assert "Media" in defs["folders_to_ignore"]


def test_assembly_adds_the_packs_where_the_wizard_puts_them_and_opens_on_the_variants_level(engine: Path, registry: Path, tmp_path: Path) -> None:
    project = templates.assemble(templates.find("jumping"), tmp_path / "Hopper", engine)
    folder = project.parent
    assert project.name == "Hopper.uproject"
    assert json.loads(project.read_text())["EngineAssociation"] == "5.9"
    assert (folder / "Content" / "Characters" / "Mannequins" / "SKM_Body.uasset").is_file()
    assert (folder / "Content" / "Input" / "IA_Jump.uasset").is_file()
    assert (folder / "Content" / "Variant_Jumping" / "Blueprints" / "BP_Jumper.uasset").is_file()
    assert (folder / "Content" / "__ExternalActors__" / "Variant_Jumping" / "Lvl_Jumping" / "0" / "AB" / "actor.uasset").is_file()
    assert (folder / "Content" / "__ExternalObjects__" / "Variant_Jumping" / "Lvl_Jumping" / "1" / "CD" / "object.uasset").is_file()
    assert not (folder / "Media").exists() and not (folder / "Binaries").exists()
    assert not (folder / "TP_JumpBP.uproject").exists() and not (folder / "Config" / "TemplateDefs.ini").exists()
    engine_ini = (folder / "Config" / "DefaultEngine.ini").read_text()
    assert "GameName=Hopper" in engine_ini and "TP_JumpBP" not in engine_ini
    assert "EditorStartupMap=/Game/Variant_Jumping/Lvl_Jumping.Lvl_Jumping" in engine_ini
    assert "GameDefaultMap=/Game/Variant_Jumping/Lvl_Jumping.Lvl_Jumping" in engine_ini
    assert "ProjectID=(A=1,B=2,C=3,D=4)" not in (folder / "Config" / "DefaultGame.ini").read_text()


def test_assembly_without_a_variant_keeps_the_templates_own_level(engine: Path, registry: Path, tmp_path: Path) -> None:
    folder = templates.assemble(templates.find("jump"), tmp_path / "Plain", engine).parent
    assert "EditorStartupMap=/Game/Jump/Lvl_Jump.Lvl_Jump" in (folder / "Config" / "DefaultEngine.ini").read_text()
    assert not (folder / "Content" / "Variant_Jumping").exists()


def test_a_variant_the_template_does_not_have_is_refused(engine: Path, tmp_path: Path) -> None:
    missing = templates.Template("x", "X", "", "TP_JumpBP", "Flying", False, ())
    with pytest.raises(templates.Refused, match="has no variant Flying; it has Jumping"):
        templates.assemble(missing, tmp_path / "X", engine)


def built_store(engine: Path, store: Path, template_id: str, key: str = "5.9.0-123") -> Path:
    """A store holding one built project of `template_id` for the engine `key`."""
    folder = templates.assemble(templates.find(template_id), store / key / template_id / templates.STORE_NAME, engine).parent
    (folder / "Saved" / "Logs").mkdir(parents=True)
    (folder / "Saved" / "Logs" / "MoodyTemplate.log").write_text("log")
    (folder / "Intermediate").mkdir()
    (folder / "Intermediate" / "CachedAssetRegistry.bin").write_text("registry")
    (folder / "built.json").write_text("{}")
    return folder


def test_the_store_is_read_only_for_its_own_engine_and_once_built(engine: Path, registry: Path, tmp_path: Path) -> None:
    store = tmp_path / "store"
    folder = built_store(engine, store, "jump", key="5.8.0-99")
    assert templates.stored(templates.find("jump"), store, engine) is None
    folder = built_store(engine, store, "jump")
    assert templates.stored(templates.find("jump"), store, engine) == folder
    (folder / "built.json").unlink()
    assert templates.stored(templates.find("jump"), store, engine) is None


def test_a_project_from_the_store_takes_its_name_and_the_editors_folders_but_no_logs(engine: Path, registry: Path, tmp_path: Path) -> None:
    built = built_store(engine, tmp_path / "store", "jumping")
    for path in [built, *built.rglob("*")]:
        path.chmod(0o555 if path.is_dir() else 0o444)
    project = templates.from_store(built, tmp_path / "Bouncer")
    folder = project.parent
    assert project.name == "Bouncer.uproject" and not (folder / "MoodyTemplate.uproject").exists()
    assert "GameName=Bouncer" in (folder / "Config" / "DefaultEngine.ini").read_text()
    assert (folder / "Intermediate" / "CachedAssetRegistry.bin").is_file()
    assert not (folder / "Saved" / "Logs").exists() and not (folder / "built.json").exists()
    (folder / "Content" / "Variant_Jumping" / "Lvl_Jumping.umap").write_text("saved by the editor")


def load_tool():
    """`unreal_tool.py` as a module, with the editor's side of it never reached."""
    spec = importlib.util.spec_from_file_location("unreal_tool_new", HERE / "unreal_tool.py")
    module = sys.modules[spec.name] = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def tool():
    pytest.importorskip("PIL")
    return load_tool()


def machine(tool, engine: Path, store: Path, folder: Path, opened: list, states: list[dict] | None = None, fail_open: str | None = None):
    """A machine whose editor opens (or refuses) at once and whose play sessions answer `states` in turn."""
    asked: list[str] = []

    def ask(which: str, **_: object) -> dict:
        asked.append(which)
        if which == "play":
            return {"blueprints_with_errors": []}
        return (states or [{"controlled": True}]).pop(0) if states else {"controlled": True}

    def open_project(project: Path) -> str | None:
        opened.append(project)
        return fail_open

    made = tool.Machine(
        folder=lambda: folder, open=open_project, ready=lambda: None, ask=ask, mode=lambda: "editor", store=store, engine=engine, play_seconds=5,
    )
    return made, asked


def test_new_takes_the_prebuilt_project_opens_it_and_plays_until_the_player_has_control(tool, engine, registry, tmp_path) -> None:
    store = tmp_path / "store"
    built_store(engine, store, "jump")
    opened: list = []
    on, asked = machine(tool, engine, store, tmp_path / "projects", opened, states=[{"controlled": False}, {"controlled": True}])
    (tmp_path / "projects").mkdir()
    answer = tool.new_project("jump", "Leap", True, on)
    assert answer["ok"] and answer["prebuilt"] and answer["playing"] and "error" not in answer
    assert opened == [tmp_path / "projects" / "Leap" / "Leap.uproject"] and answer["project_path"] == str(opened[0])
    assert set(answer["seconds"]) == {"copy", "open", "play"}
    assert asked == ["play", "play_state", "play_state"]
    assert (tmp_path / "projects" / "Leap" / ".gitignore").read_text().splitlines() == ["Binaries/", "DerivedDataCache/", "Intermediate/", "Saved/"]
    assert "*.umap filter=lfs" in (tmp_path / "projects" / "Leap" / ".gitattributes").read_text()


def test_new_assembles_from_epics_template_and_says_so_where_the_store_has_none(tool, engine, registry, tmp_path) -> None:
    opened: list = []
    (tmp_path / "projects").mkdir()
    answer = tool.new_project("jumping", "Hop", False, machine(tool, engine, tmp_path / "no-store", tmp_path / "projects", opened)[0])
    assert answer["ok"] and not answer["prebuilt"] and not answer["playing"]
    assert "assembled from Epic's template" in answer["note"]
    assert set(answer["seconds"]) == {"copy", "open"}
    assert (tmp_path / "projects" / "Hop" / "Content" / "Variant_Jumping" / "Lvl_Jumping.umap").is_file()


@pytest.mark.parametrize("name", ["../Out", "Two Words", "x" * 21])
def test_new_refuses_a_name_that_is_not_a_plain_folder_name_before_making_anything(tool, engine, registry, tmp_path, name) -> None:
    opened: list = []
    (tmp_path / "projects").mkdir()
    answer = tool.new_project("jump", name, True, machine(tool, engine, tmp_path / "store", tmp_path / "projects", opened)[0])
    assert not answer["ok"] and answer["error"] and answer["project_path"] is None
    assert opened == [] and list((tmp_path / "projects").iterdir()) == []


def test_new_refuses_a_folder_that_exists_and_leaves_it_as_it_was(tool, engine, registry, tmp_path) -> None:
    (tmp_path / "projects" / "Taken").mkdir(parents=True)
    (tmp_path / "projects" / "Taken" / "keep.txt").write_text("mine")
    answer = tool.new_project("jump", "Taken", False, machine(tool, engine, tmp_path / "store", tmp_path / "projects", [])[0])
    assert not answer["ok"] and "exists already" in answer["error"]
    assert [path.name for path in (tmp_path / "projects" / "Taken").iterdir()] == ["keep.txt"]


def test_new_says_why_the_editor_did_not_open_and_does_not_play(tool, engine, registry, tmp_path) -> None:
    (tmp_path / "projects").mkdir()
    on, asked = machine(tool, engine, tmp_path / "store", tmp_path / "projects", [], fail_open="this machine has no GPU")
    answer = tool.new_project("jump", "NoGpu", True, on)
    assert not answer["ok"] and answer["error"] == "this machine has no GPU" and not answer["playing"]
    assert asked == [] and answer["project_path"]


def test_new_gives_up_on_a_game_that_never_gives_the_player_control(tool, engine, registry, tmp_path, monkeypatch) -> None:
    (tmp_path / "projects").mkdir()
    monkeypatch.setattr(tool.time, "sleep", lambda _: None)
    clock = iter(range(0, 10_000))
    monkeypatch.setattr(tool.time, "monotonic", lambda: next(clock))
    on, _ = machine(tool, engine, tmp_path / "store", tmp_path / "projects", [], states=[{"controlled": False}] * 100)
    answer = tool.new_project("jump", "Stuck", True, on)
    assert not answer["ok"] and "did not give the player control" in answer["error"] and not answer["playing"]


def test_new_leaves_no_half_written_project_where_the_volume_is_full(tool, engine, registry, tmp_path, monkeypatch) -> None:
    store = tmp_path / "store"
    built_store(engine, store, "jump")
    (tmp_path / "projects").mkdir()

    def full(folder: Path) -> None:
        (folder / "partial.txt").write_text("x")
        raise OSError(errno.ENOSPC, os.strerror(errno.ENOSPC))

    monkeypatch.setattr(tool.templates, "write_git_files", full)
    opened: list = []
    answer = tool.new_project("jump", "Full", False, machine(tool, engine, store, tmp_path / "projects", opened)[0])
    assert not answer["ok"] and "nothing was made" in answer["error"] and "Errno" not in answer["error"]
    assert opened == [] and list((tmp_path / "projects").iterdir()) == []


def test_an_unknown_template_is_refused_by_new(tool, engine, registry, tmp_path) -> None:
    (tmp_path / "projects").mkdir()
    answer = tool.new_project("nope", "Fine", False, machine(tool, engine, tmp_path / "store", tmp_path / "projects", [])[0])
    assert not answer["ok"] and "There is no template 'nope'" in answer["error"]


def test_the_store_build_counts_compilers_as_working_only_while_one_uses_cpu() -> None:
    import templates_store

    assert templates_store.compiling({"10": 50}, {"10": 51})
    assert templates_store.compiling({}, {"11": 40})
    assert not templates_store.compiling({"10": 50, "11": 9}, {"10": 50})
    assert not templates_store.compiling({"10": 50}, {"10": 50, "12": 1})
