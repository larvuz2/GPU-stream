# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""`moody-bloodshot`: films written in Bloodshot, from a project's folder.

A film is `bloodshot/NAME/`: `main.blood` in the namespace `bloodshot.NAME` (`-` written `_`), more `.blood` files
beside it, and `assets/`, which the film reads as `assets/...` over the engine's own. Upstream compiles only films
inside its own checkout and the installed engine is read-only, so each user has a working tree under
`~/.cache/moody-bloodshot` that holds a copy of the engine with exactly one film in `src/examples/moody/`: two films
never share a namespace, and the compiler's cache is shared. A lock covers the tree while it compiles. The binary is
kept per film folder with a stamp of the film's files, so an unchanged film is not built again, and it runs outside
the lock in a folder of its own.

What the installed folders are is read from the environment (`MOODY_BLOODSHOT_ENGINE`, `..._NATIVE`,
`..._TEMPLATES`, `..._CACHE`, `..._CC`), defaulting to the workspace image's.
"""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

# Width and height in pixels; a film lays out in points of half these, at scale 2
SHAPES = {"wide": (1920, 1080), "tall": (1080, 1920), "square": (1080, 1080)}
NAME = re.compile(r"[a-z]([a-z0-9-]{0,38}[a-z0-9])?")
# Namespaces a film cannot take beside the engine's own (`reserved_names`)
KEYWORDS = frozenset(
    "as const else enum false fn for if impl in let loop main match mut namespace priv pub return struct test trait true type use while".split()
)
# The compiler's cache is emptied past this size
CACHE_LIMIT = 3 * 1024**3
# Seconds between the progress lines of a render
PROGRESS_EVERY = 15.0
# A film this short renders without first being timed
ESTIMATE_FRAMES = 30
FONT = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")


class Refused(Exception):
    """What stops a command, said to the person as it is: `status` is the exit code."""

    def __init__(self, message: str, status: int = 1) -> None:
        super().__init__(message)
        self.status = status


@dataclass(frozen=True)
class Home:
    """Where the installed engine, its libraries, the templates, and this user's work are."""

    engine: Path
    native: Path
    templates: Path
    cache: Path
    cc: Path

    @staticmethod
    def from_environment(environ: dict[str, str]) -> Home:
        """The folders the environment names, or the workspace image's."""
        engine = Path(environ.get("MOODY_BLOODSHOT_ENGINE", "/opt/bloodshot/engine"))
        cache = environ.get("MOODY_BLOODSHOT_CACHE") or Path(environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "moody-bloodshot"
        return Home(
            engine=engine,
            native=Path(environ.get("MOODY_BLOODSHOT_NATIVE", engine.parent / "native")),
            templates=Path(environ.get("MOODY_BLOODSHOT_TEMPLATES", Path(__file__).resolve().parent / "templates")),
            cache=Path(cache),
            cc=Path(environ.get("MOODY_BLOODSHOT_CC", engine / "moody-cc")),
        )

    def toolchain(self) -> Path:
        """The `bin` folder of the Blood compiler upstream's installer put in the engine."""
        found = sorted(self.engine.glob(".toolchain/blood-*/bin/blood"))
        if not found:
            raise Refused(f"no Bloodshot engine with its compiler at {self.engine}")
        return found[-1].parent

    def work(self) -> Path:
        """This user's folder for this engine: a new pin starts a new tree and cache."""
        stamp = self.engine / "moody-commit"
        identity = stamp.read_text() if stamp.is_file() else str(self.engine.resolve())
        return self.cache / hashlib.sha256(identity.encode()).hexdigest()[:16]

    def runtime(self, extra: dict[str, str] | None = None) -> dict[str, str]:
        """The environment a film, and FFmpeg, run in."""
        env = dict(os.environ)
        env["LD_LIBRARY_PATH"] = str(self.native / "lib")
        env["PATH"] = f"{self.native / 'bin'}{os.pathsep}{env.get('PATH', os.defpath)}"
        env["FONTCONFIG_FILE"] = str(self.engine / "scripts" / "fonts-linux.conf")
        env.update(extra or {})
        return env


def check_name(name: str) -> str:
    """`name` if it can name a film."""
    if not NAME.fullmatch(name):
        raise Refused(f"'{name}' cannot name a film: lowercase letters, digits, and hyphens, starting with a letter, at most 40", 2)
    return name


def namespace(name: str) -> str:
    """The Blood namespace of the film or template `name`."""
    return "bloodshot." + name.replace("-", "_")


def reserved_names(engine: Path) -> set[str]:
    """The namespaces under `bloodshot` the engine already uses, and the words Blood does."""
    taken = set(KEYWORDS)
    for source in (engine / "src").rglob("*.blood"):
        if "examples" not in source.relative_to(engine / "src").parts:
            found = re.search(r"^namespace bloodshot\.(\w+)", source.read_text(errors="replace"), re.MULTILINE)
            if found:
                taken.add(found.group(1))
    return taken


def film_folder(name: str) -> Path:
    """The folder of the film `name` in the project this runs in."""
    folder = Path("bloodshot") / check_name(name)
    main = folder / "main.blood"
    if not main.is_file():
        raise Refused(f"no film at {main}: make one with `moody-bloodshot new {name} --from TEMPLATE`", 2)
    declared = re.search(r"^namespace\s+([\w.]+)", main.read_text(errors="replace"), re.MULTILINE)
    if not declared or declared.group(1) != namespace(name):
        raise Refused(f"{main} must declare `namespace {namespace(name)}`")
    return folder


def film_files(folder: Path) -> list[Path]:
    """The film's files, relative to its folder: everything but `out/`. A symlink is refused."""
    files = []
    for root, folders, names in os.walk(folder):
        here = Path(root)
        if here == folder and "out" in folders:
            folders.remove("out")
        for entry in [*folders, *names]:
            if (here / entry).is_symlink():
                raise Refused(f"{here / entry} is a symlink: put a copy of the file in its place")
        files.extend((here / entry).relative_to(folder) for entry in names)
    return sorted(files)


def copy_tree(source: Path, target: Path) -> None:
    """Copy `source` to `target` as files this user can write, whatever the modes of the installed ones."""
    if source.is_dir():
        target.mkdir(parents=True, exist_ok=True)
        for entry in source.iterdir():
            copy_tree(entry, target / entry.name)
    else:
        shutil.copyfile(source, target)


def prepare_tree(home: Home) -> Path:
    """The working tree, made from the engine the first time. Called under the compile lock."""
    tree = home.work() / "tree"
    if tree.is_dir():
        return tree
    partial = tree.with_name("tree.partial")
    shutil.rmtree(partial, ignore_errors=True)
    partial.mkdir(parents=True)
    copy_tree(home.engine / "workspace.blood", partial / "workspace.blood")
    for folder in ("pkg", "src", "tools", "assets"):
        copy_tree(home.engine / folder, partial / folder)
    shutil.rmtree(partial / "src" / "examples", ignore_errors=True)
    shutil.rmtree(partial / "src" / "cli", ignore_errors=True)
    # The manifest names both, and a name that matches no file is an error
    for stub, name in (("src/cli/moody_stub.blood", "moody_stub"), ("src/bloodshot_tests.blood", "moody_stub_tests")):
        (partial / stub).parent.mkdir(exist_ok=True)
        (partial / stub).write_text(f"/// Stands in for upstream's tools and tests, which no film builds.\nnamespace bloodshot.{name}\n")
    partial.rename(tree)
    return tree


def sync_film(tree: Path, folder: Path, name: str) -> None:
    """Make `folder` the one film the working tree holds."""
    examples = tree / "src" / "examples"
    shutil.rmtree(examples, ignore_errors=True)
    target = examples / "moody" / name
    target.mkdir(parents=True)
    for relative in film_files(folder):
        (target / relative).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(folder / relative, target / relative)


def project_paths(text: str, tree: Path, name: str) -> str:
    """The compiler's `text` with the working tree's film named as the project's."""
    for prefix in (f"{tree}/src/examples/moody/{name}/", f"{tree.resolve()}/src/examples/moody/{name}/", f"src/examples/moody/{name}/"):
        text = text.replace(prefix, f"bloodshot/{name}/")
    return text


@contextlib.contextmanager
def locked(home: Home) -> Iterator[None]:
    """Hold this user's one compile lock."""
    home.work().mkdir(mode=0o700, parents=True, exist_ok=True)
    with open(home.work() / "lock", "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("waiting for another film to compile", file=sys.stderr, flush=True)
            fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def compiler_environment(home: Home) -> dict[str, str]:
    """The environment the compiler runs in: its own standard library, linker, and cache, and no network."""
    cache = home.work() / "cache"
    if cache.is_dir() and sum(f.stat().st_size for f in cache.rglob("*") if f.is_file()) > CACHE_LIMIT:
        shutil.rmtree(cache)
    cache.mkdir(mode=0o700, parents=True, exist_ok=True)
    env = home.runtime()
    env.update(
        BLOOD_CACHE_DIR=str(cache),
        BLOOD_STD_STORE=str(home.toolchain() / "std-store"),
        BLOOD_CC=str(home.cc),
        BLOOD_OFFLINE="1",
    )
    env.pop("BLOOD_DB", None)
    return env


def compile_entry(home: Home, tree: Path, entry: str, output: Path, name: str) -> None:
    """Build `entry` of the working tree into `output`, or say what the compiler said in the project's paths."""
    partial = output.with_name(output.name + ".partial")
    command = [str(home.toolchain() / "blood"), "build", entry, "-o", str(partial)]
    result = subprocess.run(command, cwd=tree, env=compiler_environment(home), capture_output=True, text=True, errors="replace")
    if result.returncode != 0 or not partial.is_file():
        raise Refused(project_paths((result.stdout + result.stderr).strip(), tree, name))
    partial.replace(output)


def build(home: Home, name: str) -> Path:
    """The film's binary, built if any of its files changed since it last was."""
    folder = film_folder(name)
    digest = hashlib.sha256(name.encode())
    for relative in film_files(folder):
        digest.update(str(relative).encode() + b"\0" + hashlib.sha256((folder / relative).read_bytes()).digest())
    key = hashlib.sha256(str(folder.resolve()).encode()).hexdigest()[:16]
    films = home.work() / "films" / key
    films.mkdir(parents=True, exist_ok=True)
    binary, stamp = films / name, films / "stamp"
    with locked(home):
        if binary.is_file() and stamp.is_file() and stamp.read_text() == digest.hexdigest():
            return binary
        tree = prepare_tree(home)
        sync_film(tree, folder, name)
        print(f"compiling {name} (a first build takes about a minute)", file=sys.stderr, flush=True)
        stamp.unlink(missing_ok=True)
        compile_entry(home, tree, f"{namespace(name)}.main", binary, name)
        stamp.write_text(digest.hexdigest())
    return binary


@contextlib.contextmanager
def stage(home: Home, binary: Path, folder: Path) -> Iterator[Path]:
    """A folder to run the film in: the engine's `assets/` with the film's own laid over them, and a `target/`."""
    run = Path(tempfile.mkdtemp(prefix="run-", dir=binary.parent))
    try:
        (run / "target").mkdir()
        copy_assets(home.engine / "assets", run / "assets", link=True)
        if (folder / "assets").is_dir():
            film_files(folder)
            copy_assets(folder / "assets", run / "assets", link=False)
        yield run
    finally:
        shutil.rmtree(run, ignore_errors=True)


def copy_assets(source: Path, target: Path, link: bool) -> None:
    """Lay the files of `source` over `target`, linked where `link` is set and copied where it is not."""
    target.mkdir(exist_ok=True)
    for entry in source.iterdir():
        there = target / entry.name
        if entry.is_dir():
            copy_assets(entry, there, link)
            continue
        there.unlink(missing_ok=True)
        if link:
            there.symlink_to(entry.resolve())
        else:
            shutil.copyfile(entry, there)


def run_film(run: Path, home: Home, binary: Path, arguments: list[str], extra: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    """Run the film's binary with `arguments` in `run`."""
    return subprocess.run([str(binary), *arguments], cwd=run, env=home.runtime(extra), capture_output=True, text=True, errors="replace")


def json_line(result: subprocess.CompletedProcess[str]) -> dict:
    """The JSON object a film printed, or what it said instead."""
    for line in result.stdout.splitlines():
        if line.startswith("{"):
            return json.loads(line)
    raise Refused((result.stderr + result.stdout).strip() or f"the film stopped with status {result.returncode}")


def seconds(text: str, fps: int) -> float:
    """`text` as seconds: `1.5`, `1.5s`, `500ms`, or a frame, `f30`."""
    found = re.fullmatch(r"(f?)(\d+(?:\.\d+)?)(ms|s)?", text.strip())
    if not found or (found.group(1) and (found.group(3) or "." in found.group(2))):
        raise Refused(f"'{text}' is not a time: seconds (1.5 or 1.5s), 500ms, or a frame (f30)", 2)
    value = float(found.group(2))
    if found.group(1):
        return value / fps
    return value / 1000 if found.group(3) == "ms" else value


def pixels(text: str) -> tuple[int, int]:
    """`WxH` as even numbers of pixels."""
    found = re.fullmatch(r"(\d{2,4})x(\d{2,4})", text)
    size = (int(found.group(1)), int(found.group(2))) if found else (0, 0)
    if not all(16 <= side <= 7680 and side % 2 == 0 for side in size):
        raise Refused(f"'{text}' is not a size: WxH in even numbers from 16 to 7680", 2)
    return size


def film_arguments(options: argparse.Namespace, draft: bool) -> list[str]:
    """The film's own flags for the picture `options` asks for.

    A draft is half the size at scale 1, which keeps the layout in points, at 30 frames a second with one shutter
    sample, so a full-size picture's choices of rate and samples do not apply to it.
    """
    width, height = pixels(options.size) if getattr(options, "size", None) else SHAPES[options.shape]
    scale, fps, samples = 2, getattr(options, "fps", None), getattr(options, "samples", None)
    if draft:
        width, height, scale, fps, samples = width // 4 * 2, height // 4 * 2, 1, fps or 30, "1"
    arguments = ["--size", f"{width}x{height}", "--scale", str(scale)]
    if fps:
        if not 1 <= fps <= 240:
            raise Refused("--fps is from 1 to 240", 2)
        arguments += ["--fps", str(fps)]
    if samples:
        if samples != "auto" and not (samples.isdigit() and 1 <= int(samples) <= 16):
            raise Refused("--samples is from 1 to 16, or auto", 2)
        arguments += ["--shutter-samples", samples]
    for value in getattr(options, "set", None) or []:
        if not re.fullmatch(r"[A-Za-z_]\w*=.*", value):
            raise Refused(f"--set takes NAME=VALUE, not '{value}'", 2)
        arguments += ["--set", value]
    return arguments


def trace_environment(options: argparse.Namespace) -> dict[str, str]:
    """`--spp`, the path tracer's samples per pixel, as the variable it reads."""
    if options.spp is None:
        return {}
    if not 1 <= options.spp <= 4096:
        raise Refused("--spp is from 1 to 4096", 2)
    return {"BLOODSHOT_SPP": str(options.spp)}


@dataclass(frozen=True)
class Timeline:
    """A film's clock, as its own layout dump gives it."""

    fps: int
    frames: int

    def frame(self, at: str) -> int:
        """The frame `at` names, held inside the film."""
        return min(max(round(seconds(at, self.fps) * self.fps), 0), self.frames - 1)


def timeline(run: Path, home: Home, binary: Path, arguments: list[str]) -> Timeline:
    """The film's frame rate and length under `arguments`."""
    clock = json_line(run_film(run, home, binary, ["--dump-layout", "f0", "--json", *arguments]))["timeline"]
    return Timeline(int(clock["fps"]), int(clock["total_frames"]))


def lint(run: Path, home: Home, binary: Path, arguments: list[str]) -> dict:
    """Upstream's verifier's report on the film under `arguments`."""
    return json_line(run_film(run, home, binary, ["--lint", "--json", *arguments]))


def verify(run: Path, home: Home, binary: Path, arguments: list[str], name: str) -> list[str]:
    """Check the film, and return `arguments` as it passes.

    Where it fails only for too few shutter samples and none were asked for, it is checked again with `auto`, which
    gives each frame the samples its motion needs, and passes with that.
    """
    report = lint(run, home, binary, arguments)
    strobe = report["findings"].get("blur_strobe_risk", 0)
    if not report["clean"] and strobe and "--shutter-samples" not in arguments:
        retry = [*arguments, "--shutter-samples", "auto"]
        again = lint(run, home, binary, retry)
        if again["findings"]["total"] < report["findings"]["total"]:
            report, arguments = again, retry
            print("shutter samples set to auto: the film's own are too few for its motion")
    for warning in report.get("warnings", []):
        print(f"warning: {warning if isinstance(warning, str) else json.dumps(warning)}")
    if not report["clean"]:
        lines = [f"bloodshot/{name}: frame {d['frame']} [{d['rule']}] {d['detail']}" for d in report["defects"]]
        total = report["findings"]["total"]
        if total > len(lines):
            lines.append(f"... {total - len(lines)} more")
        raise Refused("\n".join(lines or [json.dumps(report["findings"])]) + f"\n{total} findings: the film is refused")
    print(f"clean: {report['frames']} frames")
    return arguments


def stills(run: Path, home: Home, binary: Path, frames: list[int], arguments: list[str], extra: dict[str, str]) -> tuple[Path, dict]:
    """Render `frames` as PNGs in a folder of `run`, with the film's own report of the time each took."""
    folder = run / "stills"
    picks = ",".join(f"f{frame}" for frame in frames)
    result = run_film(run, home, binary, ["--stills", str(folder), "--at", picks, "--json", *arguments], extra)
    report = json_line(result)
    if result.returncode != 0:
        raise Refused(result.stderr.strip())
    return folder, report


def duration(text: float) -> str:
    """A count of seconds as a person says it."""
    if text < 90:
        return f"{max(round(text), 1)} s"
    if text < 5400:
        return f"{round(text / 60)} min"
    return f"{text / 3600:.1f} h"


def estimate(run: Path, home: Home, binary: Path, first: int, end: int, arguments: list[str], extra: dict[str, str]) -> None:
    """Time three frames spread over the range and say how long the whole will take."""
    count = end - first
    if count <= ESTIMATE_FRAMES:
        return
    _, report = stills(run, home, binary, sorted({first + count * part // 4 for part in (1, 2, 3)}), arguments, extra)
    times = sorted(picture["read_ns"] for picture in report["pictures"])
    each = times[len(times) // 2] / 1e9
    print(f"estimate: about {duration(each * count + report['open_ns'] / 1e9)} for {count} frames, {each:.2f} s a frame", flush=True)


def ffmpeg(home: Home, arguments: list[str]) -> None:
    """Run the engine's FFmpeg."""
    command = [str(home.native / "bin" / "ffmpeg"), "-nostdin", "-v", "error", "-y", *arguments]
    result = subprocess.run(command, env=home.runtime(), capture_output=True, text=True, errors="replace")
    if result.returncode != 0:
        raise Refused(f"ffmpeg: {result.stderr.strip()}")


def film_seconds(home: Home, film: Path) -> float:
    """How long a rendered film is."""
    command = [str(home.native / "bin" / "ffprobe"), "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f"file:{film}"]
    result = subprocess.run(command, env=home.runtime(), capture_output=True, text=True, check=True)
    return float(result.stdout.strip())


def sound_arguments(picture: Path, sound: Path, start: float, length: float, output: Path) -> list[str]:
    """FFmpeg's arguments for `picture` with `sound`, from `start` seconds into it, cut or padded to `length`.

    Only the file protocol is allowed, so a playlist given as a sound reads nothing over the network.
    """
    only_files = ["-protocol_whitelist", "file"]
    return [
        *only_files, "-i", f"file:{picture}", *only_files, "-i", f"file:{sound}",
        "-filter_complex", f"[1:a:0]atrim=start={start:.6f},asetpts=PTS-STARTPTS,apad,atrim=duration={length:.6f}[a]",
        "-map", "0:v:0", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart", f"file:{output}",
    ]


def render_film(run: Path, home: Home, binary: Path, arguments: list[str], extra: dict[str, str], output: Path, name: str) -> None:
    """Render into `output`, passing the film's progress on every `PROGRESS_EVERY` seconds."""
    command = [str(binary), "--render", str(output), "--no-verify", *arguments]
    said: list[str] = []
    shown = time.monotonic()
    with subprocess.Popen(command, cwd=run, env=home.runtime(extra), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace") as film:
        try:
            for line in film.stdout or []:
                if not line.startswith("render: frame "):
                    said.append(line.rstrip())
                elif time.monotonic() - shown >= PROGRESS_EVERY:
                    shown = time.monotonic()
                    print(line.rstrip(), flush=True)
        except BaseException:
            film.kill()
            raise
    if film.returncode != 0 or not output.is_file():
        raise Refused("\n".join(said[-20:]) or f"the render of {name} stopped with status {film.returncode}")


def cover_and_sheet(home: Home, film: Path, cover: Path, sheet: Path) -> None:
    """A frame from the middle of `film`, and twelve spread over it in one picture."""
    length = film_seconds(home, film)
    ffmpeg(home, ["-ss", f"{length / 2:.3f}", "-i", f"file:{film}", "-frames:v", "1", "-q:v", "3", "-update", "1", f"file:{cover}"])
    ffmpeg(home, ["-i", f"file:{film}", "-vf", f"fps={12 / length:.6f},scale=360:-2,tile=4x3:padding=4", "-frames:v", "1", "-q:v", "3", "-update", "1", f"file:{sheet}"])


def contact_sheet(home: Home, pictures: list[tuple[Path, str]], sheet: Path) -> None:
    """The `pictures`, each with its label, in rows of three."""
    inputs, filters = [], []
    for index, (picture, label) in enumerate(pictures):
        inputs += ["-i", f"file:{picture}"]
        text = f",drawtext=fontfile={FONT}:text='{label}':x=8:y=8:fontsize=18:fontcolor=white:box=1:boxcolor=black@0.6" if FONT.is_file() else ""
        filters.append(f"[{index}:v]scale=480:-2,format=rgb24{text}[v{index}]")
    columns = min(len(pictures), 3)
    joined = "".join(f"[v{index}]" for index in range(len(pictures)))
    filters.append(f"{joined}concat=n={len(pictures)}:v=1:a=0,tile={columns}x{-(-len(pictures) // columns)}:padding=4[out]")
    ffmpeg(home, [*inputs, "-filter_complex", ";".join(filters), "-map", "[out]", "-frames:v", "1", "-update", "1", f"file:{sheet}"])


def output_folder(name: str, *parts: str) -> Path:
    """The film's `out/` folder, or one inside it, made."""
    folder = Path("bloodshot", name, "out", *parts)
    if any(part.is_symlink() for part in (folder, *folder.parents)):
        raise Refused(f"{folder} goes through a symlink")
    folder.mkdir(parents=True, exist_ok=True)
    return folder.resolve()


def templates(home: Home, options: argparse.Namespace) -> None:
    """Print each template and the first `///` line of its `main.blood`."""
    for main in sorted(home.templates.glob("*/main.blood")):
        line = next((line[3:].strip() for line in main.read_text().splitlines() if line.startswith("///")), "")
        print(f"{main.parent.name:<16} {line}")


def new(home: Home, options: argparse.Namespace) -> None:
    """Make `bloodshot/NAME/` from a template, in the film's own namespace."""
    name = check_name(options.name)
    if name.replace("-", "_") in reserved_names(home.engine):
        raise Refused(f"'{name}' is a name the engine or Blood already uses", 2)
    template = home.templates / check_name(options.template)
    if not (template / "main.blood").is_file():
        raise Refused(f"no template '{options.template}': `moody-bloodshot templates` lists them", 2)
    folder = Path("bloodshot") / name
    if folder.exists() or folder.is_symlink():
        raise Refused(f"{folder} is already there")
    old = re.compile(rf"\b{re.escape(namespace(options.template))}\b")
    for relative in film_files(template):
        target = folder / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if relative.suffix == ".blood":
            target.write_text(old.sub(namespace(name), (template / relative).read_text()))
        else:
            shutil.copyfile(template / relative, target)
    print(f"made {folder}/ from {options.template}")


def check(home: Home, options: argparse.Namespace) -> None:
    """Compile the film, then run the verifier."""
    arguments = film_arguments(options, draft=False)
    binary = build(home, options.name)
    with stage(home, binary, film_folder(options.name)) as run:
        verify(run, home, binary, arguments, options.name)


def look(home: Home, options: argparse.Namespace) -> None:
    """Render stills and a sheet of them into `out/look/`."""
    arguments = film_arguments(options, options.draft)
    extra = trace_environment(options)
    binary = build(home, options.name)
    with stage(home, binary, film_folder(options.name)) as run:
        clock = timeline(run, home, binary, arguments)
        if options.at:
            frames = [clock.frame(at) for at in options.at.split(",")]
        else:
            frames = [clock.frames * part // 100 for part in (15, 50, 85)]
        frames = sorted(set(frames))
        folder, _ = stills(run, home, binary, frames, arguments, extra)
        target = output_folder(options.name, "look")
        pictures = []
        for frame in frames:
            at = f"{frame / clock.fps:.2f}s"
            picture = target / f"{options.shape}-{at}.png"
            shutil.move(folder / f"f{frame}.png", picture)
            pictures.append((picture, at))
            print(os.path.relpath(picture))
        sheet = target / "sheet.png"
        contact_sheet(home, pictures, sheet)
        print(os.path.relpath(sheet))


def render(home: Home, options: argparse.Namespace) -> None:
    """Check the film, say how long it will take, and render it with its cover and sheet."""
    sound = Path(options.sound).resolve() if options.sound else None
    if sound and not sound.is_file():
        raise Refused(f"no sound file at {options.sound}", 2)
    arguments = film_arguments(options, options.draft)
    checked = film_arguments(options, draft=False)
    extra = trace_environment(options)
    silent = ["--no-audio"] if sound else []
    binary = build(home, options.name)
    with stage(home, binary, film_folder(options.name)) as run:
        clock = timeline(run, home, binary, arguments)
        first = clock.frame(options.start) if options.start else 0
        end = min(round(seconds(options.end, clock.fps) * clock.fps), clock.frames) if options.end else clock.frames
        if end <= first:
            raise Refused("--to must be after --from", 2)
        span = [] if (first, end) == (0, clock.frames) else ["--from", f"f{first}", "--to", f"f{end}"]
        passed = verify(run, home, binary, [*checked, *silent], options.name)
        if not options.draft and "--shutter-samples" in passed and "--shutter-samples" not in arguments:
            arguments += ["--shutter-samples", "auto"]
        estimate(run, home, binary, first, end, arguments, extra)
        partial = run / f"{options.name}.mp4"
        began = time.monotonic()
        render_film(run, home, binary, [*arguments, *span, *silent], extra, partial, options.name)
        target = output_folder(options.name)
        film = target / f"{options.name}.mp4"
        if sound:
            mixed = run / "sound.mp4"
            ffmpeg(home, sound_arguments(partial, sound, first / clock.fps, film_seconds(home, partial), mixed))
            partial = mixed
        shutil.move(partial, film)
        cover, sheet = target / f"{options.name}.jpg", target / f"{options.name}-sheet.jpg"
        cover_and_sheet(home, film, cover, sheet)
        kind = "draft" if options.draft else "film"
        print(f"rendered the {kind} in {duration(time.monotonic() - began)}:")
        for made in (film, cover, sheet):
            print(os.path.relpath(made))


def catalog(home: Home, options: argparse.Namespace) -> None:
    """Upstream's search of what the engine has; the paths it gives are the engine's."""
    search = home.engine / "moody-catalog"
    if not search.is_file():
        search = home.work() / "catalog"
        with locked(home):
            if not search.is_file():
                compile_entry(home, prepare_tree(home), "tools.catalog.main", search, "")
    arguments = [" ".join(options.words)]
    if options.limit:
        arguments += ["--limit", str(options.limit)]
    if options.json:
        arguments.append("--json")
    print(f"paths are under {home.engine}", file=sys.stderr, flush=True)
    result = subprocess.run([str(search), *arguments], cwd=home.engine, env=home.runtime())
    if result.returncode != 0:
        raise Refused("the search failed", result.returncode)


def parser() -> argparse.ArgumentParser:
    """The command line."""
    top = argparse.ArgumentParser(prog="moody-bloodshot", description="Films written in Bloodshot, from a project's folder.")
    commands = top.add_subparsers(dest="command", required=True)
    commands.add_parser("templates", help="list the templates").set_defaults(run=templates)
    made = commands.add_parser("new", help="make bloodshot/NAME/ from a template")
    made.add_argument("name")
    made.add_argument("--from", dest="template", required=True)
    made.set_defaults(run=new)

    def film_command(verb: str, run: Callable[[Home, argparse.Namespace], None], text: str) -> argparse.ArgumentParser:
        """A command on a film, with the options every one of them takes."""
        command = commands.add_parser(verb, help=text)
        command.add_argument("name")
        command.add_argument("--shape", choices=sorted(SHAPES), default="wide")
        command.add_argument("--set", action="append", metavar="NAME=VALUE", help="set one of the film's parameters")
        command.set_defaults(run=run)
        return command

    film_command("check", check, "compile, then run the verifier")
    looked = film_command("look", look, "stills and a sheet of them")
    looked.add_argument("--at", help="times, such as 0.5,1.5,3 (seconds), 500ms, or f30")
    looked.add_argument("--draft", action="store_true", help="half size, for a slow 3D picture")
    looked.add_argument("--spp", type=int, help="path tracer samples a pixel of a 3D film, against noise (BLOODSHOT_SPP)")
    rendered = film_command("render", render, "render bloodshot/NAME/out/NAME.mp4")
    rendered.add_argument("--draft", action="store_true", help="half size, 30 fps, one shutter sample")
    rendered.add_argument("--fps", type=int)
    rendered.add_argument("--size", help="WxH; the layout is in points of half these")
    rendered.add_argument("--from", dest="start", metavar="T")
    rendered.add_argument("--to", dest="end", metavar="T")
    rendered.add_argument("--samples", help="shutter samples a frame, for motion blur: 1 to 16 or auto (noise in 3D is --spp)")
    rendered.add_argument("--spp", type=int, help="path tracer samples a pixel of a 3D film, against noise (BLOODSHOT_SPP; motion blur is --samples)")
    rendered.add_argument("--sound", metavar="FILE", help="replace the film's sound with FILE, cut or padded to it")
    searched = commands.add_parser("catalog", help="search what the engine has")
    searched.add_argument("words", nargs="+")
    searched.add_argument("--limit", type=int)
    searched.add_argument("--json", action="store_true")
    searched.set_defaults(run=catalog)
    return top


def stopped(number: int, frame: object) -> None:
    """End a signaled command through its cleanup, so no film is left running."""
    raise KeyboardInterrupt


def main(arguments: list[str] | None = None) -> int:
    """Run one command; the exit code is 0 done, 1 the film failed, 2 the command was wrong."""
    options = parser().parse_args(arguments)
    signal.signal(signal.SIGTERM, stopped)
    try:
        options.run(Home.from_environment(dict(os.environ)), options)
    except Refused as refused:
        print(refused, file=sys.stderr)
        return refused.status
    except KeyboardInterrupt:
        return 130
    except OSError as error:
        print(f"moody-bloodshot: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
