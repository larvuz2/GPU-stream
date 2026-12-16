# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Inspect a cut's delivery, picture, sound, dialogue, and attention cues offline.

    cutroom inspect VIDEO [--out REPORT.json] [--frames DIR]
        [--size WIDTHxHEIGHT] [--aspect W:H] [--fps F] [--duration SEC]
        [--audio any|required|absent] [--captions any|required|absent] [--lufs LOW:HIGH]
        [--reject-black] [--freeze-seconds SEC] [--max-silence SEC]
        [--start-frame IMAGE] [--end-frame IMAGE]
        [--transcript WORDS.json] [--script SCRIPT.txt] [--dialogue-range START:END]
        [--attention CUES.json]

Prints JSON with pass, fail, or unverified checks and timecoded evidence.
Seconds are on the media timeline. Set --frames to save opening, closing,
and targeted review frames. Audio and picture scans cover their primary
streams. The script compares supplied material locally and spends nothing.
Exit 1 means a check failed and exit 2 means the arguments are invalid.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import unicodedata
from bisect import bisect_left, bisect_right
from difflib import SequenceMatcher
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp
from typing import Any

from check import fps_of, integrated_lufs, parse_fps, parse_range, parse_size
from common import first_video, load_json, save_json, tool

PROBE_FIELDS = (
    "format=format_name,start_time,duration:"
    "stream=index,codec_type,codec_name,width,height,sample_aspect_ratio,"
    "avg_frame_rate,r_frame_rate,pix_fmt,color_space,color_transfer,color_primaries,"
    "color_range,duration,start_time,channels,sample_rate:"
    "stream_disposition=attached_pic:stream_side_data=rotation:stream_tags=language"
)
NUMBER = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"
CUES = ("proposition", "proof", "product", "cta", "readability")
REEXPORT = "Re-export this cut at the requested delivery settings."
WORDS = re.compile(r"[-+−]?\d+(?:[.,]\d+)*%?|[^\W_]+(?:['’][^\W_]+)*|[$€£¥]", re.UNICODE)


def number(value: Any) -> float | None:
    """Read a finite FFprobe or evidence number."""
    if isinstance(value, bool):
        return None
    try:
        parsed = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return parsed if math.isfinite(parsed) else None


def capture(executable: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [tool(executable), *args], capture_output=True, text=True, errors="replace", check=False
    )


def ffmpeg(media: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """Decode only from the local path and surface the first decoding error."""
    return capture(
        "ffmpeg", "-hide_banner", "-nostdin", "-nostats", "-xerror",
        "-filter_threads", "1", "-protocol_whitelist", "file,pipe",
        "-i", str(media), *args,
    )


def failure(done: subprocess.CompletedProcess[str]) -> str:
    return next(
        (line.strip() for line in reversed(done.stderr.splitlines()) if line.strip()),
        f"Tool exited with status {done.returncode}.",
    )


def interval(start: float, end: float) -> dict[str, float]:
    return {"start": round(start, 4), "end": round(end, 4)}


def check(name: str, state: str, detail: str, *, repair: str | None = None,
          evidence: Any = None) -> dict[str, Any]:
    """Build a finding with the smallest next repair when one is available."""
    result = {"check": name, "status": state, "detail": detail}
    if repair:
        result["repair"] = repair
    if evidence is not None:
        result["evidence"] = evidence
    return result


def expect(name: str, actual: Any, target: Any, matches: bool = False) -> dict[str, Any]:
    """Evaluate explicit delivery constraints and report unspecified expectations."""
    detail = f"Measured {actual}. Expected {target}." if target is not None else f"Measured {actual}."
    state = "unverified" if target is None or actual is None else "pass" if matches else "fail"
    return check(name, state, detail, repair=REEXPORT if state == "fail" else None,
                 evidence={"actual": actual, "expected": target})


def rotation_of(video: dict[str, Any]) -> int:
    return next(
        (item["rotation"] for item in video.get("side_data_list", []) if "rotation" in item), 0
    )


def video_specs(video: dict[str, Any]) -> tuple[tuple[int, int] | None, float | None, float | None]:
    """Measure display geometry using sample aspect ratio and rotation, and use average FPS."""
    raw = (video.get("width"), video.get("height"))
    size = None if None in raw else raw
    if size:
        sar = fps_of(video.get("sample_aspect_ratio", "").replace(":", "/")) or 1
        aspect = size[0] * sar / size[1]
        if rotation_of(video) % 180 == 90:
            size = size[::-1]
            aspect = 1 / aspect
    else:
        aspect = None
    fps = fps_of(video.get("avg_frame_rate", "0/1")) or None
    return size, aspect, fps


def intervals(log: str, pattern: str, end: float, minimum: float) -> list[dict[str, float]]:
    """Pair FFmpeg interval markers and close open-ended holds at the decoded stream's end."""
    found = []
    start = None
    for name, raw in re.findall(pattern, log):
        at = float(raw)
        if name == "start":
            start = at
        elif start is not None:
            if at - start + 0.0001 >= minimum:
                found.append(interval(start, at))
            start = None
    if start is not None and end - start + 0.0001 >= minimum:
        found.append(interval(start, end))
    return found


def video_scan(media: Path, video: dict[str, Any], freeze_limit: float | None,
               reject_black: bool) -> tuple[list[float], dict[str, Any], list[dict[str, Any]]]:
    """Decode the complete primary video and find exact frame indices and quality events."""
    freeze = freeze_limit or 0.75
    graph = (
        "blackdetect=d=0:pix_th=0.1:pic_th=0.98,"
        "metadata=mode=print:key=lavfi.black_start,metadata=mode=print:key=lavfi.black_end,"
        f"scale=160:90,freezedetect=n=-55dB:d={freeze:g},scdet=threshold=12,showinfo=checksum=0"
    )
    done = ffmpeg(media, "-map", f"0:{video['index']}", "-vf", graph, "-f", "null", "-")
    frames = [float(at) for at in re.findall(rf"\bn:\s*\d+\s+pts:\s*\S+\s+pts_time:({NUMBER})", done.stderr)]
    frames = frames if not done.returncode else []
    if not frames:
        detail = failure(done) if done.returncode else "No frames decoded."
        return [], {}, [check("video_decode", "fail", detail, repair="Re-export the picture from a decodable source.")]
    step = 1 / (fps_of(video.get("avg_frame_rate", "0/1")) or 25)
    end = frames[-1] + step
    duration = number(video.get("duration"))
    if duration is not None and frames[-1] < frames[0] + duration:
        end = frames[0] + duration
    held = intervals(done.stderr, rf"\bfreeze_(start|end):\s*({NUMBER})", end, freeze)
    black = intervals(done.stderr, rf"\blavfi\.black_(start|end)=({NUMBER})", end, 0.15)
    cuts = [round(float(at), 4) for at in re.findall(rf"\blavfi\.scd\.time:\s*({NUMBER})", done.stderr)]
    measurements = {"frame_count": len(frames), "first_frame": frames[0],
                    "last_frame": frames[-1], "scene_changes": cuts, "black": black, "freezes": held}
    results = [
        check("video_decode", "pass", f"Decoded {len(frames)} frames.", evidence=interval(frames[0], frames[-1])),
        check("black", ("fail" if reject_black else "unverified") if black else "pass",
              "Near-black intervals of at least 0.15 seconds.",
              evidence=black, repair="Review these ranges and trim accidental black or repair their source." if black else None),
        check("freeze", ("fail" if freeze_limit else "unverified") if held else "pass",
              f"Near-static picture for at least {freeze:g} seconds.",
              evidence=held, repair="Review the flagged hold and trim or replace only that shot if it should move." if held else None),
    ]
    return frames, measurements, results


def audio_scan(media: Path, audio: dict[str, Any], end: float | None,
               expected: tuple[float, float] | None,
               max_silence: float | None) -> tuple[dict[str, Any], list[dict[str, Any]], bool]:
    """Read signal levels, true peak, and silence on the primary audio stream."""
    done = ffmpeg(
        media, "-map", f"0:{audio['index']}",
        "-af", f"silencedetect=noise=-50dB:d={min(0.3, max_silence or 0.3):g},ebur128=peak=true",
        "-f", "null", "-",
    )
    if done.returncode:
        return {}, [check("audio_decode", "fail", failure(done), repair="Re-export or replace the damaged audio track.")], False
    log = done.stderr
    loudness = integrated_lufs(log)
    peaks = re.findall(rf"\bPeak:\s*({NUMBER})\s+dBFS", log)
    peak = float(peaks[-1]) if peaks else None
    quiet = intervals(log, rf"\bsilence_(start|end):\s*({NUMBER})", end or 0, min(0.3, max_silence or 0.3))
    if end is not None:
        quiet = [interval(item["start"], min(item["end"], end)) for item in quiet if item["start"] < end]
    audible = peak is not None and peak > -50
    findings = [
        check("audio_decode", "pass", "Decoded the primary audio stream."),
        check("audio_signal", "pass" if audible else "unverified", "Primary audio true peak measured against -50 dBFS.",
              evidence={"true_peak_dbfs": peak, "quiet_ranges": quiet},
              repair="Restore the intended sound or remove an empty audio track." if not audible else None),
        expect("loudness", loudness, expected, loudness is not None and expected is not None and expected[0] <= loudness <= expected[1]),
    ]
    if peak is not None:
        over = [interval(max(0, float(at) - 0.1), float(at))
                for at, level in re.findall(rf"\bt:\s*({NUMBER})[^\n]*?\bFTPK:\s*({NUMBER})\s*dBFS", log)
                if float(level) >= 0 and float(at) >= 0]
        findings.append(check(
            "true_peak", "fail" if peak >= 0 else "pass", f"{peak:g} dBFS true peak.",
            evidence=over,
            repair="Lower and limit the mix, then remeasure true peak." if peak >= 0 else None,
        ))
    if max_silence is not None:
        long_quiet = [item for item in quiet if item["end"] - item["start"] >= max_silence - 0.0001]
        findings.append(check(
            "silence", "fail" if long_quiet else "pass", f"Quiet intervals of at least {max_silence:g} seconds.",
            evidence=long_quiet,
            repair="Repair the audio only in the flagged intervals." if long_quiet else None,
        ))
    return {"integrated_lufs": loudness, "true_peak_dbfs": peak, "quiet_ranges": quiet}, findings, audible


def tokens(text: str) -> list[str]:
    """Fold case and typography while retaining numbers, percentages, and currency."""
    normalized = unicodedata.normalize("NFC", text).casefold().replace("’", "'").replace("−", "-")
    return WORDS.findall(normalized)


def timed_words(path: Path, length: float | None) -> tuple[list[str], list[tuple[float, float]]]:
    """Read Cut Room word timings and reject out-of-order or out-of-media evidence."""
    raw = load_json(path)
    if not isinstance(raw, list):
        raise ValueError("Transcript must be a JSON array from cutroom words.")
    words: list[str] = []
    times: list[tuple[float, float]] = []
    last = 0.0
    for item in raw:
        if not isinstance(item, dict) or not isinstance(item.get("w"), str):
            raise ValueError("Transcript words need w, s, and e.")
        start, stop = number(item.get("s")), number(item.get("e"))
        if start is None or stop is None or start < last or stop < start or (length is not None and stop > length + 0.05):
            raise ValueError("Transcript word times must run in order inside the video.")
        split = tokens(item["w"])
        words.extend(split)
        times.extend([(start, stop)] * len(split))
        last = start
    return words, times


def compare_script(script: str, words: list[str], times: list[tuple[float, float]],
                   dialogue_range: tuple[float, float] | None) -> dict[str, Any]:
    """Locate each written/heard difference against the supplied word evidence."""
    expected = tokens(script)
    window = dialogue_range or (0.0, times[-1][1])
    findings = []
    for change, i, j, a, b in SequenceMatcher(a=expected, b=words, autojunk=False).get_opcodes():
        if change == "equal":
            continue
        if a == b:
            start = times[a - 1][1] if a else window[0]
            stop = max(start, times[a][0]) if a < len(times) else window[1]
        else:
            start, stop = times[a][0], max(end for _, end in times[a:b])
        findings.append({**interval(start, stop), "change": change, "expected": expected[i:j], "heard": words[a:b]})
    return check(
        "script", "fail" if findings else "pass",
        "Compared the written script with the supplied transcript. Confirm ASR differences by listening.",
        evidence=findings,
        repair="Correct the flagged line and resync it if needed. Preserve the surrounding audio and picture." if findings else None,
    )


def cue_spec(path: Path | None, length: float | None) -> dict[str, dict[str, Any]]:
    """Validate timed review observations and optional milestones."""
    raw = load_json(path) if path else []
    if not isinstance(raw, list):
        raise ValueError("Attention evidence must be a JSON array.")
    cues = {}
    for cue in raw:
        if not isinstance(cue, dict):
            raise ValueError("Each attention cue must be a JSON object.")
        kind = cue.get("kind")
        if kind not in CUES or kind in cues:
            raise ValueError(f"Unknown or duplicate attention cue {kind!r}.")
        for key in ("phrase", "evidence"):
            if key in cue and (not isinstance(cue[key], str) or not cue[key].strip()):
                raise ValueError(f"Attention cue {kind} needs nonempty {key} text.")
        for key in ("start", "end", "deadline"):
            if key in cue:
                at = number(cue[key])
                if at is None or at < 0 or (
                    length is not None and (key == "start" and at >= length or key == "end" and at > length)
                ):
                    raise ValueError(f"Attention cue {kind} has an invalid {key} time.")
                cue[key] = at
        if "end" in cue and ("start" not in cue or cue["end"] < cue["start"]):
            raise ValueError(f"Attention cue {kind} needs a start at or before its end.")
        if "phrase" in cue and (not tokens(cue["phrase"]) or "start" in cue):
            raise ValueError(f"Attention cue {kind} needs a spoken phrase or a visual observation.")
        if "phrase" in cue and kind in ("product", "readability"):
            raise ValueError(f"Attention cue {kind} needs a visual observation with start and evidence.")
        cues[kind] = cue
    return cues


def attention(cues: dict[str, dict[str, Any]], words: list[str],
              times: list[tuple[float, float]]) -> dict[str, Any]:
    """Associate declared cues with timed speech or human observations and check their deadlines."""
    results = {
        "first_spoken_word": {"word": words[0], **interval(*times[0])} if words else None,
        "cues": [],
    }
    for kind in CUES:
        cue = cues.get(kind, {})
        phrase = tokens(cue.get("phrase", ""))
        deadline = cue.get("deadline")
        evidence = None
        if phrase:
            count = len(phrase)
            hit = next((i for i in range(len(words) - count + 1) if words[i:i + count] == phrase), None)
            if hit is not None:
                evidence = {**interval(times[hit][0], max(end for _, end in times[hit:hit + count])),
                            "source": "transcript", "confidence": "limited", "text": cue["phrase"]}
        elif "start" in cue and "evidence" in cue:
            evidence = {**interval(cue["start"], cue.get("end", cue["start"])),
                        "source": "supplied_observation", "confidence": "reviewer_supplied", "text": cue["evidence"]}
        if evidence is None:
            results["cues"].append(check(
                kind, "unverified", "No matching evidence for this cue.",
                repair=f"Locate the first clear {kind} and record its time and supporting evidence.",
                evidence=interval(cue["start"], cue.get("end", cue["start"])) if "start" in cue else None,
            ))
            continue
        late = deadline is not None and evidence["start"] > deadline
        result = check(
            kind, "fail" if late else "pass",
            f"First supported time is {'after' if late else 'within'} the {deadline:g}-second deadline."
            if deadline is not None else "Located a supported time.",
            repair=f"Move the {kind} earlier to meet the {deadline:g}-second deadline." if late else None,
            evidence=evidence,
        )
        results["cues"].append(result)
    return results


def sample_frames(frames: list[float], video: dict[str, Any], review: dict[str, Any]) -> dict[int, list[str]]:
    """Choose frame indices near cuts, defects, and cue times, plus both boundaries."""
    if not frames:
        return {}
    samples: dict[int, list[str]] = {}

    def add(index: int, reason: str) -> None:
        if 0 <= index < len(frames):
            samples.setdefault(index, []).append(reason)

    add(0, "opening")
    add(len(frames) - 1, "closing")
    for at in (0.5, 1.0, 2.0, 3.0):
        if at < frames[-1]:
            add(bisect_right(frames, at) - 1, "opening_review")
    for at in video["scene_changes"][:8]:
        index = bisect_left(frames, at - 0.0001)
        for delta in (-2, -1, 0, 1, 2):
            add(index + delta, "scene_change")
    for reason in ("black", "freezes"):
        for event in video[reason][:8]:
            for at in (event["start"], (event["start"] + event["end"]) / 2, event["end"]):
                add(bisect_right(frames, at + 0.0001) - 1, reason)
    for cue in review["cues"]:
        if evidence := cue.get("evidence"):
            start, end = evidence["start"], evidence["end"]
            add(bisect_right(frames, start + 0.0001) - 1, cue["check"])
            if end > start:
                add(bisect_right(frames, (start + end) / 2) - 1, cue["check"])
                add(bisect_left(frames, end - 0.0001) - 1, cue["check"])
    return dict(sorted(samples.items()))


def extract_frames(media: Path, video: dict[str, Any], indices: list[int], folder: Path) -> list[Path]:
    """Extract by decoded frame index so checking the last frame also works with variable frame rates."""
    select = "+".join(f"eq(n,{index})" for index in indices)
    graph = (
        f"select='{select}',scale=w='max(1,round(iw*if(gt(sar,0),sar,1)))':h=ih,setsar=1,"
        "scale='min(640,iw)':'min(640,ih)':force_original_aspect_ratio=decrease"
    )
    done = ffmpeg(
        media, "-map", f"0:{video['index']}", "-vf", graph, "-frames:v", str(len(indices)),
        "-fps_mode", "passthrough", "-threads", "1", str(folder / "frame_%03d.png"),
    )
    paths = sorted(folder.glob("frame_*.png"))
    if done.returncode or len(paths) != len(indices):
        raise RuntimeError(failure(done) if done.returncode else "Frame extraction was incomplete.")
    return paths


def anchor(name: str, reference: Path, actual: Path | None, at: float, limit: float) -> dict[str, Any]:
    """Compare decoded RGB likeness and display shape against a supplied boundary image."""
    if actual is None:
        return check(name, "unverified", "The boundary frame could not be extracted.")
    try:
        from PIL import Image, ImageChops, ImageOps, ImageStat

        with Image.open(reference) as source, Image.open(actual) as decoded:
            expected = ImageOps.exif_transpose(source)
            aspect_error = abs((decoded.width / decoded.height) / (expected.width / expected.height) - 1)
            normalized = [
                image.convert("RGB").resize((64, 64), Image.Resampling.BILINEAR)
                for image in (expected, decoded)
            ]
            error = sum(ImageStat.Stat(ImageChops.difference(*normalized)).mean) / (3 * 255)
    except (ImportError, OSError) as exc:
        return check(name, "unverified", f"Could not read the boundary image. {exc}")
    match = error <= limit and aspect_error <= 0.02
    return check(
        name, "pass" if match else "fail",
        "Compared boundary likeness on normalized RGB pixels and display aspect.",
        evidence={**interval(at, at), "reference": str(reference), "mean_rgb_error": round(error, 5),
                  "maximum_rgb_error": limit, "aspect_error": round(aspect_error, 5)},
        repair="Replace this boundary shot or insert the approved image and check the adjacent frames." if not match else None,
    )


def inspect(args: argparse.Namespace) -> dict[str, Any]:
    """Run the requested measurements and return a single report."""
    media = args.media
    report: dict[str, Any] = {"media": str(media), "metadata": {}, "checks": []}
    findings = report["checks"]
    probed = capture(
        "ffprobe", "-v", "error", "-protocol_whitelist", "file,pipe", "-show_entries", PROBE_FIELDS,
        "-of", "json", str(media.resolve()),
    )
    if probed.returncode:
        findings.append(check("probe", "fail", failure(probed), repair="Export a readable video from the source."))
        return report
    metadata = json.loads(probed.stdout)
    report["metadata"] = metadata
    length = number(metadata.get("format", {}).get("duration"))
    streams = metadata.get("streams", [])
    video = first_video(metadata)
    audio_tracks = [stream for stream in streams if stream.get("codec_type") == "audio"]
    audio = next(iter(audio_tracks), None)
    subtitles = sum(stream.get("codec_type") == "subtitle" for stream in streams)
    findings.append(expect(
        "duration", length, args.duration,
        length is not None and args.duration is not None and abs(length - args.duration) <= args.duration_tolerance + 1e-8,
    ))
    for name, label, count, policy in (
        ("audio_stream", "audio", len(audio_tracks), args.audio),
        ("subtitle_stream", "embedded subtitle", subtitles, args.captions),
    ):
        if policy == "any":
            findings.append(check(name, "pass", f"Found {count} {label} streams. Presence is unrestricted."))
        else:
            findings.append(expect(name, count, policy, bool(count) == (policy == "required")))
    if video is None:
        findings.append(check("video_decode", "fail", "No video stream.", repair="Supply a video render."))
        return report

    size, aspect, fps = video_specs(video)
    findings.extend([
        expect("size", size, args.size, size == args.size),
        expect("aspect", aspect, args.aspect, aspect is not None and args.aspect is not None and abs(aspect / args.aspect - 1) <= 0.005),
        expect("fps", fps, args.fps, fps is not None and args.fps is not None and abs(fps - args.fps) <= 0.01),
    ])
    frames, measurements, picture_findings = video_scan(
        media.resolve(), video, args.freeze_seconds, args.reject_black
    )
    findings.extend(picture_findings)
    report["picture"] = measurements
    report["audio"] = None
    audible = False
    if audio is not None:
        measured_audio, audio_findings, audible = audio_scan(
            media.resolve(), audio, length, args.lufs, args.max_silence
        )
        report["audio"] = measured_audio
        findings.extend(audio_findings)
    elif args.lufs is not None:
        findings.append(check("loudness", "unverified", "Loudness requires an audio track."))

    words, times = timed_words(args.transcript, length) if args.transcript else ([], [])
    if not audible:
        words, times = [], []
    if args.script:
        script = args.script.read_text(encoding="utf-8")
        selected = list(zip(words, times))
        if args.dialogue_range:
            low, high = args.dialogue_range
            selected = [(word, (max(low, start), min(high, end)))
                        for word, (start, end) in selected if start < high and end > low]
        if tokens(script) and selected:
            script_words, script_times = zip(*selected)
            findings.append(compare_script(script, list(script_words), list(script_times), args.dialogue_range))
        else:
            findings.append(check(
                "script", "unverified", "Comparing words requires a written script, audible audio, and a timed transcript.",
            ))
    review = attention(cue_spec(args.attention, length), words, times)
    if measurements:
        review["opening"] = {
            "first_scene_change": next(iter(measurements["scene_changes"]), None),
            "black": [item for item in measurements["black"] if item["start"] < 3],
            "freezes": [item for item in measurements["freezes"] if item["start"] < 3],
            "quiet": [item for item in (report["audio"] or {}).get("quiet_ranges", []) if item["start"] < 3],
        }
    report["attention"] = review
    samples = sample_frames(frames, measurements, review)
    report["frames"] = [
        {"frame": index, "at": round(frames[index], 4), "reasons": sorted(set(reasons))}
        for index, reasons in samples.items()
    ]

    anchors = (("start_frame", 0, args.start_frame), ("end_frame", len(frames) - 1, args.end_frame))
    indices = list(samples) if args.frames else sorted({
        index for _, index, reference in anchors if reference is not None and frames
    })
    with TemporaryDirectory(prefix="cutroom-inspect-") as temporary:
        extracted = {}
        if indices:
            try:
                extracted = dict(zip(indices, extract_frames(media.resolve(), video, indices, Path(temporary))))
            except RuntimeError as exc:
                findings.append(check("evidence_frames", "unverified", str(exc)))
        if args.frames and extracted:
            args.frames.mkdir(parents=True, exist_ok=True)
            destination = Path(mkdtemp(prefix="inspect-", dir=args.frames))
            for sample in report["frames"]:
                output = destination / f"frame_{sample['frame']:06d}.png"
                shutil.move(extracted[sample["frame"]], output)
                extracted[sample["frame"]] = output
                sample["path"] = str(output)
        for name, index, reference in anchors:
            if reference and frames:
                findings.append(anchor(name, reference, extracted.get(index), frames[index], args.anchor_error))
            else:
                detail = "No reference image was supplied." if reference is None else "The video has no decoded boundary frame."
                findings.append(check(name, "unverified", detail))
    return report


def positive(value: str) -> float:
    validated = number(value)
    if validated is None or validated <= 0:
        raise argparse.ArgumentTypeError("expected a positive finite number")
    return validated


def nonnegative(value: str) -> float:
    validated = number(value)
    if validated is None or validated < 0:
        raise argparse.ArgumentTypeError("expected a nonnegative finite number")
    return validated


def display_aspect(value: str) -> float:
    """Parse an aspect written as W:H."""
    try:
        aspect = float(Fraction(value.replace(":", "/")))
    except (ValueError, ZeroDivisionError, OverflowError):
        raise argparse.ArgumentTypeError("expected an aspect such as 9:16") from None
    return positive(str(aspect))


def main() -> None:
    """Validate inputs and print the report, preserving exit status for automation."""
    ap = argparse.ArgumentParser(prog="cutroom inspect", description=__doc__.splitlines()[0])
    ap.add_argument("media", type=Path)
    for name in ("out", "frames", "start-frame", "end-frame", "transcript", "script", "attention"):
        ap.add_argument(f"--{name}", type=Path)
    ap.add_argument("--size", type=parse_size)
    ap.add_argument("--aspect", type=display_aspect)
    ap.add_argument("--fps", type=parse_fps)
    ap.add_argument("--duration", type=positive)
    ap.add_argument("--duration-tolerance", type=nonnegative, default=0.1)
    ap.add_argument("--audio", choices=("any", "required", "absent"), default="any")
    ap.add_argument("--captions", choices=("any", "required", "absent"), default="any", help="embedded subtitle streams")
    ap.add_argument("--lufs", type=parse_range)
    ap.add_argument("--freeze-seconds", type=positive, help="fail on a near-static picture held this long")
    ap.add_argument("--reject-black", action="store_true", help="fail on near-black intervals")
    ap.add_argument("--max-silence", type=positive, help="fail on quiet intervals at least this long")
    ap.add_argument("--dialogue-range", type=parse_range, help="compare the script within START:END only")
    ap.add_argument("--anchor-error", type=nonnegative, default=0.025)
    args = ap.parse_args()
    if args.size and min(args.size) <= 0:
        ap.error("--size requires positive dimensions")
    if args.anchor_error > 1:
        ap.error("--anchor-error must be within 0 and 1")
    if args.lufs and not all(math.isfinite(value) for value in args.lufs):
        ap.error("--lufs requires finite thresholds")
    if args.dialogue_range:
        start, end = args.dialogue_range
        if not args.script or not 0 <= start < end < math.inf:
            ap.error("--dialogue-range requires --script and a finite nonempty range")
    inputs = [p for p in (args.media, args.start_frame, args.end_frame,
                          args.transcript, args.script, args.attention) if p is not None]
    for path in inputs:
        if not path.is_file():
            ap.error(f"local file required: {path}")
    if args.out and args.out.exists() and any(args.out.samefile(path) for path in inputs):
        ap.error("--out must differ from every input file")
    try:
        report = inspect(args)
        results = report["checks"] + report.get("attention", {}).get("cues", [])
        report["summary"] = {state: sum(item["status"] == state for item in results)
                             for state in ("pass", "fail", "unverified")}
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            save_json(args.out, report)
    except (OSError, ValueError) as exc:
        ap.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=1))
    raise SystemExit(1 if report["summary"]["fail"] else 0)


if __name__ == "__main__":
    main()
