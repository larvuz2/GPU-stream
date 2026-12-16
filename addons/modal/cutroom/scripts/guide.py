# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Save and render versioned cinematic blocking guides.

Supply a validated shot plan with `guide save`, inspect it with `guide review`,
and render a silent 24 fps MP4 and a contact sheet with `guide render`. Use
`--shot` to preview a single shot, `--quality full` for larger frames, or both.
The contact sheet shows the opening, midpoint, and final frame of every
selected shot. FFmpeg assembles the continuous guide at the planned cuts.

Plans and previews live under `guides/NAME/REVISION` in the project. Revision
IDs hash the validated plan. A replacement requires `--expect` with the
current revision. Use `--expect none` to create a new guide. Historical
revisions remain available for review. Only the current revision can render.
The renderer reads numerical scene data and reuses matching shot renders
across revisions. Each command returns one JSON result on stdout.
"""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import importlib
import io
import json
import math
import os
import re
import shutil
import stat
import subprocess
import sys
from contextlib import ExitStack, contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory, TemporaryFile
from typing import Any, BinaryIO, Iterator
from uuid import uuid4

from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
LIB = HERE.parent / "lib"
if not LIB.is_dir():
    LIB = HERE.parents[3] / "moody" / "control"
sys.path.insert(0, str(LIB))

guide_plan = importlib.import_module("guide_plan")

ENGINE = HERE.parent / "bin" / "guide-render"
FFMPEG = "/usr/bin/ffmpeg"
ID = re.compile(r"[a-z][a-z0-9_-]{0,31}")
REVISION = re.compile(r"[a-f0-9]{64}")
SHORT_SIDE = {"draft": 480, "full": 1080}
ENCODING = {"draft": ("ultrafast", "25"), "full": ("veryfast", "19")}
PASSES = ("guide", "wire", "depth", "ids", "clean")
RENDER_FORMAT = "v1"
SHEET_FORMAT = "sheet-v2"
SHEET_MARKER = f"{SHEET_FORMAT}\n".encode()
FONTS = (
    "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
)
Plan = dict[str, Any]


class Directory:
    """File operations pinned to an opened directory and refusing symlinks.

    A guide's advisory lock covers save, render, and review. Output files
    publish by rename, with the result marker committed after its artifacts.
    """

    def __init__(self, fd: int) -> None:
        self.fd = fd

    @contextmanager
    def child(self, name: str, *, create: bool = False) -> Iterator[Directory]:
        if create:
            try:
                os.mkdir(name, dir_fd=self.fd)
            except FileExistsError:
                pass
        fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=self.fd)
        try:
            yield Directory(fd)
        finally:
            os.close(fd)

    @contextmanager
    def read(self, name: str) -> Iterator[BinaryIO]:
        """Open a regular file with nonblocking semantics for invalid file types."""
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=self.fd)
        with os.fdopen(fd, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise ValueError(f"{name} must be a regular file")
            yield stream

    def exists(self, name: str) -> bool:
        try:
            with self.read(name) as stream:
                return os.fstat(stream.fileno()).st_size > 0
        except FileNotFoundError:
            return False

    def write(self, name: str, source: BinaryIO) -> None:
        """Publish a complete file by renaming a unique temporary file in its directory."""
        temporary = f".{uuid4().hex}.tmp"
        fd = os.open(
            temporary,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
            0o644,
            dir_fd=self.fd,
        )
        try:
            with os.fdopen(fd, "wb") as target:
                shutil.copyfileobj(source, target)
            os.replace(temporary, name, src_dir_fd=self.fd, dst_dir_fd=self.fd)
        finally:
            try:
                os.unlink(temporary, dir_fd=self.fd)
            except FileNotFoundError:
                pass

    def install(self, path: Path, name: str) -> None:
        with path.open("rb") as source:
            self.write(name, source)

    def copy_to(self, name: str, path: Path) -> None:
        with self.read(name) as source, path.open("wb") as target:
            shutil.copyfileobj(source, target)

    def digest(self, name: str) -> str:
        """Hash a regular file without loading the whole video into memory."""
        result = hashlib.sha256()
        with self.read(name) as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                result.update(block)
        return result.hexdigest()


def canonical(plan: Plan) -> bytes:
    """Encode the validated plan consistently for revision IDs."""
    return json.dumps(plan, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()


def read_plan(stream: BinaryIO) -> Plan:
    raw = stream.read(guide_plan.MAX_PLAN_BYTES + 1)
    if len(raw) > guide_plan.MAX_PLAN_BYTES:
        raise ValueError("plan file exceeds 4 MiB")
    return guide_plan.loads(raw)


def project_plan(project: Directory, relative: str) -> Plan:
    """Read the explicitly provided plan without following project symlinks."""
    path = Path(relative)
    if not path.parts or path.is_absolute() or ".." in path.parts or "\x00" in relative:
        raise ValueError("--plan-file must be a project-relative file path without '..'")
    with ExitStack() as stack:
        directory = project
        for name in path.parts[:-1]:
            directory = stack.enter_context(directory.child(name))
        with directory.read(path.name) as stream:
            return read_plan(stream)


@contextmanager
def open_guide(project: Directory, name: str, *, create: bool) -> Iterator[Directory]:
    """Serialize operations on this guide's state and artifacts in the project."""
    with ExitStack() as stack:
        try:
            guides = stack.enter_context(project.child("guides", create=create))
            guide = stack.enter_context(guides.child(name, create=create))
        except FileNotFoundError as exc:
            raise ValueError(f"guide {name!r} has no saved revision") from exc
        fcntl.flock(guide.fd, fcntl.LOCK_EX)
        yield guide


def current_revision(home: Directory) -> str | None:
    try:
        with home.read("current") as stream:
            revision = stream.read(66).decode("ascii").removesuffix("\n")
    except FileNotFoundError:
        return None
    if not REVISION.fullmatch(revision):
        raise ValueError("saved current revision ID is invalid")
    return revision


def saved_plan(version: Directory, revision: str) -> Plan:
    """Validate stored plans and detect edits to immutable revision files."""
    with version.read("plan.json") as stream:
        plan = read_plan(stream)
    if hashlib.sha256(canonical(plan)).hexdigest() != revision:
        raise ValueError(f"saved plan does not match revision {revision}")
    return plan


def save(home: Directory, plan: Plan, expect: str | None) -> str:
    """Advance the current revision only when the caller's base still matches."""
    data = canonical(plan)
    revision = hashlib.sha256(data).hexdigest()
    current = current_revision(home)
    if expect == "none" and current is not None:
        raise ValueError(f"guide already exists at revision {current}")
    if expect not in (None, "none") and expect != current:
        raise ValueError(f"stale guide revision, current is {current or 'none'}")
    if expect is None and current not in (None, revision):
        raise ValueError(f"must pass --expect {current} to replace the current revision")
    with home.child(revision, create=True) as version:
        if version.exists("plan.json"):
            saved_plan(version, revision)
        else:
            version.write("plan.json", io.BytesIO(data))
    home.write("current", io.BytesIO(f"{revision}\n".encode()))
    return revision


def dimensions(aspect: str, quality: str) -> tuple[int, int]:
    """Scale the short edge to the selected size while preserving an exact even-pixel aspect."""
    width, height = map(int, aspect.split(":"))
    divisor = math.gcd(width, height)
    width, height = width // divisor, height // divisor
    short_edge = min(width, height)
    multiplier = (SHORT_SIDE[quality] + short_edge) // (2 * short_edge) * 2
    return width * multiplier, height * multiplier


def scene_data(shot: Plan) -> bytes:
    """Translate a validated scene into the renderer's fixed whitespace protocol."""
    cameras, objects = shot["camera"], shot["objects"]
    lines: list[list[Any]] = [["GUIDE1", len(cameras), len(objects)]]
    for key in cameras:
        lines.append([key["frame"], *key["eye"], *key["target"], key["lens"], key["roll"]])
    for obj in objects:
        rgb = bytes.fromhex(obj["color"][1:])
        lines.append([obj["shape"], *rgb, *obj["size"], len(obj["keys"])])
        for key in obj["keys"]:
            lines.append([key["frame"], *key["position"], *key["rotation"], key["pose"], int(key["visible"])])
    return ("\n".join(" ".join(map(str, row)) for row in lines) + "\n").encode("ascii")


def renderer_key() -> bytes:
    """Identify the installed renderer for reuse across versions of a guide."""
    try:
        return hashlib.sha256(ENGINE.read_bytes()).digest()
    except FileNotFoundError as exc:
        raise ValueError("the Cut Room guide renderer is missing from this image") from exc


def shot_key(shot: Plan, size: tuple[int, int], quality: str, view: str, renderer: bytes) -> str:
    """Hash the actual render inputs, allowing editorial-only edits to reuse pixels."""
    encoding = f"{RENDER_FORMAT} {quality} {view} {size} {shot['frames']} {guide_plan.FPS}"
    return hashlib.sha256(renderer + encoding.encode() + b"\n" + scene_data(shot)).hexdigest()


def ffmpeg(*args: str, cwd: Path, stdin: Any = subprocess.DEVNULL, timeout: int = 180) -> None:
    """Run the image's FFmpeg with only fixed local file names or a raw-video pipe."""
    command = [FFMPEG, "-nostdin", "-hide_banner", "-loglevel", "error", "-y", *args]
    done = subprocess.run(command, stdin=stdin, capture_output=True, cwd=cwd, timeout=timeout, check=False)
    if done.returncode:
        detail = done.stderr.decode(errors="replace").strip()[-500:]
        raise ValueError(f"FFmpeg guide rendering failed ({done.returncode}) {detail}")


def render_clip(shot: Plan, size: tuple[int, int], quality: str, view: str, path: Path) -> None:
    """Stream bounded RGB frames into H.264, keeping raw frames off the workspace."""
    width, height = size
    preset, crf = ENCODING[quality]
    command = [str(ENGINE), str(width), str(height), str(shot["frames"]), "-", view]
    timeout = min(600, max(60, shot["frames"] // 6))
    with TemporaryFile() as inputs, TemporaryFile() as errors:
        inputs.write(scene_data(shot))
        inputs.seek(0)
        with subprocess.Popen(command, stdin=inputs, stdout=subprocess.PIPE, stderr=errors, cwd=path.parent) as engine:
            try:
                ffmpeg(
                    "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", f"{width}x{height}",
                    "-framerate", str(guide_plan.FPS), "-i", "pipe:0", "-an",
                    "-c:v", "libx264", "-preset", preset, "-crf", crf, "-pix_fmt", "yuv420p",
                    "-threads", "4", "-video_track_timescale", "24000", "-movie_timescale", "24000",
                    "-movflags", "+faststart", path.name, cwd=path.parent, stdin=engine.stdout, timeout=timeout,
                )
                status = engine.wait(timeout=10)
            finally:
                if engine.poll() is None:
                    engine.kill()
            if status:
                errors.seek(0)
                detail = errors.read(500).decode(errors="replace").strip()
                raise ValueError(f"guide renderer failed ({status}) {detail}")


def thumb_size(aspect: str) -> tuple[int, int]:
    """Give portrait panels more height and wide panels more width."""
    width, height = map(int, aspect.split(":"))
    if width < height:
        return round(300 * width / height), 300
    return 250, round(250 * height / width)


def render_frames(video: Path, frames: int, image: Path, thumbnail: tuple[int, int]) -> None:
    """Capture the three review frames, keeping repeated positions in short shots."""
    width, height = thumbnail
    gutter = 8
    indices = [0, frames // 2, frames - 1]
    unique = sorted(set(indices))
    lookup = {frame: number for number, frame in enumerate(unique, start=1)}
    selector = "+".join(f"eq(n\\,{frame})" for frame in unique)
    template = f"{video.stem}-frame"
    ffmpeg(
        "-i", video.name, "-vf", f"select={selector}", "-fps_mode", "vfr", "-threads", "1",
        f"{template}-%d.png", cwd=video.parent,
    )
    strip = Image.new("RGB", (width * 3 + 2 * gutter, height), "#111821")
    for index, frame in enumerate(indices):
        with Image.open(video.with_name(f"{template}-{lookup[frame]}.png")) as source:
            scaled = ImageOps.contain(source.convert("RGB"), thumbnail)
            x = index * (width + gutter) + (width - scaled.width) // 2
            y = (height - scaled.height) // 2
            strip.paste(scaled, (x, y))
    strip.save(image, quality=90)
    for number in lookup.values():
        video.with_name(f"{template}-{number}.png").unlink()


def font(size: int) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    for path in FONTS:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def contact_sheet(tiles: list[tuple[Plan, Path]], path: Path, thumbnail: tuple[int, int]) -> None:
    """Lay shots out in reading order with three large frames per shot."""
    thumb_width, thumb_height = thumbnail
    strip_size = thumb_width * 3 + 16, thumb_height
    margin, gap, pad = 24, 16, 12
    card_width, card_height = strip_size[0] + 2 * pad, thumb_height + 54
    columns = max(1, round(math.sqrt(len(tiles) * card_height / card_width)))
    rows = (len(tiles) + columns - 1) // columns
    width = margin * 2 + columns * card_width + (columns - 1) * gap
    header = 68
    height = margin * 2 + rows * card_height + (rows - 1) * gap + header
    sheet = Image.new("RGB", (width, height), "#080c12")
    draw = ImageDraw.Draw(sheet)
    heading, label, subheading, small_label = font(28), font(18), font(16), font(12)
    draw.text((margin, margin), "Blocking guide", font=heading, fill="#e0e9f1")
    draw.text((margin, margin + 35), "Opening / Midpoint / Final frame", font=subheading, fill="#aab9cb")
    for index, (shot, strip) in enumerate(tiles):
        row, col = divmod(index, columns)
        x = margin + col * (card_width + gap)
        y = margin + header + row * (card_height + gap)
        draw.rounded_rectangle((x, y, x + card_width - 1, y + card_height - 1), radius=8, fill="#19222f")
        start, end = shot["start_seconds"], shot["end_seconds"]
        timing = f"{start:.2f} - {end:.2f} s"
        timing_x = x + card_width - pad - draw.textlength(timing, font=label)
        name_size = label if draw.textlength(shot["id"], font=label) <= timing_x - (x + 2 * pad) else small_label
        draw.text((x + pad, y + 12), shot["id"], font=name_size, fill="#e0e9f1")
        draw.text((timing_x, y + 12), timing, font=label, fill="#aab9cb")
        with Image.open(strip) as frames:
            if frames.size != strip_size:
                raise ValueError("cached guide frames have the wrong dimensions")
            sheet.paste(frames, (x + pad, y + 42))
    sheet.save(path, quality=91, optimize=True)


def cut_timing(plan: Plan) -> list[Plan]:
    """Describe half-open frame and second ranges in plan order."""
    start = 0
    cuts = []
    for shot in plan["shots"]:
        end = start + shot["frames"]
        cuts.append({
            "id": shot["id"], "frames": shot["frames"], "start_frame": start, "end_frame": end,
            "start_seconds": start / plan["fps"], "end_seconds": end / plan["fps"],
        })
        start = end
    return cuts


def is_ready(directory: Directory, stem: str) -> bool:
    return all(directory.exists(f"{stem}.{suffix}") for suffix in ("done", "mp4", "jpg"))


def recent_sheet(version: Directory, stem: str) -> bool:
    with version.read(f"{stem}.done") as stream:
        return stream.read(len(SHEET_MARKER) + 1) == SHEET_MARKER


def assemble(clips: list[Path], output: Path) -> None:
    """Join encoded shots in order without another encode."""
    if len(clips) == 1:
        shutil.copyfile(clips[0], output)
        return
    index = output.with_name("shots.txt")
    index.write_text("".join(f"file {clip.name}\n" for clip in clips), encoding="ascii")
    ffmpeg(
        "-f", "concat", "-safe", "1", "-protocol_whitelist", "file", "-i", index.name, "-map", "0:v:0",
        "-c", "copy", "-video_track_timescale", "24000", "-movie_timescale", "24000", "-movflags", "+faststart",
        output.name, cwd=output.parent,
    )


def render(
    cache: Directory, version: Directory, stem: str, plan: Plan, cuts: list[Plan], keys: dict[str, str],
    quality: str, view: str,
) -> tuple[list[str], list[str]]:
    """Render only missing shots and commit the video and sheet together."""
    rendered, reused = [], []
    scenes = {shot["id"]: shot for shot in plan["shots"]}
    thumbnail = thumb_size(plan["aspect_ratio"])
    size = dimensions(plan["aspect_ratio"], quality)
    with TemporaryDirectory(prefix="cutroom-guide-") as scratch:
        directory = Path(scratch)
        clips, tiles = [], []
        for index, cut in enumerate(cuts):
            shot = cut["id"]
            key = keys[shot]
            video, strip = directory / f"shot_{index}.mp4", directory / f"shot_{index}.jpg"
            if cache.exists(f"{key}.mp4"):
                cache.copy_to(f"{key}.mp4", video)
                reused.append(shot)
            else:
                render_clip(scenes[shot], size, quality, view, video)
                cache.install(video, f"{key}.mp4")
                rendered.append(shot)
            cached_strip = f"{key}.{SHEET_FORMAT}.jpg"
            if cache.exists(cached_strip):
                cache.copy_to(cached_strip, strip)
            else:
                render_frames(video, cut["frames"], strip, thumbnail)
                cache.install(strip, cached_strip)
            clips.append(video)
            tiles.append((cut, strip))
        video, sheet = directory / "guide.mp4", directory / "guide.jpg"
        assemble(clips, video)
        contact_sheet(tiles, sheet, thumbnail)
        version.install(video, f"{stem}.mp4")
        version.install(sheet, f"{stem}.jpg")
        version.write(f"{stem}.done", io.BytesIO(SHEET_MARKER))
    return rendered, reused


def status(home: Directory, version: Directory, plan: Plan, args: argparse.Namespace, revision: str) -> Plan:
    """Return artifact paths and cache state for one revision, quality, and selection."""
    quality, view = args.quality, args.view
    cuts = cut_timing(plan)
    selection = [cut for cut in cuts if args.shot is None or cut["id"] == args.shot]
    if not selection:
        raise ValueError(f"shot {args.shot!r} is not in this revision")
    stem = quality
    if view != "guide":
        stem += f".{view}"
    if args.shot is not None:
        stem += f"-{args.shot}"
    ready = is_ready(version, stem)
    rendered: list[str] = []
    reused: list[str] = []
    cached: set[str] = set()
    if args.action == "render" or ENGINE.is_file():
        with ExitStack() as stack:
            try:
                cache = stack.enter_context(home.child(".shots", create=args.action == "render"))
            except FileNotFoundError:
                cache = None
            if cache is not None:
                renderer = renderer_key()
                size = dimensions(plan["aspect_ratio"], quality)
                keys = {shot["id"]: shot_key(shot, size, quality, view, renderer) for shot in plan["shots"]}
                if args.action == "render":
                    if ready and recent_sheet(version, stem):
                        reused = [cut["id"] for cut in selection]
                    else:
                        rendered, reused = render(cache, version, stem, plan, selection, keys, quality, view)
                        ready = True
                cached = {shot for shot, key in keys.items() if cache.exists(f"{key}.mp4")}
    for cut in cuts:
        cut["cached"] = cut["id"] in cached
    base = f"guides/{args.name}/{revision}/{stem}"
    digests = {}
    if ready:
        digests = {"video": version.digest(f"{stem}.mp4"), "sheet": version.digest(f"{stem}.jpg")}
    return {
        "name": args.name, "revision": revision, "current_revision": current_revision(home), "plan": plan,
        "video": f"{base}.mp4" if ready else None, "sheet": f"{base}.jpg" if ready else None,
        "quality": quality, "pass": view, "shot": args.shot, "digests": digests,
        "rendered_shots": rendered, "reused_shots": reused, "shots": cuts,
    }


def run(args: argparse.Namespace) -> Plan:
    """Handle one CLI operation with the project and guide state pinned open."""
    if not ID.fullmatch(args.name):
        raise ValueError("guide name must be a lowercase identifier of up to 32 characters")
    if args.shot is not None and not ID.fullmatch(args.shot):
        raise ValueError("shot ID must be a lowercase identifier of up to 32 characters")
    for value in (args.revision, args.expect if args.expect != "none" else None):
        if value is not None and not REVISION.fullmatch(value):
            raise ValueError("revision must be a 64-character lowercase SHA-256 ID")

    fd = os.open(".", os.O_RDONLY | os.O_DIRECTORY)
    try:
        project = Directory(fd)
        plan = None
        if args.action == "save":
            plan = read_plan(sys.stdin.buffer) if args.plan_file == "-" else project_plan(project, args.plan_file)
        with open_guide(project, args.name, create=args.action == "save") as home:
            current = save(home, plan, args.expect) if plan is not None else current_revision(home)
            if current is None:
                raise ValueError(f"guide {args.name!r} has no saved revision")
            revision = args.revision or current
            if args.action == "render" and revision != current:
                raise ValueError(f"stale guide revision, current is {current}")
            try:
                with home.child(revision) as version:
                    return status(home, version, saved_plan(version, revision), args, revision)
            except FileNotFoundError as exc:
                raise ValueError(f"guide {args.name!r} has no complete revision {revision}") from exc
    finally:
        os.close(fd)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.set_defaults(expect=None, revision=None, shot=None, quality="draft", view="guide")
    subcommands = parser.add_subparsers(dest="action", required=True)
    saving = subcommands.add_parser("save", help="validate and save the plan as a revision")
    saving.add_argument("name")
    saving.add_argument("--plan-file", required=True, help="project-relative JSON plan, or '-' for stdin")
    saving.add_argument("--expect", help="current revision ID, or 'none' to create a new guide")
    for action, help_text in (
        ("review", "inspect a saved revision and its preview"),
        ("render", "render the current revision"),
    ):
        command = subcommands.add_parser(action, help=help_text)
        command.add_argument("name")
        command.add_argument("--revision", required=action == "render")
        command.add_argument("--shot")
        command.add_argument("--quality", choices=SHORT_SIDE, default="draft")
        command.add_argument("--pass", dest="view", choices=PASSES, default="guide")
    try:
        result = run(parser.parse_args())
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        print(f"cutroom guide: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, separators=(",", ":"), ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
