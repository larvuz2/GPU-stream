# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""`moody-retina`: path-traced films written in Blood on the Retina engine, from a project's folder.

A film is `retina/NAME/`: `main.blood` in the namespace `retina.NAME` (`-` written `_`), more `.blood` files beside
it, and `assets/`. It declares `film`, `monta`, and `pose` (GUIDE.md); its `main` is generated here. The installed
engine is read-only, so each user has a working tree under `~/.cache/moody-retina` holding a copy of it, the kit
(`kit/film.blood`), and exactly one film, built under a lock. The compile cache starts with the Blood packages the
image fetched, so a build needs no network. A film's first build takes about a minute; building it again after an edit
takes seconds, as Blood keeps what it compiled for that tree.

Frames are the unit of work. Each lands in `out/frames/DIGEST/`, where the digest covers the engine, its shaders, the
kit, the film's files, and the picture's settings, so a stopped render resumes, several machines can render parts of
one film into a shared project folder, and a changed film never mixes old frames with new ones. A frame is renamed
into that folder whole. A video is encoded only from a folder that holds every frame.

The picture comes from Mesa's software Vulkan (lavapipe) unless a child process finds an NVIDIA device with ray
query and the denoiser's CUDA part is installed.

What the installed folders are is read from the environment (`MOODY_RETINA_ENGINE`, `..._KIT`, `..._TEMPLATES`,
`..._OIDN`, `..._SEED`, `..._CACHE`, `..._TOOLCHAIN`, `..._CC`, `..._FFMPEG`, `..._DEVICE`), defaulting to the
workspace image's.
"""

from __future__ import annotations

import argparse
import contextlib
import ctypes
import fcntl
import hashlib
import json
import os
import re
import shutil
import statistics
import signal
import socket
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable, Iterator
from dataclasses import asdict, dataclass
from pathlib import Path

NAME = re.compile(r"[a-z]([a-z0-9-]{0,38}[a-z0-9])?")
KEYWORDS = frozenset(
    "as const else enum false fn for if impl in let loop main match mut namespace priv pub return struct test trait true type use while".split()
)
# The longer side of a picture, in pixels, and its samples per pixel, when none are asked for
FINAL_SIDE, DRAFT_SIDE, LOOK_SIDE = 1280, 480, 640
FINAL_SAMPLES, DRAFT_SAMPLES, LOOK_SAMPLES = 16, 4, 8
# The compiler's cache is emptied past this size
CACHE_LIMIT = 3 * 1024**3
# Seconds between the progress lines of a render
PROGRESS_EVERY = 15.0
PROGRESS_FRAMES = 8
# A render of at most this many frames starts without first being timed
ESTIMATE_FRAMES = 4
FONT = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
NVIDIA_VENDOR = 0x10DE
FRAME_LINE = re.compile(r"F(\d+) (\d+) ms")
MAIN = """namespace {namespace}

pub fn main() -> u8 needs {{ std.sys.Stdio, std.sys.Fs, std.sys.Env }} fails {{ std.sys.IoError, image.Error, motor.ErrorTextura }} {{
    let code: u8 = 0
    provide {{ std.Unsafe, std.tasks.PoolTasks }} {{
        provide {{ motor.nativo.Win, motor.nativo.Llama }} {{ code = kit.film.run(film(), monta, pose)? }}
    }}
    code
}}
"""
MAIN_HINT = (
    "A film declares `fn film() -> kit.film.Film`, `fn monta(mut e: motor.Escena) -> Cast` with `Cast` a "
    "`@derive(Copy)` struct, and `fn pose(t: f32, cast: Cast, mut e: motor.Escena)`."
)


class Refused(Exception):
    """What stops a command, said to the person as it is: `status` is the exit code."""

    def __init__(self, message: str, status: int = 1) -> None:
        super().__init__(message)
        self.status = status


@dataclass(frozen=True)
class Home:
    """Where the installed engine, the kit, the denoiser, and this user's work are."""

    engine: Path
    kit: Path
    templates: Path
    oidn: Path
    seed: Path
    cache: Path
    toolchain_folder: Path | None
    cc: str
    ffmpeg: str

    @staticmethod
    def from_environment(environ: dict[str, str]) -> Home:
        """The folders the environment names, or the workspace image's."""
        here = Path(__file__).resolve().parent
        engine = Path(environ.get("MOODY_RETINA_ENGINE", "/opt/retina/engine"))
        cache = environ.get("MOODY_RETINA_CACHE") or Path(environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "moody-retina"
        toolchain = environ.get("MOODY_RETINA_TOOLCHAIN")
        return Home(
            engine=engine,
            kit=Path(environ.get("MOODY_RETINA_KIT", here / "kit")),
            templates=Path(environ.get("MOODY_RETINA_TEMPLATES", here / "templates")),
            oidn=Path(environ.get("MOODY_RETINA_OIDN", engine.parent / "oidn" / "lib")),
            seed=Path(environ.get("MOODY_RETINA_SEED", engine.parent / "seed")),
            cache=Path(cache),
            toolchain_folder=Path(toolchain) if toolchain else None,
            cc=environ.get("MOODY_RETINA_CC", "clang-20"),
            ffmpeg=environ.get("MOODY_RETINA_FFMPEG", "ffmpeg"),
        )

    def toolchain(self) -> Path:
        """The `bin` folder of the Blood 0.0.23 compiler, which Bloodshot's installer puts on the image."""
        if self.toolchain_folder:
            return self.toolchain_folder
        found = sorted(Path("/opt/bloodshot/engine").glob(".toolchain/blood-0.0.23-*/bin/blood"))
        if not found:
            raise Refused("no Blood 0.0.23 compiler: it comes with Bloodshot's engine, or set MOODY_RETINA_TOOLCHAIN")
        return found[-1].parent

    def identity(self) -> str:
        """A digest of the installed engine: its commit, our patch, and every compiled shader."""
        digest = hashlib.sha256()
        stamp = self.engine / "moody-commit"
        digest.update(stamp.read_bytes() if stamp.is_file() else str(self.engine.resolve()).encode())
        for shader in sorted((self.engine / "shaders").glob("*.spv")):
            digest.update(shader.name.encode() + b"\0" + hashlib.sha256(shader.read_bytes()).digest())
        return digest.hexdigest()

    def work(self) -> Path:
        """This user's folder for this engine: a new pin starts a new tree and cache."""
        return self.cache / self.identity()[:16]


def check_name(name: str) -> str:
    """`name` if it can name a film."""
    if not NAME.fullmatch(name) or name in KEYWORDS:
        raise Refused(f"'{name}' cannot name a film: lowercase letters, digits, and hyphens, starting with a letter, at most 40", 2)
    return name


def namespace(name: str) -> str:
    """The Blood namespace of the film or template `name`."""
    return "retina." + name.replace("-", "_")


def film_folder(name: str) -> Path:
    """The folder of the film `name` in the project this runs in."""
    folder = Path("retina") / check_name(name)
    main = folder / "main.blood"
    if not main.is_file():
        raise Refused(f"no film at {main}: make one with `moody-retina new {name} --from TEMPLATE`", 2)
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


def source_digest(home: Home, name: str) -> str:
    """A digest of what a picture of the film is made from: the engine, the kit, and the film's files."""
    folder = film_folder(name)
    digest = hashlib.sha256(home.identity().encode())
    for source in sorted(home.kit.glob("*.blood")):
        digest.update(source.name.encode() + b"\0" + hashlib.sha256(source.read_bytes()).digest())
    for relative in film_files(folder):
        digest.update(relative.as_posix().encode() + b"\0" + hashlib.sha256((folder / relative).read_bytes()).digest())
    return digest.hexdigest()


def copy_tree(source: Path, target: Path) -> None:
    """Copy `source` to `target` as files this user can write, whatever the modes of the installed ones."""
    if source.is_dir():
        target.mkdir(parents=True, exist_ok=True)
        for entry in source.iterdir():
            copy_tree(entry, target / entry.name)
    else:
        shutil.copyfile(source, target)


def prepare_tree(home: Home, name: str) -> Path:
    """The working tree with the current kit and the film `name` as its one film. Called under the compile lock."""
    tree = home.work() / "tree"
    if not tree.is_dir():
        if not (home.engine / "package.blood").is_file():
            raise Refused(f"no Retina engine at {home.engine}")
        partial = tree.with_name("tree.partial")
        shutil.rmtree(partial, ignore_errors=True)
        partial.mkdir(parents=True)
        for entry in ("package.blood", "package.lock", "src"):
            copy_tree(home.engine / entry, partial / entry)
        partial.rename(tree)
    for stale in (tree / "src" / "kit", tree / "src" / "retina"):
        shutil.rmtree(stale, ignore_errors=True)
    copy_tree(home.kit, tree / "src" / "kit")
    if name:
        folder = film_folder(name)
        target = tree / "src" / "retina" / name.replace("-", "_")
        for relative in film_files(folder):
            (target / relative).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(folder / relative, target / relative)
        (target / "moody_main.blood").write_text(MAIN.format(namespace=namespace(name)))
    return tree


def project_paths(text: str, tree: Path, name: str) -> str:
    """The compiler's `text` with the working tree's film named as the project's."""
    inside = f"src/retina/{name.replace('-', '_')}/"
    for prefix in (f"{tree.resolve()}/{inside}", f"{tree}/{inside}", inside):
        text = text.replace(prefix, f"retina/{name}/")
    if "moody_main.blood" in text:
        text += "\n" + MAIN_HINT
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
    """The environment the compiler runs in: its own standard library and cache, the image's packages to start."""
    cache = home.work() / "cache"
    if cache.is_dir() and sum(f.stat().st_size for f in cache.rglob("*") if f.is_file()) > CACHE_LIMIT:
        shutil.rmtree(cache)
    if not cache.is_dir() and home.seed.is_dir():
        partial = cache.with_name("cache.partial")
        shutil.rmtree(partial, ignore_errors=True)
        copy_tree(home.seed, partial)
        partial.rename(cache)
    cache.mkdir(mode=0o700, parents=True, exist_ok=True)
    env = dict(os.environ)
    env.update(
        BLOOD_CACHE_DIR=str(cache),
        BLOOD_STD_STORE=str(home.toolchain() / "std-store"),
        BLOOD_CC=home.cc,
        BLOOD_OFFLINE="1",
    )
    env.pop("BLOOD_DB", None)
    return env


def build(home: Home, name: str) -> Path:
    """The film's binary, built if anything it is made from changed since it last was."""
    stamp_value = source_digest(home, name)
    key = hashlib.sha256(str(film_folder(name).resolve()).encode()).hexdigest()[:16]
    films = home.work() / "films" / key
    films.mkdir(parents=True, exist_ok=True)
    binary, stamp = films / name, films / "stamp"
    with locked(home):
        if binary.is_file() and stamp.is_file() and stamp.read_text() == stamp_value:
            return binary
        tree = prepare_tree(home, name)
        print(f"compiling {name} (a first build takes about a minute)", file=sys.stderr, flush=True)
        stamp.unlink(missing_ok=True)
        partial = binary.with_name(binary.name + ".partial")
        command = [str(home.toolchain() / "blood"), "--all-errors", "--color", "never", "build", f"{namespace(name)}.main", "-o", str(partial)]
        result = subprocess.run(command, cwd=tree, env=compiler_environment(home), capture_output=True, text=True, errors="replace")
        if result.returncode != 0 or not partial.is_file():
            raise Refused(project_paths((result.stdout + result.stderr).strip(), tree, name))
        partial.replace(binary)
        stamp.write_text(stamp_value)
    return binary


# ---------------------------------------------------------------------------------------------
# The device


def vulkan_devices() -> list[tuple[int, str, bool]]:
    """Every Vulkan device the loader offers, as (vendor, name, has ray query).

    Asks `libvulkan` itself, so a driver that is installed but cannot start counts for nothing. Run in a child
    process (`probe`): a broken driver can crash whoever loads it.
    """
    vk = ctypes.CDLL("libvulkan.so.1")

    class Application(ctypes.Structure):
        _fields_ = [("type", ctypes.c_int), ("next", ctypes.c_void_p), ("name", ctypes.c_char_p), ("version", ctypes.c_uint32),
                    ("engine", ctypes.c_char_p), ("engine_version", ctypes.c_uint32), ("api", ctypes.c_uint32)]

    class Create(ctypes.Structure):
        _fields_ = [("type", ctypes.c_int), ("next", ctypes.c_void_p), ("flags", ctypes.c_uint32), ("application", ctypes.c_void_p),
                    ("layers", ctypes.c_uint32), ("layer_names", ctypes.c_void_p), ("extensions", ctypes.c_uint32),
                    ("extension_names", ctypes.c_void_p)]

    application = Application(type=0, api=(1 << 22) | (3 << 12))
    create = Create(type=1, application=ctypes.addressof(application))
    instance = ctypes.c_void_p()
    if vk.vkCreateInstance(ctypes.byref(create), None, ctypes.byref(instance)) != 0:
        return []
    count = ctypes.c_uint32(16)
    handles = (ctypes.c_void_p * 16)()
    vk.vkEnumeratePhysicalDevices(instance, ctypes.byref(count), handles)
    found = []
    for handle in handles[: count.value]:
        device = ctypes.c_void_p(handle)
        # VkPhysicalDeviceProperties: apiVersion, driverVersion, vendorID, deviceID, deviceType, deviceName[256]
        properties = ctypes.create_string_buffer(2048)
        vk.vkGetPhysicalDeviceProperties(device, properties)
        vendor = int.from_bytes(properties.raw[8:12], sys.byteorder)
        label = properties.raw[20:276].split(b"\0")[0].decode(errors="replace")
        total = ctypes.c_uint32()
        vk.vkEnumerateDeviceExtensionProperties(device, None, ctypes.byref(total), None)
        # VkExtensionProperties: extensionName[256], specVersion
        extensions = ctypes.create_string_buffer(260 * max(total.value, 1))
        vk.vkEnumerateDeviceExtensionProperties(device, None, ctypes.byref(total), extensions)
        names = {extensions.raw[260 * i : 260 * i + 256].split(b"\0")[0] for i in range(total.value)}
        found.append((vendor, label, b"VK_KHR_ray_query" in names))
    vk.vkDestroyInstance(instance, None)
    return found


def probe() -> list[tuple[int, str, bool]]:
    """`vulkan_devices` from a child process; nothing where it fails or hangs."""
    try:
        result = subprocess.run([sys.executable, str(Path(__file__).resolve()), "probe-device"], capture_output=True, text=True, timeout=60)
        return [(int(v), str(n), bool(r)) for v, n, r in json.loads(result.stdout)]
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return []


@dataclass(frozen=True)
class Device:
    """Which Vulkan a film runs on: a label for the person, and what the environment names it with."""

    label: str
    nvidia: bool


def software_drivers() -> list[Path]:
    """Mesa's software Vulkan driver descriptions on this machine."""
    return sorted(Path("/usr/share/vulkan/icd.d").glob("lvp_icd*.json"))


def choose_device(home: Home, found: Callable[[], list[tuple[int, str, bool]]] = probe) -> Device:
    """NVIDIA where one with ray query answers and the denoiser can run on it, else the processor."""
    if os.environ.get("MOODY_RETINA_DEVICE") != "cpu" and any(home.oidn.glob("libOpenImageDenoise_device_cuda.so*")):
        for vendor, label, traces in found():
            if vendor == NVIDIA_VENDOR and traces:
                return Device(label, True)
    return Device("the processor (Mesa lavapipe)", False)


def cores() -> int:
    """How many processors this process may use."""
    return len(os.sched_getaffinity(0))


def runtime(home: Home, device: Device) -> dict[str, str]:
    """The environment a film runs in."""
    env = dict(os.environ)
    env["LD_LIBRARY_PATH"] = str(home.oidn)
    if not device.nvidia:
        drivers = software_drivers()
        if drivers:
            env["VK_ICD_FILENAMES"] = env["VK_DRIVER_FILES"] = os.pathsep.join(str(d) for d in drivers)
        env.setdefault("LP_NUM_THREADS", str(min(cores(), 32)))
    return env


@contextlib.contextmanager
def stage(home: Home, binary: Path, folder: Path) -> Iterator[Path]:
    """A folder to run the film in: the engine's `shaders/`, the film's `assets/`, and an empty `frames/`."""
    run = Path(tempfile.mkdtemp(prefix="run-", dir=binary.parent))
    try:
        (run / "frames").mkdir()
        (run / "shaders").symlink_to((home.engine / "shaders").resolve())
        if (folder / "assets").is_dir():
            film_files(folder)
            copy_tree(folder / "assets", run / "assets")
        yield run
    finally:
        shutil.rmtree(run, ignore_errors=True)


# ---------------------------------------------------------------------------------------------
# The picture and the film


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


def fitted(aspect: float, side: int) -> tuple[int, int]:
    """The even size of shape `aspect` whose longer side is `side`."""
    width, height = (side, side / aspect) if aspect >= 1 else (side * aspect, side)
    return max(round(width / 2) * 2, 16), max(round(height / 2) * 2, 16)


@dataclass(frozen=True)
class Picture:
    """The settings a frame is rendered with: everything about it that is not the film."""

    width: int
    height: int
    instants: int
    samples: int
    neighbors: int
    crystal: int
    finished: bool = False

    def spp(self) -> int:
        """Samples per pixel."""
        return self.instants * self.samples

    def arguments(self, first: int, last: int) -> list[str]:
        """The film binary's arguments for the frames `first` to `last`."""
        values = (first, last, 1, self.width, self.instants, self.samples, "frames", self.neighbors, self.crystal, self.height, int(self.finished))
        return [str(value) for value in values]


def picture(timeline: "Clock", size: str | None, samples: int | None, side: int, default_samples: int, finished: bool, moving: int) -> Picture:
    """The settings asked for, or the defaults of a draft or a finished picture.

    A pixel's samples are split over instants of the shutter, at most `moving` of them, which is what draws motion
    blur. A finished picture also joins neighbor frames against flicker and gives solid glass more samples, both as
    the film asks (`Clock`).
    """
    width, height = pixels(size) if size else fitted(timeline.aspect, side)
    total = default_samples if samples is None else samples
    if not 1 <= total <= 4096:
        raise Refused("--samples is from 1 to 4096", 2)
    instants = min(total, moving)
    neighbors, crystal = (timeline.neighbors, timeline.crystal) if finished else (0, 1)
    return Picture(width, height, instants, -(-total // instants), neighbors, crystal, finished)


@dataclass(frozen=True)
class Clock:
    """A film's length, shape, and what its finished frames ask for, as its binary reports them."""

    fps: int
    frames: int
    aspect: float
    neighbors: int = 1
    crystal: int = 2

    def frame(self, at: str) -> int:
        """The frame `at` names, held inside the film."""
        return min(max(round(seconds(at, self.fps) * self.fps), 0), self.frames - 1)


def clock(run: Path, binary: Path) -> Clock:
    """The film's frame rate, length, and shape."""
    result = subprocess.run([str(binary), "info"], cwd=run, capture_output=True, text=True, errors="replace", timeout=120)
    try:
        said = json.loads(result.stdout.strip().splitlines()[-1])
        return Clock(int(said["fps"]), int(said["frames"]), float(said["aspect"]), int(said.get("neighbors", 1)), int(said.get("crystal", 2)))
    except (IndexError, KeyError, ValueError):
        raise Refused((result.stderr + result.stdout).strip() or f"the film stopped with status {result.returncode}") from None


def frame_file(frame: int) -> str:
    """The name of frame number `frame`."""
    return f"{10000 + frame}.png"


def trace(run: Path, home: Home, device: Device, binary: Path, shot: Picture, first: int, last: int, landed: Callable[[int, int, Path], None]) -> None:
    """Render the frames `first` to `last` in `run`, calling `landed(frame, milliseconds, file)` as each is written."""
    said: list[str] = []
    command = [str(binary), *shot.arguments(first, last)]
    with subprocess.Popen(command, cwd=run, env=runtime(home, device), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace") as film:
        try:
            for line in film.stdout or []:
                found = FRAME_LINE.fullmatch(line.strip())
                if found:
                    number = int(found.group(1))
                    landed(number, int(found.group(2)), run / "frames" / frame_file(number))
                else:
                    said.append(line.rstrip())
        except BaseException:
            film.kill()
            raise
    if film.returncode != 0:
        raise Refused("\n".join(said[-20:]) or f"the film stopped with status {film.returncode}")


def publish(source: Path, target: Path) -> None:
    """Put `source` at `target` whole: copied beside it under a name of this machine and process, then renamed."""
    partial = target.with_name(f".{target.name}.{socket.gethostname()}.{os.getpid()}.partial")
    try:
        shutil.copyfile(source, partial)
        os.replace(partial, target)
    finally:
        partial.unlink(missing_ok=True)


def output_folder(name: str, *parts: str) -> Path:
    """The film's `out/` folder, or one inside it, made."""
    folder = Path("retina", name, "out", *parts)
    if any(part.is_symlink() for part in (folder, *folder.parents)):
        raise Refused(f"{folder} goes through a symlink")
    folder.mkdir(parents=True, exist_ok=True)
    return folder.resolve()


@dataclass(frozen=True)
class Store:
    """One set of frames: those of one source and one `Picture`."""

    folder: Path
    source: str
    shot: Picture
    frames: int
    fps: int

    def missing(self, first: int, end: int) -> list[int]:
        """The frames from `first` up to `end` not rendered yet."""
        return [frame for frame in range(first, end) if not (self.folder / frame_file(frame)).is_file()]


def open_store(name: str, source: str, shot: Picture, timeline: Clock) -> Store:
    """The frame folder for this source and these settings, made with its `shot.json`."""
    key = hashlib.sha256(json.dumps([source, asdict(shot), timeline.frames, timeline.fps]).encode()).hexdigest()[:16]
    folder = output_folder(name, "frames", key)
    described = {"source": source, "shot": asdict(shot), "frames": timeline.frames, "fps": timeline.fps}
    if not (folder / "shot.json").is_file():
        with tempfile.NamedTemporaryFile("w", delete=False) as scratch:
            json.dump(described, scratch)
        publish(Path(scratch.name), folder / "shot.json")
        os.unlink(scratch.name)
    return Store(folder, source, shot, timeline.frames, timeline.fps)


def stores(name: str) -> list[Store]:
    """Every frame folder of the film that has a readable `shot.json`."""
    found = []
    for described in sorted(Path("retina", name, "out", "frames").glob("*/shot.json")):
        try:
            said = json.loads(described.read_text())
            found.append(Store(described.parent.resolve(), said["source"], Picture(**said["shot"]), int(said["frames"]), int(said["fps"])))
        except (OSError, KeyError, TypeError, ValueError):
            continue
    return found


def spans(frames: list[int]) -> list[tuple[int, int]]:
    """Sorted `frames` as runs of consecutive numbers, (first, last)."""
    runs: list[tuple[int, int]] = []
    for frame in frames:
        if runs and frame == runs[-1][1] + 1:
            runs[-1] = (runs[-1][0], frame)
        else:
            runs.append((frame, frame))
    return runs


def named(frames: list[int]) -> str:
    """Frames as a person reads them, `0-11, 40`."""
    return ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in spans(frames))


def duration(text: float) -> str:
    """A count of seconds as a person says it."""
    if text < 90:
        return f"{max(round(text), 1)} s"
    if text < 5400:
        return f"{round(text / 60)} min"
    return f"{text / 3600:.1f} h"


def estimate(startup: float, each: float, frames: int, runs: int) -> float:
    """Seconds for `frames` more frames in `runs` separate runs, at `each` a frame plus `startup` a run."""
    return each * frames + startup * runs


def fill(run: Path, home: Home, device: Device, binary: Path, store: Store, first: int, end: int) -> None:
    """Render the frames of the range that are missing, saying how long it will take and how far it is.

    The estimate comes from two consecutive frames rendered first, the second of which costs what a frame in a run
    costs; a run's start (loading the scene, building pipelines, and tracing the neighbor frames the first one is
    joined with) is what the two took beyond that. Both frames are kept. What is left is told from the middle one of
    the last frames' own times, which a run's first frame, slower for its neighbors, does not sway.
    """
    wanted = store.missing(first, end)
    done = end - first - len(wanted)
    print(f"{end - first} frames at {store.shot.width}x{store.shot.height}, {store.shot.spp()} samples per pixel, on {device.label}, {cores()} cores"
          + (f": {done} already done" if done else ""), flush=True)
    if not wanted:
        return
    shown = time.monotonic()
    times: list[float] = []
    finished = 0
    probing = False

    def landed(frame: int, milliseconds: int, file: Path) -> None:
        nonlocal shown, finished
        publish(file, store.folder / frame_file(frame))
        file.unlink()
        times.append(milliseconds / 1000)
        finished += 1
        if not probing and len(times) > 1 and time.monotonic() - shown >= PROGRESS_EVERY:
            shown = time.monotonic()
            left = statistics.median(times[-PROGRESS_FRAMES:]) * (len(wanted) - finished)
            print(f"{done + finished} of {end - first} frames done, about {duration(left)} left", flush=True)

    if len(wanted) > ESTIMATE_FRAMES:
        pairs = [run_ for run_ in spans(wanted) if run_[1] > run_[0]]
        a = pairs[0][0] if pairs else wanted[0]
        b = a + 1 if pairs else a
        start = time.monotonic()
        probing = True
        trace(run, home, device, binary, store.shot, a, b, landed)
        probing = False
        wall = time.monotonic() - start
        each = times[-1]
        startup = max(wall - each * len(times), 0.0)
        wanted_after = [frame for frame in wanted if frame not in (a, b)]
        total = estimate(startup, each, len(wanted_after), len(spans(wanted_after)))
        print(f"estimate: about {duration(total)} for {len(wanted_after)} more frames, {each:.1f} s a frame on this machine", flush=True)
        shown = time.monotonic()
        finished = 0
        done = end - first - len(wanted_after)
        rest = wanted_after
        # two of the typical frame, so the next run's slow first one is outvoted
        times[:] = [each, each]
        wanted = wanted_after
    else:
        rest = wanted
    for a, b in spans(rest):
        trace(run, home, device, binary, store.shot, a, b, landed)
    lost = store.missing(first, end)
    if lost:
        raise Refused(f"the film ended without writing frames {named(lost)}")


def ffmpeg(home: Home, arguments: list[str]) -> None:
    """Run the image's FFmpeg."""
    command = [home.ffmpeg, "-nostdin", "-v", "error", "-y", *arguments]
    result = subprocess.run(command, capture_output=True, text=True, errors="replace")
    if result.returncode != 0:
        raise Refused(f"ffmpeg: {result.stderr.strip()}")


def encode_arguments(store: Store, sound: Path | None, output: Path) -> list[str]:
    """FFmpeg's arguments for the video of a full set of frames, with `sound` cut or padded to its length.

    The frames are full-range sRGB; the video is limited-range BT.709 and tagged so, on its frames as well as the
    encoder: FFmpeg 8 writes a frame's own tags, unknown ones included, over the encoder's. Only the file protocol is
    allowed, so a playlist given as a sound reads nothing over the network.
    """
    only_files = ["-protocol_whitelist", "file"]
    length = store.frames / store.fps
    inputs = [*only_files, "-framerate", str(store.fps), "-start_number", "10000", "-i", f"file:{store.folder}/%05d.png"]
    audio: list[str] = []
    if sound:
        inputs += [*only_files, "-i", f"file:{sound}"]
        audio = ["-filter_complex", f"[1:a:0]apad,atrim=duration={length:.6f}[a]", "-map", "[a]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
    return [
        *inputs, "-map", "0:v:0", *audio, "-frames:v", str(store.frames),
        "-vf", "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv",
        "-c:v", "libx264", "-preset", "slow", "-crf", "17",
        "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-movflags", "+faststart", "-f", "mp4", f"file:{output}",
    ]


def assemble(home: Home, name: str, store: Store, sound: Path | None) -> None:
    """Encode `out/NAME.mp4` from a full set of frames, with its cover and sheet, each renamed into place whole."""
    target = output_folder(name)
    with tempfile.TemporaryDirectory(prefix="encode-") as scratch:
        film, cover, sheet = (Path(scratch) / part for part in (f"{name}.mp4", f"{name}.jpg", "sheet.png"))
        ffmpeg(home, encode_arguments(store, sound, film))
        middle = store.folder / frame_file(store.frames // 2)
        ffmpeg(home, ["-i", f"file:{middle}", "-q:v", "2", "-frames:v", "1", "-update", "1", f"file:{cover}"])
        step = max(store.frames // 12, 1)
        picks = f"select='not(mod(n\\,{step}))',scale=360:-2,tile=4x3:padding=4"
        ffmpeg(home, ["-framerate", str(store.fps), "-start_number", "10000", "-i", f"file:{store.folder}/%05d.png",
                      "-vf", picks, "-frames:v", "1", "-update", "1", f"file:{sheet}"])
        for made in (film, cover, sheet):
            publish(made, target / made.name)
            print(os.path.relpath(target / made.name))


def contact_sheet(home: Home, pictures: list[tuple[Path, str]], sheet: Path) -> None:
    """The `pictures`, each with its label, in rows of three."""
    inputs, filters = [], []
    for index, (file, label) in enumerate(pictures):
        inputs += ["-i", f"file:{file}"]
        text = f",drawtext=fontfile={FONT}:text='{label}':x=8:y=8:fontsize=18:fontcolor=white:box=1:boxcolor=black@0.6" if FONT.is_file() else ""
        filters.append(f"[{index}:v]scale=480:-2,format=rgb24{text}[v{index}]")
    columns = min(len(pictures), 3)
    joined = "".join(f"[v{index}]" for index in range(len(pictures)))
    filters.append(f"{joined}concat=n={len(pictures)}:v=1:a=0,tile={columns}x{-(-len(pictures) // columns)}:padding=4[out]")
    ffmpeg(home, [*inputs, "-filter_complex", ";".join(filters), "-map", "[out]", "-frames:v", "1", "-update", "1", f"file:{sheet}"])


def sound_file(path: str | None) -> Path | None:
    """The sound asked for, which must be there."""
    if not path:
        return None
    sound = Path(path).resolve()
    if not sound.is_file():
        raise Refused(f"no sound file at {path}", 2)
    return sound


# ---------------------------------------------------------------------------------------------
# Commands


def templates(home: Home, options: argparse.Namespace) -> None:
    """Print each template and the first `///` line of its `main.blood`."""
    for main_file in sorted(home.templates.glob("*/main.blood")):
        line = next((line[3:].strip() for line in main_file.read_text().splitlines() if line.startswith("///")), "")
        print(f"{main_file.parent.name:<16} {line}")


def new(home: Home, options: argparse.Namespace) -> None:
    """Make `retina/NAME/` from a template, in the film's own namespace."""
    name = check_name(options.name)
    template = home.templates / check_name(options.template)
    if not (template / "main.blood").is_file():
        raise Refused(f"no template '{options.template}': `moody-retina templates` lists them", 2)
    folder = Path("retina") / name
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
    """Compile the film, then render its first and last frame tiny, which runs `monta` and `pose`."""
    device = choose_device(home)
    binary = build(home, options.name)
    with stage(home, binary, film_folder(options.name)) as run:
        timeline = clock(run, binary)
        shot = Picture(*fitted(timeline.aspect, 64), 1, 1, 0, 1)
        for frame in sorted({0, timeline.frames - 1}):
            trace(run, home, device, binary, shot, frame, frame, lambda *_: None)
    print(f"ok: {options.name} is {timeline.frames / timeline.fps:g} s, {timeline.frames} frames at {timeline.fps} fps, composed {timeline.aspect:.3g}:1")


def look(home: Home, options: argparse.Namespace) -> None:
    """Render stills into `out/look/` and a sheet of them at `out/sheet.png`."""
    device = choose_device(home)
    binary = build(home, options.name)
    with stage(home, binary, film_folder(options.name)) as run:
        timeline = clock(run, binary)
        shot = picture(timeline, options.size, options.samples, LOOK_SIDE, LOOK_SAMPLES, False, 4)
        if options.at:
            frames = [timeline.frame(at) for at in options.at.split(",")]
        else:
            frames = [timeline.frames * part // 100 for part in (10, 50, 90)]
        frames = sorted(set(frames))
        target = output_folder(options.name, "look")
        pictures: list[tuple[Path, str]] = []

        def landed(frame: int, milliseconds: int, file: Path) -> None:
            label = f"{frame / timeline.fps:.2f}s"
            still = target / f"{label}.png"
            publish(file, still)
            pictures.append((still, label))
            print(f"{os.path.relpath(still)}  ({milliseconds / 1000:.1f} s)", flush=True)

        for frame in frames:
            trace(run, home, device, binary, shot, frame, frame, landed)
        if len(pictures) != len(frames):
            raise Refused("the film ended without writing every still")
        sheet = output_folder(options.name) / "sheet.png"
        contact_sheet(home, pictures, sheet)
        print(os.path.relpath(sheet))


def render(home: Home, options: argparse.Namespace) -> None:
    """Render the frames asked for that are not there yet, and the video once the whole film is."""
    sound = sound_file(options.sound)
    device = choose_device(home)
    source = source_digest(home, options.name)
    binary = build(home, options.name)
    with stage(home, binary, film_folder(options.name)) as run:
        timeline = clock(run, binary)
        side, total, moving = (DRAFT_SIDE, DRAFT_SAMPLES, 2) if options.draft else (FINAL_SIDE, FINAL_SAMPLES, 8)
        shot = picture(timeline, options.size, options.samples, side, total, not options.draft, moving)
        first = timeline.frame(options.start) if options.start else 0
        end = min(round(seconds(options.end, timeline.fps) * timeline.fps), timeline.frames) if options.end else timeline.frames
        if end <= first:
            raise Refused("--to must be after --from", 2)
        store = open_store(options.name, source, shot, timeline)
        began = time.monotonic()
        fill(run, home, device, binary, store, first, end)
    if source_digest(home, options.name) != source:
        raise Refused("the film changed while it rendered: run the render again for frames of what it is now")
    left = store.missing(0, store.frames)
    if left:
        print(f"frames {first}-{end - 1} are done in {duration(time.monotonic() - began)}; {len(left)} of {store.frames} are still to do "
              f"({named(left)}). `moody-retina join {options.name}` makes the video once all are there")
        return
    assemble(home, options.name, store, sound)
    print(f"rendered the {'draft' if options.draft else 'film'} in {duration(time.monotonic() - began)}")


def join(home: Home, options: argparse.Namespace) -> None:
    """Make the video from the frames of the film as it is now: the largest complete set."""
    sound = sound_file(options.sound)
    source = source_digest(home, options.name)
    every = stores(options.name)
    current = [store for store in every if store.source == source]
    if not current:
        stale = " (those there are of the film before it changed)" if every else ""
        raise Refused(f"no frames of {options.name} as it is now{stale}: `moody-retina render {options.name}` first")
    weight = lambda store: store.shot.width * store.shot.height * store.shot.spp()
    complete = [store for store in current if not store.missing(0, store.frames)]
    if not complete:
        nearest = min(current, key=lambda store: len(store.missing(0, store.frames)) / store.frames)
        left = nearest.missing(0, nearest.frames)
        raise Refused(f"{len(left)} of {nearest.frames} frames are missing at {nearest.shot.width}x{nearest.shot.height}: {named(left)}")
    assemble(home, options.name, max(complete, key=weight), sound)


DECLARATION = re.compile(r"^pub (fn|struct|enum|const|type) ([A-Za-z_][\w.]*)")


def declarations(folder: Path) -> Iterator[tuple[Path, int, str, str]]:
    """Every public declaration under `folder`: file, line number, signature, and doc comment."""
    for source in sorted(folder.rglob("*.blood")):
        if source.stem.endswith("_tests") or source.stem.startswith(("comprueba", "c_api", "saca_glb")):
            continue
        doc: list[str] = []
        lines = source.read_text(errors="replace").splitlines()
        for number, line in enumerate(lines, 1):
            if line.startswith("///"):
                doc.append(line[3:].strip())
                continue
            if DECLARATION.match(line):
                signature = line.split(" {")[0].rstrip()
                if line.startswith(("pub struct", "pub enum")) and not line.rstrip().endswith("}"):
                    for inner in lines[number:]:
                        if inner.startswith("}"):
                            break
                        inner = inner.strip()
                        if inner and not inner.startswith(("//", "@", "priv ")):
                            signature += "\n      " + inner.removeprefix("pub ")
                elif line.startswith(("pub struct", "pub enum")):
                    signature = line.rstrip()
                yield source, number, signature, " ".join(doc)
            if not line.startswith("@"):
                doc = []


# What a person calls a thing the engine names in Spanish
SPANISH = {
    "box": "caja", "camera": "camara", "cloth": "tela", "cylinder": "cilindro", "floor": "suelo", "frame": "fotograma",
    "fur": "pelo", "glass": "cristal", "grade": "revelado", "hair": "pelo", "leaf": "hoja", "light": "luz", "liquid": "agua",
    "mesh": "malla", "object": "objeto", "scene": "escena", "settings": "ajustes", "shape": "formas", "sky": "cielo",
    "skin": "piel", "smoke": "humo", "sphere": "esfera", "steam": "humo", "texture": "textura", "tube": "tubo", "water": "agua",
}


def catalog(home: Home, options: argparse.Namespace) -> None:
    """Search the public declarations of the engine and the kit for every word given, in English or Spanish."""
    words = [word.casefold() for word in options.words]
    found = 0
    for folder in (home.kit, home.engine / "src" / "motor", home.engine / "src" / "anim"):
        for source, number, signature, doc in declarations(folder):
            text = f"{source.stem} {signature} {doc}".casefold()
            if all(word in text or (word in SPANISH and SPANISH[word] in text) for word in words):
                found += 1
                if found <= options.limit:
                    print(f"{source}:{number}\n  {signature}" + (f"\n  {doc}" if doc else ""))
    if not found:
        raise Refused("nothing found: the engine's names are Spanish (GUIDE.md translates them)")
    if found > options.limit:
        print(f"... {found - options.limit} more: add a word, or --limit")


def parser() -> argparse.ArgumentParser:
    """The command line."""
    top = argparse.ArgumentParser(prog="moody-retina", description="Path-traced films on the Retina engine, from a project's folder.")
    commands = top.add_subparsers(dest="command", required=True)
    commands.add_parser("templates", help="list the templates").set_defaults(run=templates)
    made = commands.add_parser("new", help="make retina/NAME/ from a template")
    made.add_argument("name")
    made.add_argument("--from", dest="template", required=True)
    made.set_defaults(run=new)

    def film_command(verb: str, run: Callable[[Home, argparse.Namespace], None], text: str) -> argparse.ArgumentParser:
        command = commands.add_parser(verb, help=text)
        command.add_argument("name")
        command.set_defaults(run=run)
        return command

    film_command("check", check, "compile, then run the film once, tiny")
    looked = film_command("look", look, "stills and a sheet of them")
    looked.add_argument("--at", help="times, such as 0.5,1.5,3 (seconds), 500ms, or f30")
    looked.add_argument("--size", help="WxH, default 640 on the longer side")
    looked.add_argument("--samples", type=int, help="samples per pixel, default 8")
    rendered = film_command("render", render, "render the frames and retina/NAME/out/NAME.mp4")
    rendered.add_argument("--draft", action="store_true", help="480 on the longer side, 4 samples")
    rendered.add_argument("--from", dest="start", metavar="T")
    rendered.add_argument("--to", dest="end", metavar="T")
    rendered.add_argument("--size", help="WxH, default 1280 on the longer side")
    rendered.add_argument("--samples", type=int, help="samples per pixel, default 16")
    rendered.add_argument("--sound", metavar="FILE", help="the video's sound, cut or padded to the film")
    joined = film_command("join", join, "make the video from frames already rendered")
    joined.add_argument("--sound", metavar="FILE", help="the video's sound, cut or padded to the film")
    searched = commands.add_parser("catalog", help="search what the engine has")
    searched.add_argument("words", nargs="+")
    searched.add_argument("--limit", type=int, default=20)
    searched.set_defaults(run=catalog)
    return top


def stopped(number: int, frame: object) -> None:
    """End a signaled command through its cleanup, so no film is left running."""
    raise KeyboardInterrupt


def main(arguments: list[str] | None = None) -> int:
    """Run one command; the exit code is 0 done, 1 the film failed, 2 the command was wrong."""
    arguments = sys.argv[1:] if arguments is None else arguments
    if arguments == ["probe-device"]:
        print(json.dumps(vulkan_devices()))
        return 0
    options = parser().parse_args(arguments)
    signal.signal(signal.SIGTERM, stopped)
    try:
        options.run(Home.from_environment(dict(os.environ)), options)
    except Refused as refused:
        print(refused, file=sys.stderr)
        return refused.status
    except KeyboardInterrupt:
        return 130
    except (OSError, subprocess.TimeoutExpired) as error:
        print(f"moody-retina: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
