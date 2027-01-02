# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""`sandbox.py`'s choices that need no Modal machine.

Which of Epic's editor downloads an Unreal image unpacks, and where the
workspace image finds the skills Moody takes from upstream and puts them:
the folder the control plane tells the agent their scripts are in, every
source's skills together by name, with the proof that the one whose renderer
runs on the studio's Python draws, in the layer above that Python; and where
it writes the walkable-worlds kit from its page and proves it, above that;
where the sound libraries, the sound kit, and its page kit are put, on the
workspace and under SoundCraft; and that every image with Blender has Moody's Blender tools whole.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

spec = importlib.util.spec_from_file_location("sandbox", Path(__file__).with_name("sandbox.py"))
sandbox = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sandbox)


class Folder:
    """The Volume, as far as `unreal_editor_archive` lists its editor folder."""

    def __init__(self, names: list[str]) -> None:
        self.names = names

    def listdir(self, path: str) -> list[SimpleNamespace]:
        return [SimpleNamespace(path=f"{path}/{name}") for name in self.names]


class Layers:
    """An image, as far as the layers `sandbox.py` puts on one: each recorded in the order it was given."""

    def __init__(self) -> None:
        self.steps: list[tuple[str, ...]] = []

    def add_local_file(self, local: Path, remote: str, copy: bool = False) -> Layers:
        self.steps.append(("file", str(local), remote))
        return self

    def add_local_dir(self, local: Path, remote: str, copy: bool = False, ignore: list[str] | None = None) -> Layers:
        self.steps.append(("dir", str(local), remote))
        return self

    def dockerfile_commands(self, *commands: str) -> Layers:
        self.steps += [("run", command) for command in commands]
        return self

    def run_commands(self, *commands: str) -> Layers:
        return self.dockerfile_commands(*commands)

    def env(self, variables: dict[str, str]) -> Layers:
        return self

    def entrypoint(self, command: list[str]) -> Layers:
        return self


def newest(monkeypatch: pytest.MonkeyPatch, *names: str) -> str | None:
    """The archive an Unreal image would be built from, with `names` in the Volume's editor folder."""
    monkeypatch.setattr(sandbox.modal.Volume, "from_name", lambda *_, **__: Folder(list(names)))
    return sandbox.unreal_editor_archive()


def test_a_release_outranks_every_preview_of_its_version(monkeypatch: pytest.MonkeyPatch) -> None:
    assert newest(monkeypatch, "Linux_Unreal_Engine_5.9.0_preview-2.zip", "Linux_Unreal_Engine_5.9.0.zip") == "Linux_Unreal_Engine_5.9.0.zip"
    assert newest(monkeypatch, "Linux_Unreal_Engine_5.9.0.zip", "Linux_Unreal_Engine_5.9.0-RC3.zip") == "Linux_Unreal_Engine_5.9.0.zip"


def test_previews_of_one_version_order_by_their_number(monkeypatch: pytest.MonkeyPatch) -> None:
    assert newest(monkeypatch, "Linux_Unreal_Engine_5.9.0_preview-2.zip", "Linux_Unreal_Engine_5.9.0_preview-1.zip") == (
        "Linux_Unreal_Engine_5.9.0_preview-2.zip"
    )


def test_a_later_version_outranks_an_earlier_release_and_its_previews(monkeypatch: pytest.MonkeyPatch) -> None:
    kept = ["Linux_Unreal_Engine_5.9.0_preview-2.zip", "Linux_Unreal_Engine_5.9.0.zip"]
    assert newest(monkeypatch, *kept, "Linux_Unreal_Engine_5.9.1.zip") == "Linux_Unreal_Engine_5.9.1.zip"
    assert newest(monkeypatch, *kept, "Linux_Unreal_Engine_5.10.0_preview-1.zip") == "Linux_Unreal_Engine_5.10.0_preview-1.zip"


def test_only_epics_downloads_count_and_an_empty_folder_has_none(monkeypatch: pytest.MonkeyPatch) -> None:
    assert newest(monkeypatch, "notes.txt", "Linux_Unreal_Engine_5.9.0.zip.part") is None


def test_the_workspace_image_puts_the_skills_from_upstream_where_the_agent_is_told_they_are() -> None:
    definitions = (Path(__file__).parents[2] / "moody" / "control" / "definitions.py").read_text()
    assert re.search(r'^WORKSPACE_SKILLS = "(.+)"$', definitions, re.MULTILINE).group(1) == sandbox.SKILLS_ROOT


def test_a_checkout_gives_the_workspace_image_the_vendored_skills_their_lock_and_the_tool_that_checks_them() -> None:
    tree, checker = sandbox.upstream_skills()
    repository = Path(__file__).resolve().parents[2]
    assert tree == repository / "moody" / "skills-upstream" and checker == repository / "moody" / "control" / "upstream_skills.py"
    lock = json.loads((tree / "lock.json").read_text())
    for name, skill in lock["skills"].items():
        assert (tree / skill["source"] / name / "SKILL.md").is_file(), name


def test_the_workspace_image_holds_every_sources_skills_in_one_folder_and_checks_them_there() -> None:
    tree, _ = sandbox.upstream_skills()
    lock = json.loads((tree / "lock.json").read_text())
    steps = sandbox.with_skills(Layers()).steps
    copied = [step for step in steps if step[0] == "dir"]
    assert copied == [("dir", str(tree / source), sandbox.SKILLS_ROOT) for source in sorted(lock["sources"])]
    assert {skill["source"] for skill in lock["skills"].values()} == set(lock["sources"]), "every source copied gives a skill"
    files = ("run", f"RUN sh {sandbox.SHARE}/skills/install.sh files {sandbox.SKILLS_ROOT} {sandbox.SHARE}/skills/lock.json {sandbox.SHARE}/skills/upstream_skills.py")
    assert steps.index(files) > steps.index(copied[-1]), "the check runs on the folder once every source's skills are in it"


def test_cutroom_builds_the_guide_engine_with_the_modules_it_shares_with_the_control_plane(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sandbox, "cutroom_tools", Layers)
    monkeypatch.setattr(sandbox, "with_v2", lambda image: image)
    monkeypatch.setattr(sandbox, "with_motion_assets", lambda image: image)
    monkeypatch.setattr(sandbox, "with_skills", lambda image: image)
    steps = sandbox.cutroom_image().steps
    repository = Path(__file__).resolve().parents[2]
    sources = ("dir", str(repository / "addons" / "modal" / "cutroom" / "scripts"), f"{sandbox.CUTROOM_ROOT}/scripts")
    shared = [("file", str(repository / "moody" / "control" / name), f"{sandbox.CUTROOM_ROOT}/lib/{name}") for name in ("guide_plan.py", "palettes.py")]
    build = ("run", f"RUN sh {sandbox.SHARE}/cutroom/install.sh guide")
    assert steps.index(sources) < steps.index(shared[0]) < steps.index(shared[1]) < steps.index(build)


def test_the_scores_instruments_are_made_and_checked_with_nothing_beside_them_but_their_converter() -> None:
    steps = sandbox.with_score_instruments(Layers()).steps
    shared = f"{sandbox.SHARE}/cutroom"
    install = f"RUN sh {shared}/score-assets.sh"
    assert [step for step in steps if step[0] == "run"] == [
        ("run", f"{install} instruments {shared}/instruments.lock {shared}/score"),
        ("run", f"{install} verify {shared}/score"),
    ]
    assert steps[-2:] == [step for step in steps if step[0] == "run"], "every file they read is there before them"
    copied = {remote: Path(local) for _, local, remote in steps[:-2]}
    assert all(local.is_file() for local in copied.values())
    assert {remote for remote in copied if remote.startswith(f"{shared}/score/")} == {f"{shared}/score/scorekit/{module}" for module in sandbox.SCORE_CONVERTER}


def test_cutroom_finds_a_shared_module_carried_by_the_control_plane(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    launcher = tmp_path / "root" / "launcher"
    launcher.mkdir(parents=True)
    schema = launcher.parent / "guide_plan.py"
    schema.touch()
    monkeypatch.setattr(sandbox, "HERE", launcher)
    assert sandbox.control_module("guide_plan.py") == schema
    with pytest.raises(FileNotFoundError, match="palettes.py"):
        sandbox.control_module("palettes.py")


def blender_tool_files() -> dict[str, str]:
    """Where an image has Moody's Blender tools and what they finish with, by the path in the image."""
    kit = {f"{sandbox.SHARE}/render_kit.py": "render_kit.py"}
    kit |= {f"/usr/local/bin/{command}": name for name, command in sandbox.BLENDER_COMMANDS.items()}
    return {**kit, **{f"{sandbox.SHARE}/blender/{name}": name for name in sandbox.BLENDER_PARTS}}


def blender_tools_on(steps: list[tuple[str, ...]]) -> dict[str, str]:
    """The files of Moody's Blender tools a list of layers copies in, by the path in the image."""
    wanted = blender_tool_files()
    return {remote: Path(step[0]).name for kind, *step, remote in (s for s in steps if s[0] == "file") if remote in wanted}


def test_the_workspace_image_has_the_blender_apps_own_blender_layer_first_and_moodys_blender_tools_over_it(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sandbox.modal.Image, "from_registry", lambda _reference: Layers())
    workspace = sandbox.cutroom_image().steps
    install = [("run", command) for command in sandbox.blender_install()]
    assert workspace[: len(install)] == install, "first on the base image, so Modal takes the layer the Blender app built"
    monkeypatch.setattr(sandbox, "with_session", lambda image, app: image)
    app = sandbox.session_image("blender").steps
    assert app[: len(install)] == install
    for steps in (workspace, app, sandbox.unreal_desktop(Layers()).steps):
        assert blender_tools_on(steps) == blender_tool_files()
        assert all(Path(step[1]).is_file() for step in steps if step[0] == "file" and step[2] in blender_tool_files())


def test_every_module_the_blender_tools_import_inside_blender_is_in_the_images() -> None:
    folder = Path(__file__).with_name("blender")
    imported = set()
    for name in sandbox.BLENDER_PARTS:
        for found in re.findall(r"^ *import (\w+)", (folder / name).read_text(), re.MULTILINE):
            if (folder / f"{found}.py").is_file():
                imported.add(f"{found}.py")
    assert imported <= set(sandbox.BLENDER_PARTS)


def test_the_cut_rooms_image_alone_proves_the_shader_renderer_and_does_so_above_the_studios_python() -> None:
    render = ("run", f"RUN sh {sandbox.SHARE}/skills/install.sh render {sandbox.SKILLS_ROOT} {sandbox.HYPERFRAMES_ROOT}/chrome/chrome")
    studio = ("run", f"RUN sh {sandbox.SHARE}/studio/install.sh verify")
    steps = sandbox.with_session(Layers(), "cutroom").steps
    assert steps.index(render) == steps.index(studio) + 1, "Playwright is the studio's Python's, so the proof follows it"
    above = [step for step in steps[steps.index(render) + 1 :] if step[0] == "run"]
    assert above == [*world_kit_steps(), *blood_steps(), *bloodshot_steps(), *retina_steps(), *sound_steps()], "only the kits and their proofs run above it"
    assert render not in sandbox.with_session(Layers(), "blender").steps, "an image without the skills proves none"


def world_kit_steps() -> tuple[tuple[str, str], tuple[str, str]]:
    """The two steps that write the walkable-worlds kit into the image and prove it."""
    install = f"sh {sandbox.SHARE}/skills/install.sh"
    return (
        ("run", f"RUN {install} kit {sandbox.SHARE}/skills/world-kit.md {sandbox.SHARE}/skills/world_kit.py {sandbox.WORLD_KIT}"),
        ("run", f"RUN {install} walk {sandbox.WORLD_KIT} {sandbox.HYPERFRAMES_ROOT}/chrome/chrome"),
    )


def test_the_cut_rooms_image_writes_the_world_kit_from_its_page_and_proves_it_under_the_small_files_alone() -> None:
    page, extractor = sandbox.world_kit()
    repository = Path(__file__).resolve().parents[2]
    assert page == repository / "moody" / "skills" / "walkable-worlds" / "references" / "kit.md"
    assert extractor == Path(__file__).with_name("skills") / "world_kit.py"
    steps = sandbox.with_session(Layers(), "cutroom").steps
    given = steps.index(("file", str(page), f"{sandbox.SHARE}/skills/world-kit.md"))
    kit, walk = (steps.index(step) for step in world_kit_steps())
    assert given < kit == walk - 1, "the kit is written from the page it was given, then proven"
    assert steps.index(("file", str(extractor), f"{sandbox.SHARE}/skills/world_kit.py")) < given, "the page, which changes most, comes last"
    above = [step for step in steps[walk + 1 :] if step[0] == "run"]
    assert above == [*blood_steps(), *bloodshot_steps(), *retina_steps(), *sound_steps()], "and only Blood's, Bloodshot's, Retina's, and the sound kit's steps run above the proof"
    assert world_kit_steps()[0] not in sandbox.with_session(Layers(), "blender").steps


def blood_steps() -> tuple[tuple[str, str], ...]:
    """The steps that put Blood and Moody's kit on the workspace and prove them."""
    install = f"sh {sandbox.SHARE}/blood/install.sh"
    return (
        ("run", f"RUN selkies-privileged-files run {install} packages"),
        ("run", f"RUN {install} toolchain {sandbox.SHARE}/blood/blood.lock"),
        ("run", f"RUN {install} kit {sandbox.BLOOD_KIT}"),
        ("run", f"RUN {install} prove {sandbox.BLOOD_KIT}"),
    )


def test_the_workspace_image_alone_gets_blood_above_every_heavy_layer_and_the_kit_above_the_compiler() -> None:
    folder = Path(__file__).with_name("blood")
    steps = sandbox.with_session(Layers(), "cutroom").steps
    packages, toolchain, kit, prove = (steps.index(step) for step in blood_steps())
    given = steps.index(("dir", str(folder), sandbox.BLOOD_KIT))
    assert steps.index(world_kit_steps()[1]) < packages < toolchain < given < kit == prove - 1, "a change to the kit downloads no compiler"
    assert steps[prove + 1] == bloodshot_files()[0], "and Bloodshot's layers alone are above the proof"
    heavy = sandbox.with_score_instruments(Layers()).steps
    assert not set(blood_steps()) & set(heavy) and str(folder) not in str(heavy) and f"{sandbox.SHARE}/blood" not in str(heavy), (
        "nothing of Blood is at or under the instruments"
    )
    assert blood_steps()[0] not in sandbox.with_session(Layers(), "blender").steps


def test_the_blood_compiler_is_pinned_once_by_version_and_checksum_and_checked_before_it_is_unpacked() -> None:
    folder = Path(__file__).with_name("blood")
    pins = [line for line in (folder / "blood.lock").read_text().splitlines() if not line.startswith("#")]
    assert len(pins) == 1 and re.fullmatch(r"\d+\.\d+\.\d+ [0-9a-f]{64}", pins[0]), pins
    script = (folder / "install.sh").read_text()
    assert script.index("sha256sum -c") < script.index("tar -xzf"), "the checksum is checked before anything is unpacked"
    version = pins[0].split()[0]
    assert version not in script, "the version is read from the lock"
    assert f"TOOLCHAIN = '{version}';" in (folder / "cli" / "compiler.ts").read_text(), "new scenes pin the installed release"
    for manifest in folder.rglob("workspace.blood"):
        assert "toolchain" not in manifest.read_text() or version in manifest.read_text(), f"{manifest} pins another compiler"


def bloodshot_steps() -> tuple[tuple[str, str], ...]:
    """The steps that put Bloodshot and Moody's kit on the workspace and prove them."""
    install = f"sh {sandbox.SHARE}/bloodshot/install.sh"
    return (
        ("run", "RUN chown 1000:1000 /etc"),
        ("run", f"RUN selkies-privileged-files run {install} packages"),
        ("run", f"RUN {install} engine {sandbox.SHARE}/bloodshot/bloodshot.lock"),
        ("run", f"RUN {install} kit {sandbox.BLOODSHOT_KIT}"),
        ("run", f"RUN {install} prove {sandbox.BLOODSHOT_KIT}"),
    )


def bloodshot_files() -> tuple[tuple[str, str, str], ...]:
    """The files the Bloodshot steps read: the installer, then the compiler wrapper and the lock."""
    folder = Path(__file__).with_name("bloodshot")
    return tuple(("file", str(folder / name), f"{sandbox.SHARE}/bloodshot/{name}") for name in ("install.sh", "cc.sh", "bloodshot.lock"))


def test_the_workspace_image_alone_gets_bloodshot_above_blood_and_the_kit_above_the_engine() -> None:
    folder = Path(__file__).with_name("bloodshot")
    steps = sandbox.with_session(Layers(), "cutroom").steps
    owned, packages, engine, kit, prove = (steps.index(step) for step in bloodshot_steps())
    script, wrapper, lock = (steps.index(step) for step in bloodshot_files())
    given = steps.index(("dir", str(folder), sandbox.BLOODSHOT_KIT))
    assert steps.index(blood_steps()[-1]) < script < owned < packages < wrapper < lock < engine < given < kit == prove - 1, (
        "a change to the kit downloads no engine"
    )
    assert owned == packages - 1, "ldconfig writes its cache there, after files copied under it"
    assert steps[prove + 1] == retina_files()[0], "and Retina's layers alone are above the proof"
    heavy = sandbox.with_score_instruments(Layers()).steps
    assert str(folder) not in str(heavy) and f"{sandbox.SHARE}/bloodshot" not in str(heavy), "nothing of it is under the instruments"
    assert bloodshot_steps()[0] not in sandbox.with_session(Layers(), "blender").steps


def retina_steps() -> tuple[tuple[str, str], ...]:
    """The steps that put Retina and Moody's kit on the workspace and prove them."""
    install = f"sh {sandbox.SHARE}/retina/install.sh"
    return (
        ("run", f"RUN selkies-privileged-files run {install} packages"),
        ("run", f"RUN {install} engine {sandbox.SHARE}/retina/retina.lock"),
        ("run", f"RUN {install} kit {sandbox.RETINA_KIT}"),
        ("run", f"RUN {install} prove {sandbox.RETINA_KIT}"),
    )


def retina_files() -> tuple[tuple[str, str, str], ...]:
    """The files the Retina steps read: the installer, then the patch and the lock."""
    folder = Path(__file__).with_name("retina")
    return tuple(("file", str(folder / name), f"{sandbox.SHARE}/retina/{name}") for name in ("install.sh", "cpu.patch", "retina.lock"))


def test_the_workspace_image_alone_gets_retina_above_bloodshot_and_the_kit_above_the_engine() -> None:
    folder = Path(__file__).with_name("retina")
    steps = sandbox.with_session(Layers(), "cutroom").steps
    packages, engine, kit, prove = (steps.index(step) for step in retina_steps())
    script, patch, lock = (steps.index(step) for step in retina_files())
    given = steps.index(("dir", str(folder), sandbox.RETINA_KIT))
    assert steps.index(bloodshot_steps()[-1]) < script < packages < patch < lock < engine < given < kit == prove - 1, (
        "Retina takes Bloodshot's compiler, and a change to the kit downloads no engine"
    )
    assert steps[prove + 1] == sound_core()[0], "and the sound kit's layers alone are above the proof"
    heavy = sandbox.with_score_instruments(Layers()).steps
    assert str(folder) not in str(heavy) and f"{sandbox.SHARE}/retina" not in str(heavy), "nothing of it is under the instruments"
    assert retina_steps()[0] not in sandbox.with_session(Layers(), "blender").steps


SOUND = Path(__file__).with_name("sound")
SOUND_INSTALL = f"sh {sandbox.SHARE}/sound/install.sh"


def sound_core() -> list[tuple[str, ...]]:
    """The files the sampled instruments and the index are made with, and nothing of the other commands."""
    core = f"{sandbox.SHARE}/sound/core"
    return [
        *(("file", str(SOUND / "moody_sound" / name), f"{core}/moody_sound/{name}") for name in sandbox.SOUND_CORE),
        ("dir", str(SOUND / "moody_sound" / "libraries"), f"{core}/moody_sound/libraries"),
        ("dir", str(SOUND / "instruments"), f"{core}/instruments"),
    ]


def sound_steps() -> tuple[tuple[str, str], ...]:
    """The steps that make the sound kit's instruments, index, and page kit on the workspace, prove them, and run their tests."""
    shared = f"{sandbox.SHARE}/sound"
    return (
        ("run", f"RUN {SOUND_INSTALL} samples {shared}/sound.lock {shared}/core"),
        ("run", f"RUN {SOUND_INSTALL} index {shared}/core"),
        ("run", f"RUN {SOUND_INSTALL} web {shared}/web {sandbox.SOUND_KIT}"),
        ("run", f"RUN {SOUND_INSTALL} kit {sandbox.SOUND_KIT}"),
        ("run", f"RUN {SOUND_INSTALL} verify {sandbox.SOUND_KIT}"),
        ("run", f"RUN {SOUND_INSTALL} test {sandbox.SOUND_KIT} {shared}/tests {shared}/tests/test.lock"),
    )


def library_steps(extent: str = "") -> list[tuple[str, str]]:
    """The steps that put the downloaded sound libraries on a machine."""
    lock = f"{sandbox.SHARE}/sound/sound.lock{extent}"
    return [
        ("run", f"RUN selkies-privileged-files run {SOUND_INSTALL} packages"),
        ("run", f"RUN {SOUND_INSTALL} surge {lock}"),
        ("run", f"RUN {SOUND_INSTALL} plugins {lock}"),
    ]


def test_the_workspace_gets_the_sound_libraries_under_the_skills_and_the_sound_kit_above_every_other(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sandbox, "cutroom_tools", Layers)
    heavy = sandbox.cutroom_image().steps
    at = [heavy.index(step) for step in library_steps()]
    instruments = heavy.index(sandbox.with_score_instruments(Layers()).steps[-1])
    skills = next(index for index, step in enumerate(heavy) if step[-1].startswith(f"{sandbox.SKILLS_ROOT}"))
    assert instruments < at[0] < at[1] < at[2] < skills, "a change above them downloads none again"
    assert heavy.index(("file", str(SOUND / "cardinal_art.py"), f"{sandbox.SHARE}/sound/cardinal_art.py")) < at[2], "which takes the pictures out of Cardinal"
    steps = sandbox.with_session(Layers(), "cutroom").steps
    core = [steps.index(step) for step in sound_core()]
    made = [steps.index(step) for step in sound_steps()]
    given = steps.index(("dir", str(SOUND), sandbox.SOUND_KIT))
    assert steps.index(retina_steps()[-1]) < core[0] < core[-1] < made[0] < made[1] < given < made[2], "a change to another command measures no patch again"
    assert made[2:5] == [made[2], made[2] + 1, made[2] + 2]
    assert steps[made[4] + 1] == ("dir", str(sandbox.sound_experiments()), f"{sandbox.SOUND_KIT}/experiments")
    tests = f"{sandbox.SHARE}/sound/tests"
    assert steps[made[4] + 2 : made[5]] == [("file", str(SOUND / name), f"{tests}/{name}") for name in ("test.lock", *sandbox.SOUND_TESTS)]
    assert all(step[0] == "file" for step in steps[made[5] + 1 :])
    assert sound_steps()[0] not in sandbox.with_session(Layers(), "blender").steps


def test_every_test_that_needs_the_sound_libraries_runs_as_the_workspace_is_built() -> None:
    needing = {path.name for path in SOUND.glob("test_*.py") if re.search(r"^pytestmark = .*places\.index\(\)", path.read_text(), re.MULTILINE)}
    assert needing == set(sandbox.SOUND_TESTS)


def test_the_sound_kits_core_imports_nothing_that_is_not_given_with_it() -> None:
    given = {name.removesuffix("/__init__.py").removesuffix(".py") for name in sandbox.SOUND_CORE} | {"libraries"}
    for file in [*(SOUND / "moody_sound" / name for name in sandbox.SOUND_CORE), *(SOUND / "moody_sound" / "libraries").glob("*.py")]:
        if file.name == "notes.py":
            continue
        for module, names in re.findall(r"^ *from moody_sound(?:\.(\w+))?[\w.]* import ([\w, ]+)", file.read_text(), re.MULTILINE):
            assert {module or name.split(" as ")[0].strip() for name in names.split(",")} <= given, file


def test_the_page_kit_is_built_into_the_workspace_and_the_build_fails_where_a_file_of_it_is_missing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    steps = sandbox.with_sound(Layers()).steps
    web = Path(__file__).resolve().parents[2] / "moody" / "web"
    shared = f"{sandbox.SHARE}/sound/web"
    built = steps.index(sound_steps()[2])
    for given in (
        ("dir", str(web / "src" / "soundmap"), f"{shared}/src/soundmap"),
        ("file", str(web / "src" / "lib" / "narrow.ts"), f"{shared}/src/lib/narrow.ts"),
        ("file", str(web / "scripts" / "soundmap.ts"), f"{shared}/scripts/soundmap.ts"),
        ("file", str(SOUND / "bundler" / "package-lock.json"), f"{shared}/package-lock.json"),
    ):
        assert steps.index(given) < built
    names = ("soundmap.js", "soundmap.mjs", "soundmap-maps.js", "soundmap-maps.mjs", "mappings.json", "presets.json")
    kit = tmp_path / "kit"
    (kit / "web").mkdir(parents=True)
    (kit / "moody-sound").write_text("")
    (tmp_path / "usr/local/bin").mkdir(parents=True)
    run = ["sh", str(SOUND / "install.sh"), "kit", str(kit)]
    for name in names:
        refused = subprocess.run(run, env={**os.environ, "DESTDIR": str(tmp_path)}, capture_output=True, text=True, check=False)
        assert refused.returncode == 1 and f"no {name}" in refused.stderr
        (kit / "web" / name).write_text("{}")
    subprocess.run(run, env={**os.environ, "DESTDIR": str(tmp_path)}, check=True)
    assert (tmp_path / "usr/local/bin/moody-sound").resolve() == kit / "moody-sound"


def test_the_bundler_the_workspace_builds_the_page_kit_with_is_the_sites() -> None:
    lock = json.loads((SOUND / "bundler" / "package-lock.json").read_text())["packages"]
    site = json.loads((Path(__file__).resolve().parents[2] / "moody" / "web" / "package-lock.json").read_text())["packages"]
    assert lock["node_modules/rolldown"]["integrity"] == site["node_modules/rolldown"]["integrity"]


def test_soundcraft_alone_gets_the_plug_ins_a_person_plays_under_the_application(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sandbox.modal.Image, "from_registry", lambda _reference: Layers())
    monkeypatch.setattr(sandbox, "with_session", lambda image, app: image)
    steps = sandbox.session_image("soundcraft").steps
    heavy = [steps.index(step) for step in library_steps(" full")]
    built = next(index for index, step in enumerate(steps) if "sound/build.sh plugins" in step[-1])
    samples = next(index for index, step in enumerate(steps) if f"{SOUND_INSTALL} samples" in step[-1])
    application = next(index for index, step in enumerate(steps) if "craft/install.sh soundcraft" in step[-1])
    assert heavy == sorted(heavy) and built < heavy[0] and heavy[-1] < samples < steps.index(("run", f"RUN {SOUND_INSTALL} verify")) < application
    assert steps[built][-1].endswith("sound/build.sh clean") and steps[samples][-1].endswith("rm -rf /var/tmp/moody-sound"), "neither the compilers nor the downloads stay"
    assert all(Path(step[1]).exists() for step in steps if step[0] != "run")
    assert SOUND_INSTALL not in str(sandbox.session_image("filmcraft").steps)


def test_every_download_of_the_sound_libraries_is_pinned_and_checked_before_it_is_opened() -> None:
    lock = [line for name in ("sound.lock", "build.lock") for line in (SOUND / name).read_text().splitlines() if line and not line.startswith("#")]
    for line in lock:
        assert re.fullmatch(
            r"(archive|freepats) \S+ [0-9a-f]{64} https://\S+|commit \w+ [0-9a-f]{40} https://\S+\.git|source \w+ https://\S+/[0-9a-f]{40}|[0-9a-f]{64}  (vsco|vcsl)/.+", line
        ), line
    recipes = (SOUND / "instruments" / "samples.txt").read_text()
    for line in lock:
        if re.match(r"[0-9a-f]{64}  ", line):
            assert line.split("  ", 1)[1] in recipes, "no recording is downloaded that nothing is made of"


def test_the_control_planes_layout_gives_the_page_kits_sources_it_carries(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sandbox, "HERE", tmp_path / "root" / "launcher")
    with pytest.raises(FileNotFoundError, match="no moody/web/src/soundmap"):
        sandbox.soundmap_sources()
    web = tmp_path / "root" / "soundmap-web"
    for name in ("src/soundmap/index.ts", "src/lib/narrow.ts", "scripts/soundmap.ts"):
        (web / name).parent.mkdir(parents=True, exist_ok=True)
        (web / name).touch()
    assert sandbox.soundmap_sources() == (web / "src" / "soundmap", web / "src" / "lib" / "narrow.ts", web / "scripts" / "soundmap.ts")


def test_the_control_planes_layout_gives_the_experiments_from_the_skills_it_carries(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sandbox, "HERE", tmp_path / "root" / "launcher")
    with pytest.raises(FileNotFoundError, match="no sound-and-image skill"):
        sandbox.sound_experiments()
    pages = tmp_path / "root" / "skills" / "sound-and-image" / "experiments"
    pages.mkdir(parents=True)
    (pages / "starter.html").touch()
    assert sandbox.sound_experiments() == pages


def test_the_control_planes_layout_gives_the_world_kit_from_the_skills_it_carries(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    launcher = tmp_path / "root" / "launcher"
    launcher.mkdir(parents=True)
    monkeypatch.setattr(sandbox, "HERE", launcher)
    with pytest.raises(FileNotFoundError, match="no walkable-worlds kit.md"):
        sandbox.world_kit()
    page = tmp_path / "root" / "skills" / "walkable-worlds" / "references" / "kit.md"
    page.parent.mkdir(parents=True)
    page.write_text("")
    assert sandbox.world_kit() == (page, launcher / "skills" / "world_kit.py")


def test_the_control_planes_layout_gives_the_same_when_no_checkout_is_beside_it(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    launcher = tmp_path / "root" / "launcher"
    launcher.mkdir(parents=True)
    monkeypatch.setattr(sandbox, "HERE", launcher)
    with pytest.raises(FileNotFoundError, match="no moody/skills-upstream"):
        sandbox.upstream_skills()
    (tmp_path / "root" / "skills-upstream").mkdir()
    (tmp_path / "root" / "skills-upstream" / "lock.json").write_text("{}")
    (tmp_path / "root" / "upstream_skills.py").write_text("")
    assert sandbox.upstream_skills() == (tmp_path / "root" / "skills-upstream", tmp_path / "root" / "upstream_skills.py")
