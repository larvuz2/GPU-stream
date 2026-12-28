"""The Blood scenes' Node tests, run from pytest: the host and the page builder alone, then a scene built by the
installed commands and opened in a browser as Moody shows it. The second needs the Blood compiler and Chromium.
"""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent


def node(*arguments: str) -> None:
    """Run Node on TypeScript in this folder, failing with what it printed."""
    command = ["node", "--experimental-strip-types", "--disable-warning=ExperimentalWarning", *arguments]
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=600)
    assert result.returncode == 0, result.stdout + result.stderr


def compiler() -> str | None:
    """The Blood compiler the commands would find, or None."""
    places = [os.environ.get("MOODY_BLOOD"), shutil.which("blood"), str(Path.home() / ".blood/bin/blood"), "/opt/blood/blood"]
    return next((place for place in places if place and os.access(place, os.X_OK)), None)


def browser() -> bool:
    """Whether Playwright is there and can start its browser."""
    script = "import { launch } from './cli/browser.ts'; const browser = await launch(); await browser.close();"
    command = ["node", "--experimental-strip-types", "--disable-warning=ExperimentalWarning", "--input-type=module", "-e", script]
    return subprocess.run(command, cwd=ROOT, capture_output=True, timeout=120).returncode == 0


@pytest.fixture(scope="module", autouse=True)
def node_present() -> None:
    """Skip everything where there is no Node."""
    if shutil.which("node") is None:
        pytest.skip("Node is not installed")


def test_the_host_and_the_page_builder() -> None:
    node("--test", "tests/host.test.ts")


def test_the_encoder_frames_its_commands(tmp_path: Path) -> None:
    blood = compiler()
    if blood is None:
        pytest.skip("the Blood compiler is not installed")
    shutil.copytree(ROOT / "kit", tmp_path / "kit")
    (tmp_path / "workspace.blood").write_text('Workspace {\n    members: ["kit/moody"]\n}\n')
    result = subprocess.run([blood, "test"], cwd=tmp_path, capture_output=True, text=True, timeout=300)
    assert result.returncode == 0, result.stdout + result.stderr


def test_a_scene_in_a_browser() -> None:
    if compiler() is None:
        pytest.skip("the Blood compiler is not installed")
    if not browser():
        pytest.skip("Playwright with Chromium is not installed")
    node("--test", "--test-concurrency=1", "tests/scene.test.ts")


def test_no_template_flashes() -> None:
    if compiler() is None:
        pytest.skip("the Blood compiler is not installed")
    if not browser():
        pytest.skip("Playwright with Chromium is not installed")
    node("--test", "tests/flash.test.ts")


def test_the_three_kind_in_a_browser() -> None:
    if compiler() is None:
        pytest.skip("the Blood compiler is not installed")
    found = subprocess.run(
        ["node", "-e", "require.resolve('three'); require.resolve('esbuild')"], cwd=ROOT, capture_output=True, timeout=60,
    )
    if found.returncode != 0:
        pytest.skip("three and esbuild are not on NODE_PATH")
    if not browser():
        pytest.skip("Playwright with Chromium is not installed")
    node("--test", "--test-concurrency=1", "three/tests/page.test.ts", "three/tests/site.test.ts")
