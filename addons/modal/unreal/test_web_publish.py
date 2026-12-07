# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""`web_publish.py`: what `selkies-modal-unreal-tool web-publish` answers, and the site it leaves, with the engine stood in for.

The engine is a folder holding a fake `RunUAT.sh`, which archives a stage shaped like Epic's (a page, the game's
binary, a container, the cache list, `Wasm-Debug` beside it), a fake `check_stage.py`, and the web platform's
`Wasm_SDK.json`; Brotli's command is a fake on `PATH` that counts its runs. The real packaging was run on a T4
(`moody/UNREAL.md`, The game on the web).
"""

from __future__ import annotations

import fcntl
from contextlib import nullcontext
import importlib.util
import io
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
spec = importlib.util.spec_from_file_location("web_publish", HERE / "web_publish.py")
web_publish = importlib.util.module_from_spec(spec)
sys.modules["web_publish"] = web_publish
spec.loader.exec_module(web_publish)

PROJECT_ID = "3f1c2b9a-0000-4000-8000-000000000001"

RUN_UAT = r"""#!/bin/bash
# Archives a stage the way BuildCookRun -archive does, or fails as FAKE_UAT says
printf '%s\n' "$*" >> "$FAKE_CALLS"
echo "LogInit: Display: running BuildCookRun"
case "${FAKE_UAT:-ok}" in
  cook) echo "LogCook: Error: /Game/Maps/Main has a broken reference to /Game/Gone"; exit 25 ;;
  slow) sleep 60 ;;
esac
for arg in "$@"; do case "$arg" in -archivedirectory=*) out="${arg#-archivedirectory=}" ;; esac; done
site="$out/Wasm"
mkdir -p "$site/Game/Binaries/Wasm" "$site/Game/Content/Paks" "$out/Wasm-Debug/Game/Binaries/Wasm"
printf '<meta name="ue-project" content="Game">%04000d' 0 > "$site/index.html"
head -c 200000 /dev/zero > "$site/Game/Binaries/Wasm/UnrealGame-Wasm-Shipping.wasm"
printf 'game %s' "${FAKE_CONTENT:-one}" > "$site/Game/Content/Paks/pakchunk0-Wasm.utoc"
head -c 5000 /dev/zero >> "$site/Game/Content/Paks/pakchunk0-Wasm.utoc"
head -c 9000 /dev/urandom > "$site/Game/Content/Paks/pakchunk0-Wasm.ucas"
printf 'pak %s' "${FAKE_PAK:-one}" > "$site/Game/Content/Paks/pakchunk0-Wasm.pak"
head -c 3000 /dev/zero >> "$site/Game/Content/Paks/pakchunk0-Wasm.pak"
echo symbols > "$out/Wasm-Debug/Game/Binaries/Wasm/UnrealGame-Wasm-Shipping.js.symbols"
python3 - "$site" <<'PY'
import hashlib, json, os, sys
site = sys.argv[1]
entries = []
for root, _, names in sorted(os.walk(site)):
    for name in sorted(names):
        rel = os.path.relpath(os.path.join(root, name), site)
        if "/" in rel:
            data = open(os.path.join(site, rel), "rb").read()
            entries.append({"url": rel, "size": len(data), "sha1": hashlib.sha1(data).hexdigest(), "br": 0})
open(os.path.join(site, "wasm-cache.json"), "w").write("[\n" + ",\n".join("  " + json.dumps(e) for e in entries) + "\n]\n")
PY
"""

CHECK_STAGE = """#!/usr/bin/env python3
import os, sys
if os.environ.get("FAKE_CHECK") == "slow":
    import time
    time.sleep(60)
if os.environ.get("FAKE_CHECK") == "fail":
    print("pass index.html is staged")
    print("FAIL wasm-cache.json: sha1s match Game/Content/Paks/pakchunk0-Wasm.utoc")
    print("FAILED")
    sys.exit(1)
print("all passed")
"""

BROTLI = """#!/usr/bin/env python3
import sys
out = next(a.split("=", 1)[1] for a in sys.argv if a.startswith("--output="))
data = open(sys.argv[-1], "rb").read()
# A pak is already compressed: its sibling saves nothing
open(out, "wb").write(data if sys.argv[-1].endswith(".pak") else data[: max(1, len(data) // 4)])
open(sys.argv[0] + ".calls", "a").write(sys.argv[-1] + "\\n")
"""


def executable(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    path.chmod(0o755)
    return path


@pytest.fixture()
def machine(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> web_publish.Machine:
    """A machine whose workspace holds one Blueprint-only game, with the engine, emscripten, and Brotli stood in for."""
    engine = tmp_path / "engine"
    executable(engine / web_publish.RUN_UAT, RUN_UAT)
    executable(engine / web_publish.CHECK_STAGE, CHECK_STAGE)
    (engine / web_publish.WASM_SDK).parent.mkdir(parents=True)
    (engine / web_publish.WASM_SDK).write_text(json.dumps({"MainVersion": "6.0.10"}))
    emsdk = tmp_path / "emsdk"
    (emsdk / "upstream" / "emscripten").mkdir(parents=True)
    (emsdk / "upstream" / "emscripten" / "emscripten-version.txt").write_text('"6.0.10"\n')
    tools = tmp_path / "bin"
    executable(tools / "brotli", BROTLI)
    workspace = tmp_path / "workspace"
    game = workspace / "projects" / PROJECT_ID / "Game"
    (game / "Content" / "Maps").mkdir(parents=True)
    (game / "Content" / "Maps" / "Main.umap").write_bytes(b"map")
    (game / "Config").mkdir()
    (game / "Config" / "DefaultEngine.ini").write_text("[/Script/EngineSettings.GameMapsSettings]\n")
    (game / "Game.uproject").write_text(json.dumps({"FileVersion": 3, "EngineAssociation": "5.9"}))
    environment = {**os.environ, "WASM_EMSDK_ROOT": str(emsdk), "FAKE_CALLS": str(tmp_path / "uat-calls"),
                   "PATH": f"{tools}:{os.environ['PATH']}"}
    monkeypatch.setenv("PATH", environment["PATH"])
    monkeypatch.setenv("SELKIES_MODAL_ACTIVITY_FILE", str(tmp_path / "activity"))
    monkeypatch.setattr(web_publish, "MIN_FREE_BYTES", 0)
    return web_publish.Machine(
        workspace=workspace, engine=engine, local=tmp_path / "local", save=lambda log: None, storage=lambda log, deadline: nullcontext([]),
        lock=tmp_path / "web-publish.lock", environment=environment,
    )


def game(machine: web_publish.Machine) -> Path:
    return machine.workspace / "projects" / PROJECT_ID / "Game" / "Game.uproject"


def web_dir(machine: web_publish.Machine) -> Path:
    return machine.workspace / web_publish.WEB / PROJECT_ID


def published(machine: web_publish.Machine, if_changed: bool = False) -> dict:
    return json.loads(web_publish.publish(PROJECT_ID, if_changed, machine).line())


def test_a_publish_puts_the_checked_site_in_the_workspace_under_its_build_id_and_answers_what_it_made(machine: web_publish.Machine) -> None:
    answer = published(machine)
    assert answer["ok"] is True and answer["changed"] is True
    assert web_publish.BUILD_ID.fullmatch(answer["build"])
    site = web_dir(machine) / answer["build"]
    files = [path for path in site.rglob("*") if path.is_file()]
    assert answer["files"] == len(files) and answer["bytes"] == sum(path.stat().st_size for path in files)
    assert isinstance(answer["seconds"], float) and isinstance(answer["bytes"], int)
    assert (site / "index.html").is_file()
    assert not list(web_dir(machine).rglob("*.symbols")), "Wasm-Debug never leaves the machine's own disk"
    assert not [path for path in web_dir(machine).iterdir() if path.name.startswith(".")], "no part is left beside the build"
    calls = Path(machine.environment["FAKE_CALLS"]).read_text()
    assert "-platform=Wasm" in calls and "-clientconfig=Shipping" in calls and "-nocompileeditor" in calls
    assert str(machine.workspace) not in calls.split("-archivedirectory=")[1].split()[0], "the archive stays off the Volume"
    assert (web_dir(machine) / "publish.log").is_file()


def test_the_brotli_siblings_follow_the_engines_rules_and_the_cache_list_names_their_sizes(machine: web_publish.Machine) -> None:
    site = web_dir(machine) / published(machine)["build"]
    entries = {entry["url"]: entry for entry in json.loads((site / "wasm-cache.json").read_text())}
    wasm = "Game/Binaries/Wasm/UnrealGame-Wasm-Shipping.wasm"
    assert entries[wasm]["br"] == (site / f"{wasm}.br").stat().st_size > 0
    assert entries["Game/Content/Paks/pakchunk0-Wasm.ucas"]["br"] == 0, "a container gets no sibling"
    assert not (site / "Game/Content/Paks/pakchunk0-Wasm.ucas.br").exists()
    assert (site / "index.html.br").is_file(), "a page file gets one, as the engine gives it"
    assert not (site / "wasm-cache.json.br").exists(), "the cache list is written after the siblings and has none"


def test_a_republish_takes_the_siblings_of_unchanged_files_from_the_build_before_and_compresses_only_what_changed(
    machine: web_publish.Machine, tmp_path: Path
) -> None:
    published(machine)
    calls = tmp_path / "bin" / "brotli.calls"
    first = calls.read_text().splitlines()
    calls.unlink()
    machine.environment["FAKE_CONTENT"] = "two"
    second = published(machine)
    made = calls.read_text().splitlines()
    assert len(made) == 1 and made[0].endswith("pakchunk0-Wasm.utoc"), "only the changed file is compressed, the page's too taken"
    assert any(line.endswith("index.html") for line in first)
    assert any(line.endswith(".pak") for line in first), "the pak is tried once; its cache entry's br of 0 says it was"
    calls.unlink()
    machine.environment["FAKE_PAK"] = "two"
    published(machine)
    assert [line for line in calls.read_text().splitlines() if line.endswith(".pak")], "a pak with new bytes is tried anew"
    assert (web_dir(machine) / second["build"] / "Game/Binaries/Wasm/UnrealGame-Wasm-Shipping.wasm.br").is_file()


def test_if_changed_answers_the_build_in_place_until_a_file_the_build_is_made_of_changes(machine: web_publish.Machine) -> None:
    first = published(machine)
    began = time.monotonic()
    same = published(machine, if_changed=True)
    assert same == {"ok": True, "changed": False, "build": first["build"]}
    assert time.monotonic() - began < 1.0
    saved = game(machine).parent / "Saved" / "Logs"
    saved.mkdir(parents=True)
    (saved / "Game.log").write_text("the editor's log is not the game")
    (game(machine).parent / "Plugins" / "Tool" / "Binaries").mkdir(parents=True)
    (game(machine).parent / "Plugins" / "Tool" / "Binaries" / "lib.so").write_text("built")
    assert published(machine, if_changed=True)["changed"] is False
    (game(machine).parent / "Content" / "Maps" / "Main.umap").write_bytes(b"map, changed")
    again = published(machine, if_changed=True)
    assert again["changed"] is True and again["build"] > first["build"]


def test_if_changed_publishes_when_the_build_in_place_is_gone(machine: web_publish.Machine) -> None:
    import shutil

    first = published(machine)
    shutil.rmtree(web_dir(machine) / first["build"])
    assert published(machine, if_changed=True)["changed"] is True


@pytest.mark.parametrize(
    "change",
    ["delete an asset", "rename an asset", "move an asset", "edit the web settings", "copy in a file with its time kept"],
)
def test_if_changed_publishes_after_a_change_that_leaves_no_newer_file(machine: web_publish.Machine, tmp_path: Path, change: str) -> None:
    root = game(machine).parent
    (root / "Content" / "B.uasset").write_text("y")
    (root / "Platforms" / "Wasm" / "Config").mkdir(parents=True)
    old = time.time() - 100
    for path in (game(machine), root / "Content" / "Maps" / "Main.umap", root / "Content" / "B.uasset"):
        os.utime(path, (old, old))
    first = published(machine)
    assert published(machine, if_changed=True)["changed"] is False
    if change == "delete an asset":
        (root / "Content" / "B.uasset").unlink()
    elif change == "rename an asset":
        (root / "Content" / "Maps" / "Main.umap").rename(root / "Content" / "Maps" / "Main2.umap")
    elif change == "move an asset":
        (root / "Content" / "B.uasset").rename(root / "Content" / "Maps" / "B.uasset")
    elif change == "edit the web settings":
        (root / "Platforms" / "Wasm" / "Config" / "WasmEngine.ini").write_text("[x]\nBrotliQualityRelease=5\n")
        os.utime(root / "Platforms" / "Wasm" / "Config" / "WasmEngine.ini", (old, old))
    else:
        (tmp_path / "C.uasset").write_text("z")
        os.utime(tmp_path / "C.uasset", (old, old))
        (tmp_path / "C.uasset").rename(root / "Content" / "C.uasset")
    again = published(machine, if_changed=True)
    assert again["changed"] is True and again["build"] > first["build"]


def test_if_changed_publishes_where_the_build_in_place_has_no_record_of_its_sources(machine: web_publish.Machine) -> None:
    first = published(machine)
    (web_dir(machine) / f"{first['build']}.sources").unlink()
    assert published(machine, if_changed=True)["changed"] is True


def test_the_two_newest_builds_are_kept_and_parts_go_unless_another_machine_may_be_writing_them(tmp_path: Path) -> None:
    for name in ("20261206-100000", "20261206-110000", "20261206-120000"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "index.html").write_text("page")
        (tmp_path / f"{name}.sources").write_text("digest")
    (tmp_path / f".20261206-130000.{web_publish.MACHINE}.part").mkdir()
    (tmp_path / ".20261206-130000.sb-other.part").mkdir()
    abandoned = tmp_path / ".20261206-090000.sb-gone.part"
    abandoned.mkdir()
    old = time.time() - web_publish.PUBLISH_SECONDS - 60
    os.utime(abandoned, (old, old))
    (tmp_path / "publish.log").write_text("log")
    assert web_publish.prune(tmp_path) == ["20261206-100000"]
    assert sorted(path.name for path in tmp_path.iterdir()) == [
        ".20261206-130000.sb-other.part", "20261206-110000", "20261206-110000.sources",
        "20261206-120000", "20261206-120000.sources", "publish.log",
    ], "another machine's part may be a copy under way; one older than a publish may run is not"


def test_a_build_the_control_plane_names_is_never_pruned(tmp_path: Path) -> None:
    for name in ("20261206-100000", "20261206-110000", "20261206-120000", "20261206-130000"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "index.html").write_text("page")
    assert web_publish.prune(tmp_path, named=frozenset({"20261206-100000"})) == ["20261206-110000"]
    assert [path.name for path in web_publish.build_folders(tmp_path)] == ["20261206-100000", "20261206-120000", "20261206-130000"]


def test_a_live_build_outlives_publishes_the_control_plane_recorded_as_failed(machine: web_publish.Machine) -> None:
    live = published(machine)["build"]
    for _ in range(3):
        assert web_publish.publish(PROJECT_ID, False, machine, frozenset({live})).fields["ok"] is True
    assert live in [path.name for path in web_publish.build_folders(web_dir(machine))]


def test_three_publishes_leave_two_builds(machine: web_publish.Machine) -> None:
    builds = [published(machine)["build"] for _ in range(3)]
    assert [path.name for path in web_publish.build_folders(web_dir(machine))] == builds[1:]


def test_a_copy_that_fails_leaves_no_folder_under_the_builds_name(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import errno
    import shutil

    site = tmp_path / "site"
    site.mkdir()
    (site / "index.html").write_text("page")
    web = tmp_path / "web"

    def full(source: Path, target: Path, **options: object) -> None:
        Path(target).mkdir(parents=True)
        (Path(target) / "index.html").write_text("pa")
        raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr(shutil, "copytree", full)
    with pytest.raises(web_publish.Refused, match="out of disk space"):
        web_publish.place(site, web, "20261206-120000", time.monotonic() + 60)
    assert list(web.iterdir()) == []
    monkeypatch.undo()
    assert web_publish.place(site, web, "20261206-120000", time.monotonic() + 60) == (1, 4)
    assert [path.name for path in web.iterdir()] == ["20261206-120000"]


def test_a_second_publish_while_one_holds_the_machine_answers_that_one_runs(machine: web_publish.Machine) -> None:
    with machine.lock.open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        assert published(machine) == {"ok": False, "error": web_publish.BUSY}
    assert published(machine)["ok"] is True


def test_a_cook_that_fails_answers_its_error_line_as_a_sentence_and_the_log(machine: web_publish.Machine) -> None:
    machine.environment["FAKE_UAT"] = "cook"
    answer = published(machine)
    assert answer == {
        "ok": False, "error": "The game did not cook for the web: LogCook: Error: /Game/Maps/Main has a broken reference to /Game/Gone.",
        "log": str(web_dir(machine) / "publish.log"),
    }
    assert "broken reference" in (web_dir(machine) / "publish.log").read_text()
    assert web_publish.build_folders(web_dir(machine)) == []


def test_a_stage_the_engines_check_refuses_never_reaches_the_workspace(machine: web_publish.Machine) -> None:
    machine.environment["FAKE_CHECK"] = "fail"
    os.environ["FAKE_CHECK"] = "fail"
    try:
        answer = published(machine)
    finally:
        del os.environ["FAKE_CHECK"]
    assert answer["ok"] is False
    assert answer["error"] == "The packaged game failed the engine's own check: FAIL wasm-cache.json: sha1s match Game/Content/Paks/pakchunk0-Wasm.utoc."
    assert web_publish.build_folders(web_dir(machine)) == []


def test_packaging_past_the_time_limit_is_ended_whole_and_said_so(machine: web_publish.Machine, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(web_publish, "PUBLISH_SECONDS", 3)
    machine.environment["FAKE_UAT"] = "slow"
    began = time.monotonic()
    answer = published(machine)
    assert time.monotonic() - began < 30
    assert answer["ok"] is False and answer["error"] == web_publish.TIMED_OUT


def test_a_machine_without_the_engines_emscripten_says_so_before_packaging(machine: web_publish.Machine) -> None:
    (Path(machine.environment["WASM_EMSDK_ROOT"]) / "upstream" / "emscripten" / "emscripten-version.txt").write_text('"6.0.9"')
    answer = published(machine)
    assert answer["ok"] is False and "lacks emscripten 6.0.10" in answer["error"]
    assert not Path(machine.environment["FAKE_CALLS"]).exists(), "nothing was packaged"


def test_a_project_with_cpp_has_its_editor_modules_built_too(machine: web_publish.Machine) -> None:
    game(machine).write_text(json.dumps({"Modules": [{"Name": "Game", "Type": "Runtime"}]}))
    assert published(machine)["ok"] is True
    assert "-nocompileeditor" not in Path(machine.environment["FAKE_CALLS"]).read_text()


def test_the_project_is_the_one_the_editor_has_open_or_the_only_one_in_the_folder(machine: web_publish.Machine, tmp_path: Path) -> None:
    folder = game(machine).parent.parent
    assert web_publish.find_project(folder, None) == game(machine)
    other = folder / "Other" / "Other.uproject"
    other.parent.mkdir()
    other.write_text("{}")
    with pytest.raises(web_publish.Refused, match="several Unreal games"):
        web_publish.find_project(folder, None)
    assert web_publish.find_project(folder, other) == other
    with pytest.raises(web_publish.Refused, match="another folder"):
        web_publish.find_project(folder, tmp_path / "Elsewhere" / "Else.uproject")
    with pytest.raises(web_publish.Refused, match="no Unreal game"):
        web_publish.find_project(tmp_path / "empty", None)


@pytest.mark.parametrize(
    ("log", "status", "sentence"),
    [
        ("Exception: No space left on device", 1, "The machine ran out of disk space while packaging"),
        ("Wasm: Game is a content-only project. Building and cooking for the web needs emscripten (emsdk)", 10, "lacks the emscripten release"),
        ("/w/Game/Source/Game/Door.cpp(42): error C2065: 'Opne': undeclared identifier", 6,
         "The game's C++ did not compile for the web: /w/Game/Source/Game/Door.cpp(42): error C2065: 'Opne': undeclared identifier."),
        ("Door.cpp:12:3: error: use of undeclared identifier 'Opne'", 6, "The game's C++ did not compile for the web:"),
        ("[2026.12.06-18.15.00:000][  0]LogCook: Error: Package /Game/X failed", 25, "The game did not cook for the web: LogCook: Error: Package /Game/X failed."),
        ("nothing recognizable", 1, web_publish.FALLBACK),
        ("", None, "The publish took longer than 40 minutes"),
        ("", -9, "The machine ran out of memory while packaging"),
    ],
)
def test_a_failed_packaging_is_told_in_one_sentence_from_what_failed(log: str, status: int | None, sentence: str) -> None:
    said = web_publish.failure(log, status)
    assert sentence in said and "\n" not in said and said.endswith((".", "…"))


def test_the_projects_brotli_quality_is_read_from_its_settings(tmp_path: Path) -> None:
    project = tmp_path / "Game.uproject"
    assert web_publish.brotli_quality(project) == 11
    (tmp_path / "Platforms" / "Wasm" / "Config").mkdir(parents=True)
    (tmp_path / "Platforms" / "Wasm" / "Config" / "WasmEngine.ini").write_text(
        "[/Script/WasmTargetPlatform.WasmTargetSettings]\nBrotliQualityRelease=9\n"
    )
    assert web_publish.brotli_quality(project) == 9


def test_the_answer_is_one_line_of_json_on_standard_output(capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    spec = importlib.util.spec_from_file_location("unreal_tool", HERE / "unreal_tool.py")
    unreal_tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(unreal_tool)
    asked: list[frozenset[str]] = []
    monkeypatch.setattr(
        unreal_tool.web_publish, "publish",
        lambda project_id, if_changed, machine, keep: asked.append(keep) or web_publish.Outcome({"ok": True, "changed": False, "build": "20261206-120000"}),
    )
    assert unreal_tool.web_published(PROJECT_ID, True, ["20261206-110000"]) == 0
    assert asked == [frozenset({"20261206-110000"})]
    out = capsys.readouterr()
    assert json.loads(out.out.splitlines()[-1]) == {"ok": True, "changed": False, "build": "20261206-120000"}
    assert unreal_tool.web_published("../etc", False, []) == 2
    out = capsys.readouterr()
    assert out.out == "" and "{" not in out.err
    assert unreal_tool.web_published(PROJECT_ID, False, ["; rm -rf /"]) == 2
    assert capsys.readouterr().out == ""


def test_saving_for_a_publish_leaves_a_play_session_running(monkeypatch: pytest.MonkeyPatch) -> None:
    spec = importlib.util.spec_from_file_location("unreal_tool", HERE / "unreal_tool.py")
    unreal_tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(unreal_tool)
    asked: list[dict] = []
    monkeypatch.setattr(unreal_tool, "answers", lambda seconds: True)

    def ask(which: str, **arguments: object) -> dict:
        asked.append({"tool": which, **arguments})
        return {"playing": True, "project": "/w/projects/p/Game/Game.uproject"}

    monkeypatch.setattr(unreal_tool, "ask", ask)
    log = io.StringIO()
    assert unreal_tool.saved_for_publish(log) == Path("/w/projects/p/Game/Game.uproject")
    assert asked == [{"tool": "keep", "end_play": False}]
    assert "playing" in log.getvalue()
    monkeypatch.setattr(unreal_tool, "answers", lambda seconds: False)
    assert unreal_tool.saved_for_publish(io.StringIO()) is None


def test_the_build_before_is_deleted_only_after_the_new_one_is_in_place(
    machine: web_publish.Machine, monkeypatch: pytest.MonkeyPatch
) -> None:
    first, second = published(machine)["build"], published(machine)["build"]
    events: list[tuple[str, list[str]]] = []
    real_prune = web_publish.prune
    monkeypatch.setattr(
        web_publish, "prune",
        lambda folder, **options: events.append(("prune", sorted(p.name for p in folder.iterdir() if p.is_dir()))) or real_prune(folder, **options),
    )
    third = published(machine)["build"]
    assert events == [("prune", sorted([first, second, third]))], "the new build is whole under its name before any goes"
    assert [path.name for path in web_publish.build_folders(web_dir(machine))] == [second, third]


def test_a_publish_that_fails_deletes_no_build(machine: web_publish.Machine) -> None:
    builds = [published(machine)["build"] for _ in range(2)]
    machine.environment["FAKE_UAT"] = "cook"
    assert published(machine)["ok"] is False
    assert [path.name for path in web_publish.build_folders(web_dir(machine))] == builds


def test_zens_data_is_kept_whole_or_not_restored_at_all(tmp_path: Path) -> None:
    data, kept, log, deadline = tmp_path / "data", tmp_path / "workspace" / ".cache" / "zen", io.StringIO(), time.monotonic() + 60
    (data / "cas").mkdir(parents=True)
    (data / "cas" / "blocks").write_bytes(b"b" * 3000)
    (data / "state.json").write_text("{}")
    web_publish.keep_zen(data, kept, log, deadline)
    (data / "state.json").write_text('{"newer": 1}')
    (data / "cas" / "blocks").unlink()
    web_publish.keep_zen(data, kept, log, deadline)
    assert sorted(web_publish.tree(kept)) == ["kept.json", "state.json"], "what the server deleted goes from the copy too"
    assert sorted(path.name for path in kept.parent.iterdir()) == ["zen"], "nothing half-written is left beside the copy"
    fresh = tmp_path / "fresh"
    web_publish.restore_zen(kept, fresh, log, deadline)
    assert (fresh / "state.json").read_text() == '{"newer": 1}' and not (fresh / "kept.json").exists()
    (kept / "state.json").write_text("half")
    other = tmp_path / "other"
    web_publish.restore_zen(kept, other, log, deadline)
    assert not other.exists() and not (tmp_path / "other.part").exists(), "a copy that does not match its record is never restored"
    (fresh / "state.json").write_text("local")
    web_publish.restore_zen(kept, fresh, log, deadline)
    assert (fresh / "state.json").read_text() == "local", "a machine's own data is never overwritten"


def test_a_restore_that_fails_halfway_leaves_nothing_and_the_next_one_restores(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import shutil

    data, kept, deadline = tmp_path / "data", tmp_path / "kept", time.monotonic() + 60
    (data / "cas").mkdir(parents=True)
    for name in ("one", "two", "three"):
        (data / "cas" / name).write_text(name)
    web_publish.keep_zen(data, kept, io.StringIO(), deadline)
    fresh = tmp_path / "fresh"
    fresh.mkdir()
    copied: list[str] = []

    def fails_on_the_second(source: str, target: str) -> object:
        copied.append(source)
        if len(copied) == 2:
            raise OSError(5, "Input/output error")
        return shutil.copy2(source, target)

    monkeypatch.setattr(web_publish, "bounded_copy", lambda deadline: fails_on_the_second)
    log = io.StringIO()
    web_publish.restore_zen(kept, fresh, log, deadline)
    assert list(fresh.iterdir()) == [] and not (tmp_path / "fresh.part").exists()
    assert "could not be restored" in log.getvalue()
    monkeypatch.undo()
    web_publish.restore_zen(kept, fresh, io.StringIO(), deadline)
    assert sorted(path.name for path in (fresh / "cas").iterdir()) == ["one", "three", "two"]


def test_of_two_machines_keeping_zens_data_at_once_a_reader_finds_one_machines_whole_copy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    first, second, kept = tmp_path / "first", tmp_path / "second", tmp_path / ".cache" / "zen"
    for data, word in ((first, "first"), (second, "second")):
        (data / "cas").mkdir(parents=True)
        for name in ("a", "b"):
            (data / "cas" / name).write_text(word)
    monkeypatch.setattr(web_publish, "MACHINE", "sb-first")
    web_publish.keep_zen(first, kept, io.StringIO(), time.monotonic() + 60)
    (first / "cas" / "a").write_text("first, again")
    real_rename = os.rename

    def second_keeps_between_the_renames(source: Path, target: Path) -> None:
        real_rename(source, target)
        if str(target).endswith(".sb-first.old"):
            monkeypatch.setattr(web_publish, "MACHINE", "sb-second")
            web_publish.keep_zen(second, kept, io.StringIO(), time.monotonic() + 60)
            monkeypatch.setattr(web_publish, "MACHINE", "sb-first")

    monkeypatch.setattr(os, "rename", second_keeps_between_the_renames)
    with pytest.raises(OSError):
        web_publish.keep_zen(first, kept, io.StringIO(), time.monotonic() + 60)
    monkeypatch.undo()
    assert {(kept / "cas" / name).read_text() for name in ("a", "b")} == {"second"}, "the copy in place is the second machine's, whole"
    assert sorted(path.name for path in kept.parent.iterdir()) == ["zen"], "neither machine leaves a part behind"
    restored = tmp_path / "restored"
    web_publish.restore_zen(kept, restored, io.StringIO(), time.monotonic() + 60)
    assert (restored / "cas" / "a").read_text() == "second"


def test_every_step_after_packaging_runs_against_the_publishs_one_deadline(
    machine: web_publish.Machine, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(web_publish, "PUBLISH_SECONDS", 3)
    monkeypatch.setenv("FAKE_CHECK", "slow")
    began = time.monotonic()
    answer = published(machine)
    assert time.monotonic() - began < 30
    assert answer == {"ok": False, "error": web_publish.TIMED_OUT, "log": str(web_dir(machine) / "publish.log")}
    assert web_publish.build_folders(web_dir(machine)) == []
    with pytest.raises(subprocess.TimeoutExpired):
        web_publish.left(time.monotonic() - 1)


def test_a_failure_nothing_foresaw_is_answered_with_the_log_holding_its_traceback(
    machine: web_publish.Machine, monkeypatch: pytest.MonkeyPatch
) -> None:
    def breaks(*arguments: object) -> None:
        raise ValueError("a stage nothing foresaw")

    monkeypatch.setattr(web_publish, "check_stage", breaks)
    answer = published(machine)
    assert answer == {"ok": False, "error": web_publish.UNEXPECTED, "log": str(web_dir(machine) / "publish.log")}
    assert "ValueError: a stage nothing foresaw" in (web_dir(machine) / "publish.log").read_text()


def test_a_publish_that_never_started_names_no_log(machine: web_publish.Machine) -> None:
    import shutil

    shutil.rmtree(game(machine).parent)
    answer = published(machine)
    assert answer["ok"] is False and "no Unreal game" in answer["error"] and "log" not in answer


def test_a_stage_holding_a_link_is_refused_and_no_link_is_followed(tmp_path: Path) -> None:
    site = tmp_path / "site"
    site.mkdir()
    (site / "index.html").write_text("page")
    (tmp_path / "secret").write_text("not the game's")
    (site / "leak.txt").symlink_to(tmp_path / "secret")
    web = tmp_path / "web"
    with pytest.raises(web_publish.Refused, match="link"):
        web_publish.place(site, web, "20261206-120000", time.monotonic() + 60)
    assert not web.exists() or not any(web.iterdir())


def test_a_sibling_baked_into_the_image_is_taken_for_the_game_binary(machine: web_publish.Machine, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import hashlib

    baked = tmp_path / "baked"
    baked.mkdir()
    sha1 = hashlib.sha1(bytes(200000)).hexdigest()
    (baked / f"{sha1}.br").write_bytes(b"baked")
    monkeypatch.setattr(web_publish, "BAKED_SIBLINGS", baked)
    site = web_dir(machine) / published(machine)["build"]
    assert (site / "Game/Binaries/Wasm/UnrealGame-Wasm-Shipping.wasm.br").read_bytes() == b"baked"
    assert "UnrealGame" not in (tmp_path / "bin" / "brotli.calls").read_text()


def test_the_cook_is_incremental_and_leaves_compression_and_the_stage_off_the_volume(machine: web_publish.Machine) -> None:
    command = web_publish.uat_command(machine.engine, game(machine), Path("/local/archive"), ["-NoZenAutoLaunch=127.0.0.1"])
    assert {"-cookincremental", "-WasmNoBrotli", "-NoZenAutoLaunch=127.0.0.1", "-stagingdirectory=/local/stage"} <= set(command)
