# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""`moody-retina` over a stand-in engine and a stand-in film, its pins, patch, templates, and guide, then a film made,
checked, and looked at by the installed engine where there is one (`MOODY_RETINA_ENGINE`, else `/opt/retina/engine`).

The patch is applied to upstream's source where `MOODY_RETINA_SOURCE` names an unpacked copy of the pinned commit.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import moody_retina as mr

ROOT = Path(__file__).resolve().parent
ENGINE = Path(os.environ.get("MOODY_RETINA_ENGINE", "/opt/retina/engine"))

# A film binary that answers `info` and writes a gray PNG per frame, noting each run it was asked for
FILM = """#!{python}
import struct, sys, zlib
from pathlib import Path

def png(width, height, shade):
    rows = b"".join(b"\\x00" + bytes([shade, shade, shade]) * width for _ in range(height))
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    head = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\\x89PNG\\r\\n\\x1a\\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")

if sys.argv[1] == "info":
    print('{{"seconds": 0.5, "aspect": 1.7777778, "fps": 24, "frames": 12}}')
    sys.exit(0)
first, last, width, height = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[4]), int(sys.argv[10])
with open("{log}", "a") as log:
    log.write(f"{{first}} {{last}} {{width}}x{{height}}\\n")
for frame in range(first, last + 1):
    Path("frames", f"{{10000 + frame}}.png").write_bytes(png(width, height, 20 * frame % 255))
    print(f"F{{frame}} 5 ms", flush=True)
"""


def write(path: Path, text: str = "") -> Path:
    """`path` holding `text`, its folders made."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


@pytest.fixture
def home(tmp_path: Path) -> mr.Home:
    """A stand-in engine, read-only as the image's is, a kit, and one template."""
    engine = tmp_path / "engine"
    for name, text in {
        "package.blood": "Package {}\n",
        "package.lock": "{}\n",
        "moody-commit": "abc+cpu.patch:123\n",
        "shaders/trazador.spv": "spirv",
        "src/motor/escena.blood": "/// Una luz.\npub struct Lampara {\n    pub tipo: u32\n}\n\n/// Un sitio.\npub fn pone() {}\n",
        "src/anim/pistas.blood": "namespace anim\n",
    }.items():
        write(engine / name, text)
    write(tmp_path / "kit/film.blood", "namespace kit.film\n")
    write(tmp_path / "templates/product/main.blood", "/// A bottle.\nnamespace retina.product\nfn f() { retina.product.g() }\n")
    write(tmp_path / "templates/product/assets/label.png", "png")
    for path in [*engine.rglob("*"), engine]:
        path.chmod(0o555 if path.is_dir() else 0o444)
    yield mr.Home(engine, tmp_path / "kit", tmp_path / "templates", tmp_path / "oidn", tmp_path / "seed", tmp_path / "cache",
                  tmp_path / "toolchain", "cc", "ffmpeg")
    for path in [engine, *engine.rglob("*")]:
        path.chmod(0o755)


@pytest.fixture
def project(tmp_path: Path, home: mr.Home, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A project holding the film `shot`, made from the template, with the stand-in binary built for it."""
    folder = tmp_path / "project"
    folder.mkdir()
    monkeypatch.chdir(folder)
    mr.new(home, argparse.Namespace(name="shot", template="product"))
    binary = write(tmp_path / "built/shot", FILM.format(python=sys.executable, log=tmp_path / "runs.log"))
    binary.chmod(0o755)
    monkeypatch.setattr(mr, "build", lambda home, name: binary)
    monkeypatch.setattr(mr, "choose_device", lambda home: mr.Device("a stand-in", False))
    return folder


def options(**given: object) -> argparse.Namespace:
    """The options of a film command, unset ones as the parser leaves them."""
    return argparse.Namespace(**{"name": "shot", "draft": True, "size": "32x18", "samples": 1, "start": None, "end": None, "sound": None} | given)


def runs(tmp_path: Path) -> list[str]:
    """What the stand-in binary was asked to render."""
    log = tmp_path / "runs.log"
    return log.read_text().splitlines() if log.is_file() else []


@pytest.mark.parametrize("name", ["a", "intro", "launch-film-2", "a" * 40])
def test_a_film_name_is_lowercase_letters_digits_and_hyphens(name: str) -> None:
    assert mr.check_name(name) == name


@pytest.mark.parametrize("name", ["", "Intro", "2d", "-a", "a-", "a_b", "a/b", "..", "a b", "a;rm", "a\n", "match", "a" * 41])
def test_a_name_that_could_be_a_path_a_flag_or_a_keyword_is_refused(name: str) -> None:
    with pytest.raises(mr.Refused):
        mr.check_name(name)


def test_times_sizes_and_samples() -> None:
    assert [mr.seconds(text, 24) for text in ("1.5", "1.5s", "500ms", "f12")] == [1.5, 1.5, 0.5, 0.5]
    for bad in ("-1", "1:00", "f1.5", "f12s", "soon"):
        with pytest.raises(mr.Refused):
            mr.seconds(bad, 24)
    assert mr.pixels("1280x720") == (1280, 720)
    for bad in ("1280", "1279x720", "8x8", "10000x10000"):
        with pytest.raises(mr.Refused):
            mr.pixels(bad)
    assert mr.fitted(16 / 9, 1280) == (1280, 720) and mr.fitted(9 / 16, 1280) == (720, 1280) and mr.fitted(1.0, 480) == (480, 480)
    wide, square = mr.Clock(24, 12, 16 / 9), mr.Clock(24, 12, 1.0)
    final = mr.picture(wide, None, None, mr.FINAL_SIDE, mr.FINAL_SAMPLES, True, 8)
    assert (final.width, final.height, final.instants, final.samples, final.neighbors, final.crystal) == (1280, 720, 8, 2, 1, 2)
    draft = mr.picture(wide, None, None, mr.DRAFT_SIDE, mr.DRAFT_SAMPLES, False, 2)
    assert (draft.width, draft.height, draft.spp(), draft.neighbors) == (480, 270, 4, 0)
    assert mr.picture(square, "64x64", 13, 640, 8, False, 4).spp() == 16, "the samples asked for are never cut short"
    with pytest.raises(mr.Refused):
        mr.picture(square, None, 0, 640, 8, False, 4)


def test_a_films_arguments_name_every_setting_in_the_kits_order() -> None:
    assert mr.Picture(320, 180, 2, 3, 1, 2, True).arguments(5, 9) == ["5", "9", "1", "320", "2", "3", "frames", "1", "2", "180", "1"]


def test_the_estimate_counts_each_frame_and_each_start() -> None:
    assert mr.estimate(10.0, 2.0, 100, 1) == 210.0
    assert mr.estimate(10.0, 2.0, 100, 3) == 230.0
    assert [mr.duration(t) for t in (2.4, 600, 7200)] == ["2 s", "10 min", "2.0 h"]
    assert mr.named([0, 1, 2, 7, 9, 10]) == "0-2, 7, 9-10"


def test_only_a_finished_picture_takes_what_the_film_asks_for_its_finish() -> None:
    timeline = mr.Clock(24, 12, 16 / 9, neighbors=2, crystal=4)
    final = mr.picture(timeline, None, None, mr.FINAL_SIDE, mr.FINAL_SAMPLES, True, 8)
    assert (final.neighbors, final.crystal, final.finished) == (2, 4, True)
    draft = mr.picture(timeline, None, None, mr.DRAFT_SIDE, mr.DRAFT_SAMPLES, False, 2)
    assert (draft.neighbors, draft.crystal, draft.finished) == (0, 1, False)


def test_a_new_film_takes_its_own_namespace(home: mr.Home, project: Path) -> None:
    text = (project / "retina/shot/main.blood").read_text()
    assert "namespace retina.shot\n" in text and "retina.shot.g()" in text and "product" not in text
    assert (project / "retina/shot/assets/label.png").is_file()
    with pytest.raises(mr.Refused, match="already there"):
        mr.new(home, argparse.Namespace(name="shot", template="product"))
    with pytest.raises(mr.Refused, match="no template"):
        mr.new(home, argparse.Namespace(name="other", template="nothing"))
    write(project / "retina/shot/main.blood", "namespace retina.other\n")
    with pytest.raises(mr.Refused, match="must declare"):
        mr.film_folder("shot")


def test_the_working_tree_holds_the_engine_the_kit_and_the_one_film(home: mr.Home, project: Path) -> None:
    tree = mr.prepare_tree(home, "shot")
    assert (tree / "package.blood").is_file() and (tree / "src/motor/escena.blood").is_file()
    assert (tree / "src/kit/film.blood").is_file() and (tree / "src/retina/shot/main.blood").is_file()
    assert "namespace retina.shot\n" in (tree / "src/retina/shot/moody_main.blood").read_text()
    write(Path("retina/shot/out/frames/x/10000.png"), "not a source")
    mr.new(home, argparse.Namespace(name="second", template="product"))
    tree = mr.prepare_tree(home, "second")
    assert not (tree / "src/retina/shot").exists() and (tree / "src/retina/second/main.blood").is_file()


def test_the_compilers_paths_are_named_as_the_projects(tmp_path: Path) -> None:
    text = mr.project_paths(f"--> {tmp_path}/tree/src/retina/my_film/main.blood:3:1", tmp_path / "tree", "my-film")
    assert text == "--> retina/my-film/main.blood:3:1"
    assert "fn monta" in mr.project_paths("src/retina/a/moody_main.blood: monta is not bound", tmp_path, "a")


def test_a_symlink_in_a_film_is_refused(project: Path) -> None:
    Path("retina/shot/assets/elsewhere").symlink_to("/etc/passwd")
    with pytest.raises(mr.Refused, match="symlink"):
        mr.film_files(Path("retina/shot"))


def test_the_digest_covers_the_film_the_kit_and_the_engine_but_not_the_output(home: mr.Home, project: Path) -> None:
    first = mr.source_digest(home, "shot")
    write(Path("retina/shot/out/look/1.png"), "a still")
    assert mr.source_digest(home, "shot") == first
    write(Path("retina/shot/assets/label.png"), "another label")
    edited = mr.source_digest(home, "shot")
    assert edited != first
    write(home.kit / "film.blood", "namespace kit.film\n// changed\n")
    kit = mr.source_digest(home, "shot")
    assert kit != edited
    shader = home.engine / "shaders/trazador.spv"
    shader.chmod(0o644)
    shader.write_text("other")
    assert mr.source_digest(home, "shot") != kit


def test_each_setting_has_its_own_frames(project: Path) -> None:
    timeline = mr.Clock(24, 12, 16 / 9)
    a = mr.open_store("shot", "source", mr.Picture(32, 18, 1, 1, 0, 1), timeline)
    assert mr.open_store("shot", "source", mr.Picture(32, 18, 1, 1, 0, 1), timeline).folder == a.folder
    assert mr.open_store("shot", "source", mr.Picture(32, 18, 1, 2, 0, 1), timeline).folder != a.folder
    assert mr.open_store("shot", "edited", mr.Picture(32, 18, 1, 1, 0, 1), timeline).folder != a.folder
    assert json.loads((a.folder / "shot.json").read_text())["frames"] == 12
    assert [s.folder for s in mr.stores("shot") if s.folder == a.folder] == [a.folder]


def test_a_stopped_render_resumes_and_renders_only_what_is_missing(home: mr.Home, project: Path, tmp_path: Path,
                                                                    capsys: pytest.CaptureFixture) -> None:
    mr.render(home, options(start="f0", end="f6"))
    assert "6 of 12 are still to do (6-11)" in capsys.readouterr().out
    store = mr.stores("shot")[0]
    assert store.missing(0, 12) == list(range(6, 12))
    (store.folder / mr.frame_file(2)).unlink()
    (tmp_path / "runs.log").unlink()
    mr.render(home, options(start="f0", end="f6"))
    assert runs(tmp_path) == ["2 2 32x18"]
    assert not list(store.folder.glob(".*partial"))


def test_join_names_the_missing_frames_and_refuses_frames_of_an_older_film(home: mr.Home, project: Path) -> None:
    with pytest.raises(mr.Refused, match="render shot` first"):
        mr.join(home, options())
    mr.render(home, options(start="f0", end="f10"))
    with pytest.raises(mr.Refused, match="2 of 12 frames are missing at 32x18: 10-11"):
        mr.join(home, options())
    Path("retina/shot/main.blood").write_text(Path("retina/shot/main.blood").read_text() + "// edited\n")
    with pytest.raises(mr.Refused, match="before it changed"):
        mr.join(home, options())


def test_an_estimate_is_printed_and_its_frames_are_kept(home: mr.Home, project: Path, tmp_path: Path,
                                                         capsys: pytest.CaptureFixture, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(mr, "assemble", lambda *a: None)
    mr.render(home, options())
    out = capsys.readouterr().out
    assert "estimate: about" in out and "for 10 more frames" in out
    assert runs(tmp_path) == ["0 1 32x18", "2 11 32x18"]
    assert not mr.stores("shot")[0].missing(0, 12)


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg is not installed")
def test_parts_rendered_apart_join_into_a_tagged_video_with_the_sound_cut_to_it(home: mr.Home, project: Path, tmp_path: Path) -> None:
    sound = tmp_path / "tone.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=duration=3", str(sound)], check=True)
    mr.render(home, options(end="f6"))
    mr.render(home, options(start="f6"))
    mr.join(home, options(sound=str(sound)))
    film = Path("retina/shot/out/shot.mp4")
    said = json.loads(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,pix_fmt,color_space,color_primaries,color_transfer,color_range,duration",
         "-of", "json", str(film)], capture_output=True, text=True, check=True).stdout)["streams"]
    video = next(s for s in said if s["codec_name"] == "h264")
    assert (video["pix_fmt"], video["color_space"], video["color_primaries"], video["color_transfer"], video["color_range"]) == (
        "yuv420p", "bt709", "bt709", "bt709", "tv")
    audio = next(s for s in said if s["codec_name"] == "aac")
    assert abs(float(audio["duration"]) - 0.5) < 0.1
    data = film.read_bytes()
    assert data.index(b"moov") < data.index(b"mdat"), "the index is at the start"
    assert Path("retina/shot/out/shot.jpg").stat().st_size and Path("retina/shot/out/sheet.png").stat().st_size


def test_nvidia_is_used_only_when_it_answers_and_the_denoiser_can_run_on_it(home: mr.Home, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("MOODY_RETINA_DEVICE", raising=False)
    card = lambda: [(mr.NVIDIA_VENDOR, "a card", True)]
    assert not mr.choose_device(home, card).nvidia, "no CUDA part of the denoiser"
    write(home.oidn / "libOpenImageDenoise_device_cuda.so.2.5.1")
    assert mr.choose_device(home, card).nvidia
    assert not mr.choose_device(home, lambda: [(mr.NVIDIA_VENDOR, "a card", False)]).nvidia
    assert not mr.choose_device(home, lambda: []).nvidia


def test_the_catalog_searches_english_words_and_prints_fields(home: mr.Home, capsys: pytest.CaptureFixture) -> None:
    mr.catalog(home, argparse.Namespace(words=["light", "struct"], limit=5))
    out = capsys.readouterr().out
    assert "pub struct Lampara" in out and "tipo: u32" in out
    with pytest.raises(mr.Refused, match="nothing found"):
        mr.catalog(home, argparse.Namespace(words=["zebra"], limit=5))


def pins() -> dict[str, tuple[str, str]]:
    """The lock's lines as name to (URL, SHA-256)."""
    lines = (ROOT / "retina.lock").read_text().splitlines()
    return {name: (url, sha) for name, url, sha in (line.split() for line in lines if line and not line.startswith("#"))}


def test_every_download_is_pinned_to_a_version_and_a_checksum() -> None:
    locked = pins()
    assert set(locked) == {"retina", "oidn", "vulkan-sdk"}
    for url, sha in locked.values():
        assert url.startswith("https://") and re.fullmatch(r"[0-9a-f]{64}", sha)
    assert re.search(r"/archive/[0-9a-f]{40}\.tar\.gz$", locked["retina"][0])
    installer = (ROOT / "install.sh").read_text()
    assert "sha256sum -c -" in installer and "--fuzz=0" in installer
    assert set(re.findall(r'^    fetch (\S+) ', installer, re.MULTILINE)) == set(locked)
    assert "/opt/bloodshot/engine/.toolchain/blood-0.0.23-" in installer, "one Blood toolchain on the image"


def test_the_scripts_parse() -> None:
    for script in ("install.sh", "moody-retina"):
        subprocess.run(["sh", "-n", str(ROOT / script)], check=True)


def test_the_patch_touches_only_the_engines_sources() -> None:
    patch = (ROOT / "cpu.patch").read_text()
    touched = re.findall(r"^\+\+\+ b/(\S+)", patch, re.MULTILINE)
    assert touched and all(name.startswith("src/motor/") and name.endswith(".blood") for name in touched)


@pytest.mark.skipif(not os.environ.get("MOODY_RETINA_SOURCE") or not shutil.which("patch"), reason="MOODY_RETINA_SOURCE is not set")
def test_the_patch_applies_to_the_pinned_source_without_fuzz(tmp_path: Path) -> None:
    source = tmp_path / "source"
    shutil.copytree(Path(os.environ["MOODY_RETINA_SOURCE"]) / "src", source / "src")
    command = ["patch", "-d", str(source), "-p1", "--fuzz=0", "--forward", "-i", str(ROOT / "cpu.patch")]
    subprocess.run(command, check=True)


def test_every_template_has_its_namespace_and_a_line_that_describes_it() -> None:
    folders = sorted(path for path in (ROOT / "templates").iterdir() if path.is_dir())
    assert {"characters", "product", "room"} <= {folder.name for folder in folders}
    for folder in folders:
        text = (folder / "main.blood").read_text()
        assert text.startswith("/// ") and f"\nnamespace {mr.namespace(folder.name)}\n" in text
        assert all(f"fn {name}(" in text for name in ("film", "monta", "pose"))


def test_the_image_proof_leaves_out_only_the_template_the_engine_test_checks() -> None:
    installer = (ROOT / "install.sh").read_text()
    assert re.findall(r'"\$\{template\}" != (\S+) \]', installer) == ["characters"]


def guide_blocks() -> list[str]:
    """The guide's Blood examples."""
    return re.findall(r"^```blood\n(.*?)^```", (ROOT / "GUIDE.md").read_text(), re.MULTILINE | re.DOTALL)


def test_every_guide_example_is_whole_items_under_one_film() -> None:
    blocks = guide_blocks()
    assert len(blocks) > 8 and sum("namespace retina." in block for block in blocks) == 1
    declared = [name for block in blocks if "namespace retina." not in block for name in re.findall(r"^(?:fn|struct) (\w+)", block, re.MULTILINE)]
    assert len(declared) == len(set(declared)), "the examples compile together"


@pytest.mark.skipif(not (ENGINE / "package.blood").is_file(), reason="the Retina engine is not installed")
def test_a_film_is_made_checked_and_looked_at_by_the_engine(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    env = dict(os.environ, MOODY_RETINA_ENGINE=str(ENGINE), XDG_CACHE_HOME=str(tmp_path / "cache"))
    command = str(ROOT / "moody-retina")
    for arguments in (["new", "proof", "--from", "product"], ["check", "proof"], ["look", "proof", "--at", "1", "--size", "96x54", "--samples", "1"]):
        subprocess.run([command, *arguments], cwd=project, env=env, check=True, timeout=900)
    assert (project / "retina/proof/out/sheet.png").stat().st_size
    # the image proof does not take the time this one needs
    for arguments in (["new", "cast", "--from", "characters"], ["check", "cast"]):
        subprocess.run([command, *arguments], cwd=project, env=env, check=True, timeout=900)
