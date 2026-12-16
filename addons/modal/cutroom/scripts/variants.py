# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Build independently named ad openings on one shared body.

    cutroom variants check RUN [--no-audio]
    cutroom variants build RUN [--only ID [ID ...]] [--no-audio]

RUN contains variants.json. Asset paths are relative to the project folder.
The manifest fixes the reference versions, hook order, output geometry, and
exact source frames for each clip. Supply edited takes with a mixed audio
track for exports with sound. Set format.audio to false or use --no-audio
for exports without an audio stream. The builder caches each piece,
stream-copies picture into every export, and verifies that the body's picture
packets are identical in each export.

Writes RUN/out/<id>.mp4 with a matching JSON export receipt. The command
returns one JSON report in manifest order.
"""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
import re
from dataclasses import dataclass, replace
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import AbstractSet, Any

from common import load_json, run, save_json, tool

SCHEMA_VERSION = 1
RENDER_VERSION = 1
SAMPLE_RATE = 48000
LOCAL_VIDEO = ("-protocol_whitelist", "file", "-format_whitelist", "mov,matroska")


@dataclass(frozen=True)
class Segment:
    """An exact frame range in a named source asset."""

    asset: str
    path: Path
    start: int
    frames: int


@dataclass(frozen=True)
class Hook:
    """The stable identity and human-readable test variable of one opening."""

    id: str
    label: str
    segment: Segment


@dataclass(frozen=True)
class Plan:
    """The parsed brief and the common delivery settings for a family of cuts."""

    campaign: str
    namespace: Path
    width: int
    height: int
    fps: Fraction
    audio: bool
    references: dict[str, Any]
    assets: dict[str, dict[str, Any]]
    body: Segment
    hooks: list[Hook]

    def samples(self, frames: int) -> int:
        return round(frames * SAMPLE_RATE / self.fps)


def fields(
    value: Any, name: str, required: set[str], optional: AbstractSet[str] = frozenset()
) -> dict:
    """Read an object and surface misspelled or missing manifest fields."""
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be an object")
    missing = sorted(required - value.keys())
    if missing:
        raise ValueError(f"{name} missing {', '.join(missing)}")
    unknown = sorted(value.keys() - required - optional)
    if unknown:
        raise ValueError(f"{name} has unknown fields {', '.join(unknown)}")
    return value


def string(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be nonempty text")
    return value


def identifier(value: Any, name: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(
        r"[a-z0-9][a-z0-9_-]{0,63}", value
    ):
        raise ValueError(
            f"{name} must be a lowercase identifier of up to 64 characters"
        )
    return value


def integer(value: Any, name: str, minimum: int, maximum: int) -> int:
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f"{name} must be an integer from {minimum} to {maximum}")
    return value


def project_path(root: Path, value: Any, name: str) -> Path:
    """Resolve a project-relative path within the project, including symlink targets."""
    raw = string(value, name)
    path = Path(raw)
    if path.is_absolute() or ".." in path.parts or "\x00" in raw:
        raise ValueError(f"{name} must be a project-relative path without '..'")
    resolved = (root / path).resolve()
    if not resolved.is_relative_to(root):
        raise ValueError(f"{name} must stay inside the project")
    return resolved


def internal_path(path: Path) -> Path:
    """Keep generated files in their own directory, refusing existing symlinks."""
    if path.is_symlink():
        raise ValueError(f"generated path is a symlink: {path.relative_to(Path.cwd())}")
    return path


def read_plan(root: Path, namespace: Path) -> Plan:
    """Resolve versioned reference records and independent openings from the manifest."""
    data = fields(
        load_json(project_path(root, str(namespace / "variants.json"), "manifest")),
        "manifest",
        {
            "schema_version",
            "campaign",
            "format",
            "product",
            "presenter",
            "voice",
            "claims",
            "assets",
            "body",
            "hooks",
        },
    )
    integer(data["schema_version"], "schema_version", SCHEMA_VERSION, SCHEMA_VERSION)
    campaign = identifier(data["campaign"], "campaign")
    layout = fields(data["format"], "format", {"width", "height", "fps"}, {"audio"})
    width = integer(layout["width"], "format.width", 2, 8192)
    height = integer(layout["height"], "format.height", 2, 8192)
    if width % 2 or height % 2:
        raise ValueError("format width and height must be even")
    raw_fps = layout["fps"]
    if type(raw_fps) is int:
        raw_fps = str(raw_fps)
    if not isinstance(raw_fps, str) or not re.fullmatch(
        r"[1-9]\d{0,5}(/[1-9]\d{0,4})?", raw_fps
    ):
        raise ValueError(
            "format.fps must be an integer or a ratio such as '30000/1001'"
        )
    fps = Fraction(raw_fps)
    if not 1 <= fps <= 120:
        raise ValueError("format.fps must be from 1 through 120")
    audio = layout.get("audio", True)
    if type(audio) is not bool:
        raise ValueError("format.audio must be true or false")
    assets = data["assets"]
    if not isinstance(assets, dict):
        raise ValueError("assets must be an object keyed by asset ID")
    assets = {
        identifier(key, "asset ID"): fields(
            value, f"assets.{key}", {"path", "version"}, {"tag"}
        )
        for key, value in assets.items()
    }
    paths = {}
    for key, asset in assets.items():
        paths[key] = project_path(root, asset["path"], f"assets.{key}.path")
        if paths[key].is_relative_to(root / namespace / "out"):
            raise ValueError(
                f"assets.{key}.path must be outside the generated output folder"
            )
        string(asset["version"], f"assets.{key}.version")
        if "tag" in asset:
            string(asset["tag"], f"assets.{key}.tag")

    references = {}
    for kind in ("product", "presenter", "voice"):
        record = fields(data[kind], kind, {"id", "version", "source", "assets"})
        check_record(record, kind)
        if not isinstance(record["assets"], list):
            raise ValueError(f"{kind}.assets must be an array of asset IDs")
        for asset in record["assets"]:
            asset_id(asset, kind, assets)
        references[kind] = record
    claims = data["claims"]
    if not isinstance(claims, list):
        raise ValueError("claims must be an array")
    claim_ids = set()
    for value in claims:
        claim = fields(value, "claim", {"id", "version", "source", "text"})
        check_record(claim, "claim")
        string(claim["text"], "claim.text")
        if claim["id"] in claim_ids:
            raise ValueError(f"duplicate claim ID {claim['id']}")
        claim_ids.add(claim["id"])
    references["claims"] = claims

    body = read_segment(data["body"], "body", paths)
    raw_hooks = data["hooks"]
    if not isinstance(raw_hooks, list) or not raw_hooks:
        raise ValueError("hooks must be a nonempty array")
    hooks = []
    hook_ids = set()
    for value in raw_hooks:
        hook = fields(
            value, "hook", {"id", "label", "asset", "frames"}, {"start_frame"}
        )
        name = identifier(hook["id"], "hook ID")
        if name in hook_ids:
            raise ValueError(f"duplicate hook ID {name}")
        hook_ids.add(name)
        label = string(hook["label"], f"{name}.label")
        segment = {
            key: value for key, value in hook.items() if key not in {"id", "label"}
        }
        hooks.append(Hook(name, label, read_segment(segment, name, paths)))
    return Plan(
        campaign, namespace, width, height, fps, audio, references, assets, body, hooks
    )


def check_record(record: dict, name: str) -> None:
    identifier(record["id"], f"{name}.id")
    string(record["version"], f"{name}.version")
    string(record["source"], f"{name}.source")


def asset_id(value: Any, name: str, assets: dict) -> str:
    value = identifier(value, f"{name} asset ID")
    if value not in assets:
        raise ValueError(f"{name} references unknown asset {value}")
    return value


def read_segment(value: Any, name: str, assets: dict[str, Path]) -> Segment:
    """Resolve a named asset and its half-open source range."""
    data = fields(value, name, {"asset", "frames"}, {"start_frame"})
    key = asset_id(data["asset"], name, assets)
    start = integer(data.get("start_frame", 0), f"{name}.start_frame", 0, 2**31 - 1)
    frames = integer(data["frames"], f"{name}.frames", 1, 2**31 - 1)
    return Segment(key, assets[key], start, frames)


def media_result(program: str, args: list, path: Path) -> str:
    """Return media-tool output, identifying the asset in command failures."""
    result = run([tool(program), "-v", "error", *args], capture=True, check=False)
    if result.returncode:
        raise ValueError(
            f"{path.name}: {program} failed\n{result.stderr.strip()[-1500:]}"
        )
    return result.stdout


def media_info(path: Path, *, audio_required: bool = True) -> tuple[dict, dict | None]:
    """Read stream lengths, frame rate, display geometry, and audio layout."""
    data = json.loads(
        media_result(
            "ffprobe",
            [
                *LOCAL_VIDEO,
                "-show_streams",
                "-show_data_hash",
                "sha256",
                "-of",
                "json",
                path,
            ],
            path,
        )
    )
    videos = [
        s
        for s in data["streams"]
        if s["codec_type"] == "video"
        and not s.get("disposition", {}).get("attached_pic")
    ]
    audio = [s for s in data["streams"] if s["codec_type"] == "audio"]
    if audio_required and (len(videos) != 1 or len(audio) != 1):
        raise ValueError(f"{path.name} needs one picture and one mixed audio track")
    if len(videos) != 1:
        raise ValueError(f"{path.name} needs one picture track")
    return videos[0], audio[0] if audio else None


def stream_duration(stream: dict) -> Fraction | None:
    """Read the exact clock duration when the container declares it."""
    if "duration_ts" in stream and "time_base" in stream:
        return int(stream["duration_ts"]) * Fraction(stream["time_base"])
    duration = stream.get("duration")
    return None if duration in (None, "N/A") else Fraction(duration)


def check_geometry(plan: Plan, stream: dict, path: Path) -> None:
    """Require the exact geometry and frame rate before reusing a piece."""
    if (stream.get("width"), stream.get("height")) != (plan.width, plan.height):
        raise ValueError(f"{path.name} needs geometry {plan.width}x{plan.height}")
    if stream.get("sample_aspect_ratio") not in (None, "N/A", "1:1"):
        raise ValueError(f"{path.name} needs square pixels")
    for side_data in stream.get("side_data_list", []):
        if side_data.get("rotation", 0):
            raise ValueError(f"{path.name} needs its rotation applied before assembly")
    for key in ("r_frame_rate", "avg_frame_rate"):
        rate = stream.get(key, "0/0")
        if rate != "0/0" and Fraction(rate) == plan.fps:
            continue
        raise ValueError(f"{path.name} needs a constant {plan.fps} fps")


def check_source(
    plan: Plan, segment: Segment, streams: tuple[dict, dict | None]
) -> None:
    """Check the requested source interval against the available picture and sound."""
    video, audio = streams
    check_geometry(plan, video, segment.path)
    checked = [video]
    if plan.audio and audio is not None:
        start_skew = abs(
            Fraction(video.get("start_time", "0"))
            - Fraction(audio.get("start_time", "0"))
        )
        if start_skew > Fraction(1, 1000):
            raise ValueError(
                f"{segment.path.name} needs aligned picture and audio starts"
            )
        checked.append(audio)
    end_frame = segment.start + segment.frames
    video_frames = video.get("nb_frames")
    if video_frames not in (None, "N/A") and int(video_frames) < end_frame:
        raise ValueError(
            f"{segment.path.name} runs out of picture before frame {end_frame}"
        )
    for stream in checked:
        duration = stream_duration(stream)
        if (
            duration is not None
            and duration + Fraction(1, SAMPLE_RATE) < end_frame / plan.fps
        ):
            raise ValueError(
                f"{segment.path.name} runs out of {stream['codec_type']} before frame {end_frame}"
            )


def file_hash(path: Path) -> str:
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def cache_key(values: list) -> str:
    return hashlib.sha256(json.dumps([RENDER_VERSION, *values]).encode()).hexdigest()


def cached(path: Path, key: str) -> str | None:
    """Reuse an artifact only while its dependency key and content digest agree."""
    marker = internal_path(path.with_suffix(".json"))
    if path.is_file() and marker.is_file():
        try:
            previous = load_json(marker)
        except ValueError:
            return None
        if isinstance(previous, dict) and previous.get("key") == key:
            digest = file_hash(path)
            if previous.get("sha256") == digest:
                return digest
    return None


def publish(path: Path, staged: Path, key: str, receipt: dict | None = None) -> str:
    """Publish completed media and its digest using same-filesystem renames."""
    digest = file_hash(staged)
    marker = internal_path(path.with_suffix(".json"))
    staged_marker = staged.with_suffix(".json")
    save_json(staged_marker, {**(receipt or {}), "key": key, "sha256": digest})
    staged.replace(path)
    staged_marker.replace(marker)
    return digest


def check_render(
    plan: Plan, path: Path, frames: int, samples: int, codec: str | None
) -> dict:
    """Verify the frame count and audio duration before publishing any artifact."""
    video, audio = media_info(path, audio_required=codec is not None)
    check_geometry(plan, video, path)
    if (
        int(video.get("nb_frames", 0)) != frames
        or stream_duration(video) != frames / plan.fps
    ):
        raise ValueError(f"{path.name} needs exactly {frames} video frames")
    if codec is None:
        if audio is not None:
            raise ValueError(f"{path.name} should have no audio stream")
        return video
    if audio is None:
        raise ValueError(f"{path.name} needs a mixed audio track")
    duration = stream_duration(audio)
    tolerance = 1 if codec == "pcm_s16le" else 1024
    if (
        audio.get("codec_name") != codec
        or int(audio.get("sample_rate", 0)) != SAMPLE_RATE
        or audio.get("channels") != 2
        or duration is None
        or abs(duration * SAMPLE_RATE - samples) > tolerance
    ):
        raise ValueError(f"{path.name} needs {samples} samples of 48 kHz stereo audio")
    return video


def piece(
    plan: Plan, segment: Segment, source_hash: str, cache: Path
) -> tuple[Path, str, bool]:
    """Encode a standalone closed GOP with optional frame-synchronous PCM."""
    key = cache_key(
        [
            source_hash,
            plan.width,
            plan.height,
            str(plan.fps),
            segment.start,
            segment.frames,
            *([] if plan.audio else ["no-audio"]),
        ]
    )
    path = internal_path(cache / f"{key}.mov")
    digest = cached(path, key)
    if digest:
        return path, digest, True
    start = segment.start
    samples = plan.samples(segment.frames)
    graph = (
        f"[0:V]trim=start_frame={start}:end_frame={start + segment.frames},"
        f"setpts=N/({plan.fps}*TB),setsar=1,format=yuv420p[v]"
    )
    audio_options = ["-an"]
    if plan.audio:
        start_sample = plan.samples(start)
        graph += (
            f";[0:a]aresample={SAMPLE_RATE},atrim=start_sample={start_sample}:"
            f"end_sample={start_sample + samples},asetpts=N/SR/TB[a]"
        )
        audio_options = ["-map", "[a]", "-c:a", "pcm_s16le", "-ac", "2"]
    with TemporaryDirectory(dir=cache) as directory:
        staged = Path(directory) / "piece.mov"
        media_result(
            "ffmpeg",
            [
                "-nostdin",
                "-xerror",
                *LOCAL_VIDEO,
                "-noautorotate",
                "-i",
                segment.path,
                "-filter_complex_threads",
                "1",
                "-filter_complex",
                graph,
                "-map",
                "[v]",
                "-r",
                str(plan.fps),
                "-c:v",
                "libx264",
                "-preset",
                "fast",
                "-crf",
                "18",
                "-bf",
                "0",
                "-g",
                str(max(1, round(2 * plan.fps))),
                "-video_track_timescale",
                str(plan.fps.numerator),
                *audio_options,
                "-map_metadata",
                "-1",
                staged,
            ],
            segment.path,
        )
        check_render(
            plan, staged, segment.frames, samples, "pcm_s16le" if plan.audio else None
        )
        if file_hash(segment.path) != source_hash:
            raise ValueError(
                f"{segment.path.name} changed during rendering. Retry the build."
            )
        digest = publish(path, staged, key)
    return path, digest, False


def picture_packets(path: Path) -> list[str]:
    """Hash compressed picture packets so the shared body can be verified in every export."""
    data = json.loads(
        media_result(
            "ffprobe",
            [
                *LOCAL_VIDEO,
                "-select_streams",
                "v:0",
                "-show_packets",
                "-show_data_hash",
                "sha256",
                "-show_entries",
                "packet=data_hash",
                "-of",
                "json",
                path,
            ],
            path,
        )
    )
    return [packet["data_hash"] for packet in data["packets"]]


def assemble(
    plan: Plan,
    hook: Hook,
    first: Path,
    body: Path,
    path: Path,
    body_packets: list[str],
    body_config: str,
    receipt: dict,
    key: str,
) -> tuple[str, bool]:
    """Join the two video streams untouched and encode their joined PCM when requested."""
    digest = cached(path, key)
    if digest:
        marker = path.with_suffix(".json")
        document = {**receipt, "key": key, "sha256": digest}
        if load_json(marker) != document:
            with TemporaryDirectory(dir=path.parent) as directory:
                staged = Path(directory) / "receipt.json"
                save_json(staged, document)
                staged.replace(marker)
        return digest, True
    opening_video, _ = media_info(first, audio_required=plan.audio)
    if opening_video["extradata_hash"] != body_config:
        raise ValueError(
            f"{hook.id} needs the same video color and mastering settings as the body"
        )
    frames = hook.segment.frames
    samples = plan.samples(frames) + plan.samples(plan.body.frames)
    with TemporaryDirectory(dir=path.parent) as directory:
        work = Path(directory)
        os.link(first, work / "hook.mov")
        os.link(body, work / "body.mov")
        listing = work / "pieces.txt"
        seconds = frames / plan.fps
        listing.write_text(
            f"ffconcat version 1.0\nfile hook.mov\nduration {float(seconds):.9f}\nfile body.mov\n",
            encoding="utf-8",
        )
        staged = work / "export.mp4"
        audio_inputs = []
        audio_options = ["-an"]
        if plan.audio:
            audio_inputs = [
                *LOCAL_VIDEO,
                "-i",
                work / "hook.mov",
                *LOCAL_VIDEO,
                "-i",
                work / "body.mov",
                "-filter_complex",
                "[1:a][2:a]concat=n=2:v=0:a=1[a]",
            ]
            audio_options = ["-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
        media_result(
            "ffmpeg",
            [
                "-nostdin",
                "-f",
                "concat",
                "-protocol_whitelist",
                "file",
                "-safe",
                "1",
                "-auto_convert",
                "0",
                "-i",
                listing,
                *audio_inputs,
                "-map",
                "0:v:0",
                "-c:v",
                "copy",
                "-video_track_timescale",
                str(plan.fps.numerator),
                *audio_options,
                "-movflags",
                "+faststart",
                staged,
            ],
            path,
        )
        video = check_render(
            plan,
            staged,
            frames + plan.body.frames,
            samples,
            "aac" if plan.audio else None,
        )
        if (
            video["extradata_hash"] != body_config
            or picture_packets(staged)[frames:] != body_packets
        ):
            raise ValueError(
                f"{path.name} failed to preserve the shared body's picture packets"
            )
        digest = publish(path, staged, key, receipt)
    return digest, False


def report(plan: Plan, hooks: list[Hook]) -> dict:
    """Report IDs and clip timing in manifest order for delivery and experiment tracking."""
    return {
        "schema_version": SCHEMA_VERSION,
        "campaign": plan.campaign,
        "format": {
            "width": plan.width,
            "height": plan.height,
            "fps": str(plan.fps),
            "audio": plan.audio,
        },
        "references": plan.references,
        "assets": plan.assets,
        "body": {
            "asset": plan.body.asset,
            "frames": plan.body.frames,
            "start_frame": plan.body.start,
        },
        "variants": [
            {
                "id": hook.id,
                "label": hook.label,
                "asset": hook.segment.asset,
                "start_frame": hook.segment.start,
                "hook_frames": hook.segment.frames,
                "frames": hook.segment.frames + plan.body.frames,
                "seconds": round(
                    float((hook.segment.frames + plan.body.frames) / plan.fps), 6
                ),
            }
            for hook in hooks
        ],
    }


def build(plan: Plan, hooks: list[Hook], result: dict) -> None:
    """Serialize builds of one run and publish each independently resumable export."""
    out = internal_path(Path.cwd() / plan.namespace / "out")
    out.mkdir(exist_ok=True)
    descriptor = os.open(out, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        destinations = [internal_path(out / f"{hook.id}.mp4") for hook in hooks]
        for path in destinations:
            internal_path(path.with_suffix(".json"))
        cache = internal_path(out / ".pieces")
        cache.mkdir(exist_ok=True)
        paths = {
            segment.path for segment in (plan.body, *(hook.segment for hook in hooks))
        }
        hashes = {path: file_hash(path) for path in paths}
        body, body_digest, reused = piece(
            plan, plan.body, hashes[plan.body.path], cache
        )
        body_packets = picture_packets(body)
        body_video, _ = media_info(body, audio_required=plan.audio)
        body_source = {
            **result["body"],
            "sha256": hashes[plan.body.path],
            "piece_sha256": body_digest,
        }
        result["body"].update({**body_source, "reused": reused})
        for hook, row, path in zip(hooks, result["variants"], destinations):
            opening, opening_digest, reused = piece(
                plan, hook.segment, hashes[hook.segment.path], cache
            )
            asset_ids = {plan.body.asset, hook.segment.asset}
            for kind in ("product", "presenter", "voice"):
                asset_ids.update(plan.references[kind]["assets"])
            receipt = {
                "campaign": plan.campaign,
                "schema_version": SCHEMA_VERSION,
                **row,
                "out": str(path.relative_to(Path.cwd())),
                "format": result["format"],
                "references": plan.references,
                "assets": {
                    key: asset for key, asset in plan.assets.items() if key in asset_ids
                },
                "source_sha256": hashes[hook.segment.path],
                "body": body_source,
                "body_verified": True,
            }
            sha256, kept = assemble(
                plan,
                hook,
                opening,
                body,
                path,
                body_packets,
                body_video["extradata_hash"],
                receipt,
                cache_key([opening_digest, body_digest]),
            )
            row.update(
                {
                    "out": receipt["out"],
                    "receipt": str(path.with_suffix(".json").relative_to(Path.cwd())),
                    "source_sha256": receipt["source_sha256"],
                    "sha256": sha256,
                    "hook_reused": reused,
                    "reused": kept,
                    "body_verified": True,
                }
            )
    finally:
        os.close(descriptor)


def execute(
    verb: str, namespace: str, only: list[str] | None, no_audio: bool = False
) -> dict:
    """Validate first, then build only the requested variants in manifest order."""
    root = Path.cwd()
    location = project_path(root, namespace, "RUN").relative_to(root)
    plan = read_plan(root, location)
    if no_audio:
        plan = replace(plan, audio=False)
    if only:
        unknown = sorted(set(only) - {hook.id for hook in plan.hooks})
        if unknown:
            raise ValueError(f"unknown hook IDs: {', '.join(unknown)}")
    hooks = [hook for hook in plan.hooks if not only or hook.id in only]
    if verb == "check":
        for key, asset in plan.assets.items():
            if not project_path(root, asset["path"], f"assets.{key}.path").is_file():
                raise ValueError(f"missing asset {key}: {asset['path']}")
    probes: dict[Path, tuple[dict, dict | None]] = {}
    for segment in (plan.body, *(hook.segment for hook in hooks)):
        if segment.path not in probes:
            if not segment.path.is_file():
                raise ValueError(
                    f"missing asset {segment.asset}: {segment.path.relative_to(root)}"
                )
            probes[segment.path] = media_info(segment.path, audio_required=plan.audio)
        check_source(plan, segment, probes[segment.path])
    result = report(plan, hooks)
    if verb == "build":
        build(plan, hooks, result)
    return result


def main() -> None:
    """Print one machine-readable report or one actionable failure."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="verb", required=True)
    check = commands.add_parser("check")
    render = commands.add_parser("build")
    for command in (check, render):
        command.add_argument("run")
        command.add_argument(
            "--no-audio", action="store_true", help="omit the audio stream"
        )
    render.add_argument("--only", nargs="+", metavar="ID")
    args = parser.parse_args()
    try:
        print(
            json.dumps(
                execute(args.verb, args.run, getattr(args, "only", None), args.no_audio)
            )
        )
    except (OSError, ValueError, RuntimeError) as error:
        parser.exit(1, f"variants: {error}\n")


if __name__ == "__main__":
    main()
