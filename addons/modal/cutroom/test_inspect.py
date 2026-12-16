# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Exercise Cut Room inspection on deterministic, locally encoded media."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent / "scripts" / "inspect_media.py"
pytestmark = pytest.mark.skipif(
    not shutil.which("ffmpeg") or not shutil.which("ffprobe"), reason="needs FFmpeg and FFprobe"
)


def ffmpeg(*arguments: str | Path) -> None:
    """Render a small fixture with one local FFmpeg process."""
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-filter_threads", "1",
         "-filter_complex_threads", "1", *map(str, arguments)],
        capture_output=True, text=True, check=True,
    )


@pytest.fixture
def clip(tmp_path: Path) -> Path:
    """Make motion followed by a frozen frame and black tail, with a quiet audio tail."""
    media = tmp_path / "test clip.mp4"
    ffmpeg(
        "-f", "lavfi", "-i", "testsrc2=s=160x90:r=10:d=1.1",
        "-f", "lavfi", "-i", "color=black:s=160x90:r=10:d=0.6",
        "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=0.8",
        "-filter_complex", "[0:v]tpad=stop_mode=clone:stop_duration=1.1[v0];"
        "[v0][1:v]concat=n=2:v=1:a=0[v];[2:a]apad=whole_dur=2.8[a]",
        "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-threads", "1", "-c:a", "aac", media,
    )
    return media


def inspect(media: Path, *args: str | Path) -> tuple[int, dict]:
    """Invoke the same script the installed Cut Room wrapper calls."""
    done = subprocess.run(
        [sys.executable, str(SCRIPT), str(media), *map(str, args)], capture_output=True, text=True, check=False
    )
    assert done.stdout, done.stderr
    return done.returncode, json.loads(done.stdout)


def checks(report: dict) -> dict:
    return {result["check"]: result for result in report["checks"]}


def test_measures_quality_and_exports_actual_frames(clip: Path, tmp_path: Path) -> None:
    saved = tmp_path / "out" / "report.json"
    code, report = inspect(
        clip, "--out", saved, "--frames", tmp_path / "review", "--size", "160x90",
        "--aspect", "16:9", "--fps", "10", "--audio", "required",
        "--captions", "absent", "--duration", "2.8", "--lufs=-30:-12",
    )
    assert code == 0
    assert json.loads(saved.read_text(encoding="utf-8")) == report
    findings = checks(report)
    for name in ("video_decode", "audio_decode", "fps", "size", "duration", "aspect", "loudness"):
        assert findings[name]["status"] == "pass"
    assert findings["black"]["status"] == "unverified"
    assert findings["black"]["evidence"] == [{"start": 2.2, "end": 2.8}]
    assert findings["freeze"]["status"] == "unverified"
    assert findings["freeze"]["evidence"] == [{"start": 1.0, "end": 2.2}]
    assert report["audio"]["quiet_ranges"] == [{"start": 0.8, "end": 2.8}]
    assert report["picture"]["scene_changes"] == [2.2]
    at = {sample["at"]: sample for sample in report["frames"]}
    assert at[0.0]["reasons"] == ["opening"]
    assert "closing" in at[2.7]["reasons"]
    assert all("scene_change" in at[t]["reasons"] for t in (2.0, 2.1, 2.2, 2.3, 2.4))
    assert all(Path(sample["path"]).is_file() for sample in at.values())


def test_explicit_constraints_turn_temporal_findings_into_failures(clip: Path) -> None:
    code, result = inspect(
        clip, "--size", "90x160", "--fps", "15", "--duration", "2",
        "--audio", "absent", "--captions", "required", "--freeze-seconds", "0.75",
        "--reject-black", "--max-silence", "1",
    )
    assert code == 1
    findings = checks(result)
    for name in ("size", "fps", "duration", "audio_stream", "subtitle_stream", "freeze", "black", "silence"):
        assert findings[name]["status"] == "fail", name
        assert findings[name]["repair"]
    assert findings["silence"]["evidence"] == [{"start": 0.8, "end": 2.8}]


def test_boundary_checks_use_the_last_decoded_picture(clip: Path, tmp_path: Path) -> None:
    pytest.importorskip("PIL")
    first, black = tmp_path / "first.png", tmp_path / "black.png"
    ffmpeg("-i", clip, "-frames:v", "1", "-threads", "1", first)
    ffmpeg("-f", "lavfi", "-i", "color=black:s=160x90:r=1:d=1", "-frames:v", "1", "-threads", "1", black)
    code, report = inspect(clip, "--start-frame", first, "--end-frame", black)
    assert code == 0
    assert checks(report)["start_frame"]["status"] == "pass"
    assert checks(report)["end_frame"]["status"] == "pass"
    code, report = inspect(clip, "--start-frame", first, "--end-frame", first)
    assert code == 1
    assert checks(report)["end_frame"]["evidence"]["start"] == 2.7
    assert checks(report)["end_frame"]["status"] == "fail"


def test_black_ends_at_a_sparse_last_frame(tmp_path: Path) -> None:
    image = pytest.importorskip("PIL.Image")
    media = tmp_path / "sparse.mkv"
    ffmpeg(
        "-f", "lavfi", "-i", "color=black:s=160x90:r=10:d=0.5",
        "-vf", "drawbox=x=0:y=0:w=iw:h=ih:color=red:t=fill:enable='eq(n,4)',setpts='if(eq(N,4),12,N)'",
        "-fps_mode", "passthrough", "-c:v", "libx264", "-bf", "0", "-threads", "1", media,
    )
    code, report = inspect(media, "--frames", tmp_path / "review")
    assert code == 0
    assert report["picture"]["black"] == [{"start": 0.0, "end": 1.2}]
    last = report["frames"][-1]
    assert (last["frame"], last["at"]) == (4, 1.2)
    with image.open(last["path"]) as frame:
        red, green, blue = frame.convert("RGB").getpixel((10, 10))
    assert red > 240 and green < 10 and blue < 10


def test_attention_and_script_report_source_and_actionable_times(clip: Path, tmp_path: Path) -> None:
    transcript, script, cues = (tmp_path / n for n in ("words.json", "script.txt", "cues.json"))
    transcript.write_text(json.dumps([
        {"w": "Try", "s": 0.15, "e": 0.2},
        {"w": "Atlas", "s": 0.3, "e": 0.45},
        {"w": "$20", "s": 0.55, "e": 0.65},
        {"w": "today", "s": 0.7, "e": 0.75},
    ]), encoding="utf-8")
    script.write_text("$12", encoding="utf-8")
    cues.write_text(json.dumps([
        {"kind": "proposition", "phrase": "Try Atlas", "deadline": 0.5},
        {"kind": "product", "start": 1.8, "deadline": 1, "evidence": "Reviewer marked the first product frame."},
        {"kind": "cta", "phrase": "Buy before Sunday"},
        {"kind": "readability", "start": 2.2},
    ]), encoding="utf-8")
    code, report = inspect(
        clip, "--transcript", transcript, "--script", script,
        "--dialogue-range", "0.5:0.69", "--attention", cues,
    )
    assert code == 1
    assert checks(report)["script"]["evidence"] == [
        {"start": 0.55, "end": 0.65, "change": "replace", "expected": ["12"], "heard": ["20"]}
    ]
    review = report["attention"]
    assert review["first_spoken_word"]["start"] == 0.15
    timed = {item["check"]: item for item in review["cues"]}
    assert timed["proposition"]["status"] == "pass"
    assert timed["proposition"]["evidence"]["source"] == "transcript"
    assert timed["product"]["status"] == "fail"
    assert timed["product"]["evidence"]["source"] == "supplied_observation"
    assert timed["cta"]["status"] == "unverified"
    assert timed["readability"]["status"] == "unverified"


def test_silent_motion_does_not_verify_supplied_dialogue(tmp_path: Path) -> None:
    media, script, words = (tmp_path / n for n in ("silent.mp4", "script.txt", "words.json"))
    ffmpeg("-f", "lavfi", "-i", "testsrc2=s=160x90:r=10:d=0.7", "-c:v", "libx264", "-threads", "1", media)
    script.write_text("Atlas", encoding="utf-8")
    words.write_text('[{"w":"Atlas","s":0.2,"e":0.4}]', encoding="utf-8")
    code, report = inspect(media, "--audio", "absent", "--script", script, "--transcript", words)
    assert code == 0
    assert checks(report)["audio_stream"]["status"] == "pass"
    assert checks(report)["script"]["status"] == "unverified"
    assert report["attention"]["first_spoken_word"] is None


def test_bad_container_generates_a_failed_probe_report(tmp_path: Path) -> None:
    broken = tmp_path / "broken.mp4"
    broken.write_bytes(b"invalid data")
    code, report = inspect(broken)
    assert code == 1
    assert checks(report)["probe"]["status"] == "fail"
