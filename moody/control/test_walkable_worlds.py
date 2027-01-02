# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The walkable-worlds skill's starter kit: the files the workspace image holds, and what they must agree with.

The kit's one source is `moody/skills/walkable-worlds/references/kit.md`, one
fenced block under each file's name; the workspace image writes the files out
of it as it is built, with `addons/modal/skills/world_kit.py`, into the folder
a world starts as a copy of (`WORLD_KIT` in `addons/modal/sandbox.py`), and
these tests run that same extractor. What is held here: every file of the kit,
and only those, comes out of `kit.md`, and `starter.md` holds prose alone; the
route test passes on the example world as written and fails on a plan whose
waypoint is walled off (where Node is installed); the browser check frames the
page under the artifact frame's own policy (`genui.artifact_frame_policy`),
without the `frame-ancestors` directive only the outer page needs, in an outer
page with the viewport tag the studio's own page has, so its phone pass is laid
out as a phone lays the studio out; the build
refuses a page over the size the `artifact` tool takes (`agent_preview.ARTIFACT_BYTES`)
and says what the starter says when its packages are missing; the check is
valid Python; and the folder and package versions the prose names are the ones
the image has. Building and checking a page in the image is the image's own
proof (`skills/install.sh walk`).
"""

from __future__ import annotations

import ast
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import agent_preview
import genui

REFERENCES = Path(__file__).resolve().parent.parent / "skills" / "walkable-worlds" / "references"
KIT_PAGE = REFERENCES / "kit.md"
STARTER = REFERENCES / "starter.md"
MODAL = Path(__file__).resolve().parents[2] / "addons" / "modal"
STUDIO_PAGE = Path(__file__).resolve().parent.parent / "web" / "app" / "index.html"
EXTRACTOR = MODAL / "skills" / "world_kit.py"
spec = importlib.util.spec_from_file_location("world_kit", EXTRACTOR)
world_kit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(world_kit)
runs_node = pytest.mark.skipif(shutil.which("node") is None, reason="Node, which runs the kit's route test, is not installed here")


def kit_files() -> dict[str, str]:
    """Every file of the kit by name, read from `kit.md` as the image reads it."""
    return world_kit.kit_files(KIT_PAGE.read_text())


def write_kit(folder: Path) -> Path:
    """The kit written into `folder/worlds/example` by the extractor the image runs, as the image runs it."""
    world = folder / "worlds" / "example"
    world.parent.mkdir(parents=True)
    done = subprocess.run([sys.executable, str(EXTRACTOR), str(KIT_PAGE), str(world)], capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    return world


def test_every_file_of_the_kit_comes_out_of_its_page_by_its_heading_and_only_those(tmp_path):
    world = write_kit(tmp_path)
    assert {path.name for path in world.iterdir()} == world_kit.FILES == set(kit_files())
    assert all((world / name).read_text() == text for name, text in kit_files().items())


def test_the_starter_holds_prose_and_no_file_of_the_kit():
    assert not any(world_kit.HEADING.match(line) for line in STARTER.read_text().splitlines())
    assert len(STARTER.read_bytes()) < 12 * 1024


def test_a_page_missing_a_file_or_holding_one_twice_is_refused():
    text = KIT_PAGE.read_text()
    with pytest.raises(ValueError, match="not \\["):
        world_kit.kit_files(text.replace("### `walk.mjs`", "### walk"))
    with pytest.raises(ValueError, match="2 fenced blocks"):
        world_kit.kit_files(text + "\n```js\nmore\n```\n")


def test_the_folder_the_prose_copies_is_where_the_image_puts_the_kit():
    folder = re.search(r'^WORLD_KIT = "(.+)"$', (MODAL / "sandbox.py").read_text(), re.MULTILINE).group(1)
    assert f"cp -r --no-preserve=mode {folder} worlds/NAME" in STARTER.read_text()
    assert f"`{folder}`" in KIT_PAGE.read_text()


def test_the_image_pins_the_packages_at_the_versions_the_prose_installs_where_it_lacks_them():
    named = dict(re.findall(r"\b(three|esbuild)@(\d+\.\d+\.\d+)\b", KIT_PAGE.read_text()))
    assert set(named) == {"three", "esbuild"}
    package = json.loads((MODAL / "skills" / "package.json").read_text())
    lock = json.loads((MODAL / "skills" / "package-lock.json").read_text())
    for name, version in named.items():
        assert package["dependencies"][name] == version
        assert lock["packages"][f"node_modules/{name}"]["version"] == version


def test_the_build_says_what_the_starter_says_when_its_packages_are_missing():
    said = re.search(r"`(build FAILED: esbuild and three are not on\s+NODE_PATH\.)`", STARTER.read_text()).group(1)
    assert " ".join(said.split()) in kit_files()["build.cjs"]


@runs_node
def test_the_example_world_passes_its_route_test_as_written(tmp_path):
    world = write_kit(tmp_path)
    done = subprocess.run(["node", "worlds/example/route.test.mjs"], cwd=tmp_path, capture_output=True, text=True, timeout=120)
    assert done.returncode == 0, done.stderr
    assert done.stdout.startswith("route ok:"), done.stdout
    assert (world / "plan.mjs").is_file()


@runs_node
def test_a_waypoint_walled_off_from_the_spawn_fails_the_route_test_with_its_name(tmp_path):
    world = write_kit(tmp_path)
    walls = (
        "\nconst last = plan.route[plan.route.length - 1];\n"
        "for (const [dx, dz, w, d] of [[-1.2, 0, 0.2, 2.6], [1.2, 0, 0.2, 2.6], [0, -1.2, 2.6, 0.2], [0, 1.2, 2.6, 0.2]]) {\n"
        "  plan.blockers.push({ id: 'test-wall', x: last.x + dx, z: last.z + dz, w, d, h: 2 });\n"
        "}\n"
    )
    (world / "plan.mjs").write_text((world / "plan.mjs").read_text() + walls)
    done = subprocess.run(["node", "worlds/example/route.test.mjs"], cwd=tmp_path, capture_output=True, text=True, timeout=120)
    assert done.returncode != 0
    last = re.findall(r"label: '([^']+)'", kit_files()["plan.mjs"])[-1]
    assert f"waypoint '{last}'" in done.stderr and "cannot be reached from the spawn" in done.stderr, done.stderr


def check_constant(name: str) -> str:
    """The string the browser check assigns to `name` at its top level, read without running it."""
    found = [
        ast.literal_eval(node.value)
        for node in ast.parse(kit_files()["check.py"]).body
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets)
    ]
    assert found, f"check.py assigns {name} at its top level"
    return found[0]


def test_the_browser_check_frames_the_page_under_the_artifact_frames_own_policy():
    policy = check_constant("FRAME_POLICY")
    served = genui.artifact_frame_policy("", genui.catalog())
    assert policy == re.sub(r"; frame-ancestors [^;]*$", "", served)
    assert "frame-ancestors" not in policy


def test_the_browser_checks_outer_page_has_the_viewport_tag_the_studios_page_has():
    studio = re.search(r'<meta name="viewport" content="([^"]*)"', STUDIO_PAGE.read_text())
    assert studio, f"{STUDIO_PAGE} states its viewport as a meta tag"
    assert check_constant("VIEWPORT") == studio.group(1)
    assert "<meta name='viewport' content='{VIEWPORT}'>" in kit_files()["check.py"]


def test_the_build_refuses_a_page_over_what_the_artifact_tool_takes():
    limit = re.search(r"^const LIMIT = (\d+);$", kit_files()["build.cjs"], re.MULTILINE)
    assert limit, "build.cjs states its limit as `const LIMIT = <bytes>;`"
    assert int(limit.group(1)) == agent_preview.ARTIFACT_BYTES


def test_the_browser_check_is_valid_python():
    compile(kit_files()["check.py"], "check.py", "exec")
