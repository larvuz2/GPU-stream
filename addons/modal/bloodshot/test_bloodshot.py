# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""`moody-bloodshot` over a stand-in engine, its pins and its templates, then a film made, checked, and rendered by
the installed engine where there is one (`MOODY_BLOODSHOT_ENGINE`, else `/opt/bloodshot/engine`).
"""

import argparse
import os
import re
import subprocess
from pathlib import Path

import pytest

import moody_bloodshot as mb

ROOT = Path(__file__).resolve().parent
ENGINE = Path(os.environ.get("MOODY_BLOODSHOT_ENGINE", "/opt/bloodshot/engine"))


def write(path: Path, text: str = "") -> Path:
    """`path` holding `text`, its folders made."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


@pytest.fixture
def home(tmp_path: Path) -> mb.Home:
    """A stand-in engine, read-only as the image's is, and one template."""
    engine = tmp_path / "engine"
    for name, text in {
        "workspace.blood": "Workspace {}\n",
        "pkg/abi/package.blood": "Package {}\n",
        "src/gpu/a.blood": "namespace bloodshot.gpu\n",
        "src/examples/flagship/celadon.blood": "namespace bloodshot.celadon\n",
        "src/cli/sheet.blood": "namespace bloodshot.sheet_cli\n",
        "tools/catalog.blood": "namespace tools.catalog\n",
        "assets/fonts/anton.ttf": "engine font",
    }.items():
        write(engine / name, text)
    write(tmp_path / "templates/title-card/main.blood", "/// A title card.\nnamespace bloodshot.title_card\nfn f() { bloodshot.title_card.g() }\n")
    for path in [*engine.rglob("*"), engine]:
        path.chmod(0o555 if path.is_dir() else 0o444)
    yield mb.Home(engine, tmp_path / "native", tmp_path / "templates", tmp_path / "cache", tmp_path / "cc")
    for path in [engine, *engine.rglob("*")]:
        path.chmod(0o755)


def options(**given: object) -> argparse.Namespace:
    """The options of a film command, unset ones as the parser leaves them."""
    return argparse.Namespace(**{"shape": "wide", "size": None, "fps": None, "samples": None, "set": None, "spp": None} | given)


@pytest.mark.parametrize("name", ["a", "intro", "launch-film-2", "a" * 40])
def test_a_film_name_is_lowercase_letters_digits_and_hyphens(name: str) -> None:
    assert mb.check_name(name) == name


@pytest.mark.parametrize("name", ["", "Intro", "2d", "-a", "a-", "a_b", "a/b", "..", "a b", "a;rm", "a\n", "a" * 41])
def test_a_name_that_could_be_a_path_or_a_flag_is_refused(name: str) -> None:
    with pytest.raises(mb.Refused):
        mb.check_name(name)


def test_a_new_film_takes_its_own_namespace_and_writable_files(home: mb.Home, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    project = tmp_path / "project"
    project.mkdir()
    monkeypatch.chdir(project)
    mb.new(home, argparse.Namespace(name="my-film", template="title-card"))
    text = (project / "bloodshot/my-film/main.blood").read_text()
    assert "namespace bloodshot.my_film\n" in text and "bloodshot.my_film.g()" in text and "title_card" not in text
    assert mb.film_folder("my-film") == Path("bloodshot/my-film")
    with pytest.raises(mb.Refused, match="already there"):
        mb.new(home, argparse.Namespace(name="my-film", template="title-card"))
    for taken in ("gpu", "main"):
        with pytest.raises(mb.Refused, match="already uses"):
            mb.new(home, argparse.Namespace(name=taken, template="title-card"))
    write(project / "bloodshot/my-film/main.blood", "namespace bloodshot.other\n")
    with pytest.raises(mb.Refused, match="must declare"):
        mb.film_folder("my-film")


def test_the_working_tree_holds_the_engine_and_exactly_the_one_film(home: mb.Home, tmp_path: Path) -> None:
    tree = mb.prepare_tree(home)
    assert (tree / "pkg/abi/package.blood").is_file() and (tree / "assets/fonts/anton.ttf").is_file()
    assert not (tree / "src/examples").exists()
    assert "namespace bloodshot.moody_stub\n" in (tree / "src/cli/moody_stub.blood").read_text(), "upstream's tools are left out"
    assert not (tree / "src/cli/sheet.blood").exists()
    first, second = tmp_path / "one/bloodshot/a", tmp_path / "two/bloodshot/b"
    for folder in (first, second):
        write(folder / "main.blood")
        write(folder / "parts/more.blood")
        write(folder / "out/a.mp4")
    mb.sync_film(tree, first, "a")
    mb.sync_film(tree, second, "b")
    assert sorted(str(p.relative_to(tree / "src/examples")) for p in (tree / "src/examples").rglob("*.*")) == [
        "moody/b/main.blood",
        "moody/b/parts/more.blood",
    ]


def test_a_symlink_in_a_film_is_refused(tmp_path: Path) -> None:
    write(tmp_path / "film/main.blood")
    (tmp_path / "film/secret").symlink_to("/etc/passwd")
    with pytest.raises(mb.Refused, match="symlink"):
        mb.film_files(tmp_path / "film")


def test_a_films_assets_are_laid_over_the_engines(home: mb.Home, tmp_path: Path) -> None:
    write(tmp_path / "film/assets/fonts/anton.ttf", "the film's")
    write(tmp_path / "film/assets/logo.png", "logo")
    write(tmp_path / "films/key/film")
    with mb.stage(home, tmp_path / "films/key/film", tmp_path / "film") as run:
        assert (run / "assets/fonts/anton.ttf").read_text() == "the film's" and (run / "assets/logo.png").read_text() == "logo"
        assert (run / "target").is_dir()
    assert not run.exists()
    assert (home.engine / "assets/fonts/anton.ttf").read_text() == "engine font"


def test_the_compilers_paths_are_named_as_the_projects(tmp_path: Path) -> None:
    tree = tmp_path / "tree"
    said = f"at src/examples/moody/a-b/main.blood:6:23\n  --> {tree}/src/examples/moody/a-b/part.blood:1:1\n src/stage/x.blood:2"
    assert mb.project_paths(said, tree, "a-b") == "at bloodshot/a-b/main.blood:6:23\n  --> bloodshot/a-b/part.blood:1:1\n src/stage/x.blood:2"


def test_each_shape_lays_out_at_scale_two_and_a_draft_keeps_its_points() -> None:
    assert mb.film_arguments(options(), False) == ["--size", "1920x1080", "--scale", "2"]
    assert mb.film_arguments(options(shape="tall"), False) == ["--size", "1080x1920", "--scale", "2"]
    assert mb.film_arguments(options(shape="square"), False) == ["--size", "1080x1080", "--scale", "2"]
    for shape, (width, height) in mb.SHAPES.items():
        draft = mb.film_arguments(options(shape=shape, samples="16"), True)
        assert draft == ["--size", f"{width // 2}x{height // 2}", "--scale", "1", "--fps", "30", "--shutter-samples", "1"]


def test_each_setting_is_passed_as_one_argument_and_never_to_a_shell() -> None:
    given = options(size="640x360", fps=24, samples="auto", set=["title=a b; rm -rf /"])
    assert mb.film_arguments(given, False) == [
        "--size", "640x360", "--scale", "2", "--fps", "24", "--shutter-samples", "auto", "--set", "title=a b; rm -rf /",
    ]
    assert "shell=True" not in (ROOT / "moody_bloodshot.py").read_text()


@pytest.mark.parametrize("given", [{"size": "11x10"}, {"size": "1920"}, {"fps": 999}, {"samples": "99"}, {"set": ["--no-audio"]}])
def test_a_value_out_of_range_is_refused(given: dict) -> None:
    with pytest.raises(mb.Refused):
        mb.film_arguments(options(**given), False)


def test_times_are_seconds_milliseconds_or_frames() -> None:
    assert [mb.seconds(text, 60) for text in ("1.5", "1.5s", "500ms", "f30")] == [1.5, 1.5, 0.5, 0.5]
    assert mb.Timeline(60, 150).frame("99") == 149
    for text in ("-1", "f1.5", "1m", "f3s"):
        with pytest.raises(mb.Refused):
            mb.seconds(text, 60)


def test_a_replaced_sound_is_cut_or_padded_to_the_picture_and_reads_files_alone() -> None:
    arguments = mb.sound_arguments(Path("/a.mp4"), Path("/concat:x.wav"), 1.5, 4.0, Path("/o.mp4"))
    assert arguments.count("-protocol_whitelist") == 2 and "file:/concat:x.wav" in arguments
    assert "atrim=start=1.500000" in arguments[arguments.index("-filter_complex") + 1] and "apad,atrim=duration=4.000000" in " ".join(arguments)
    assert arguments[arguments.index("-movflags") + 1] == "+faststart"


def test_the_engine_and_its_libraries_are_pinned_once_and_checked_before_they_are_unpacked() -> None:
    lines = [line.split() for line in (ROOT / "bloodshot.lock").read_text().splitlines() if not line.startswith("#")]
    pins = {line[0]: line[1:] for line in lines}
    assert sorted(pins) == ["bloodshot", "ffmpeg", "wgpu"] and len(lines) == 3
    assert re.fullmatch(r"[0-9a-f]{40}", pins["bloodshot"][0])
    assert re.fullmatch(r"[0-9a-f]{64}", pins["wgpu"][1]) and re.fullmatch(r"[0-9a-f]{64}", pins["ffmpeg"][2])
    script = (ROOT / "install.sh").read_text()
    assert script.index("sha256sum -c") < script.index("unzip -q") and "rev-parse HEAD" in script
    assert not any(value in script for values in pins.values() for value in values), "the pins are read from the lock"


def test_the_installer_leaves_the_images_blood_and_ffmpeg_alone() -> None:
    script = (ROOT / "install.sh").read_text()
    assert re.findall(r"/usr/local/\S+", script.split('case "${1-}"')[1]) == ["/usr/local/bin/moody-bloodshot"]
    assert "ldconfig" not in script


def test_the_packages_step_changes_nothing_the_image_already_holds() -> None:
    script = (ROOT / "install.sh").read_text()
    step = script.split("  packages)\n")[1].split(";;")[0]
    assert step.index("apt-get install -s") < step.index('[ -z "${changes}" ] || fail') < step.index('-y "$@"')
    assert all("--no-upgrade" in line for line in step.splitlines() if "apt-get install" in line)
    headers = re.search(r'^HEADERS="(.*)"$', script, re.MULTILINE).group(1).split()
    wanted = re.search(r"set -- (.*?)\n    apt-get", step, re.DOTALL).group(1).replace("\\", " ").split()
    assert headers and not set(headers) & set(wanted), "their dependencies would upgrade the image's"


def test_the_scripts_parse() -> None:
    for script in ("install.sh", "cc.sh", "moody-bloodshot"):
        subprocess.run(["sh", "-n", str(ROOT / script)], check=True)
    assert os.access(ROOT / "moody-bloodshot", os.X_OK)


def test_every_template_has_its_namespace_and_a_line_that_describes_it() -> None:
    folders = [folder for folder in (ROOT / "templates").iterdir() if folder.is_dir()]
    assert "explainer" in {folder.name for folder in folders}, "the image's proof makes its film from it"
    for folder in folders:
        mb.check_name(folder.name)
        text = (folder / "main.blood").read_text()
        assert text.startswith("///") or re.search(r"^///", text, re.MULTILINE), f"{folder.name} has no description"
        declared = re.search(r"^namespace\s+([\w.]+)", text, re.MULTILINE)
        assert declared and declared.group(1) == mb.namespace(folder.name), folder.name


def test_a_film_is_made_checked_and_rendered_by_the_engine(tmp_path: Path) -> None:
    if not (ENGINE / "moody-cc").is_file() and "MOODY_BLOODSHOT_CC" not in os.environ:
        pytest.skip("the Bloodshot engine is not installed")
    env = os.environ | {"MOODY_BLOODSHOT_CACHE": str(tmp_path / "cache")}
    for command in (["new", "proof", "--from", "explainer"], ["check", "proof"], ["render", "proof", "--draft"]):
        result = subprocess.run([str(ROOT / "moody-bloodshot"), *command], cwd=tmp_path, env=env, capture_output=True, text=True, timeout=900)
        assert result.returncode == 0, result.stdout + result.stderr
    film = tmp_path / "bloodshot/proof/out/proof.mp4"
    data = film.read_bytes()
    assert 0 < data.find(b"moov") < data.find(b"mdat"), "a player can start before the whole file arrives"
    assert b"avc1" in data and b"mp4a" in data
