# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Recordings of a person's voice made ready to clone, on the agent's workspace (`voices.py` sends and runs this file).

    python3 voice_prepare.py JOB.json

The job names the recordings in reading order (`sources`: a file on the
workspace, a signed library link fetched with curl, or a link a person pasted,
fetched with `selkies-modal-download`), the folder to work in, the script the
person was given (`script`, one paragraph per item, or none), and the
language where it is known. One line is printed at the end, `MARK` and then
JSON, which the control plane reads; anything else printed is a tool's own
noise.

Each recording is judged on its raw sound and cleaned for cloning:

- **Read.** At most `RECORDING_MOST_SECONDS` of each recording are read,
  which is more than a voice is learned from (`KEPT_MOST_SECONDS`), so an
  hour-long talk costs no more than a few minutes of reading. Every ffmpeg
  run is bounded (`DECODE_SECONDS`), so no recording can hold the turn past
  the control plane's own bound on the whole run. A file with no sound ffmpeg
  can read (a document, a video without sound) is an error in words to pass
  on, never mistaken for silence.
- **Judged.** The sound is read as 16 kHz mono and measured in 50 ms windows
  (`levels`): its loud level is the 95th percentile of the windows' levels,
  its background the 10th, and its speech the windows within `SPEECH_RANGE_DB`
  of the loud level and clearly above the background. A recording whose loud
  level is under `SILENT_DB` is silent; one whose speech stands less than
  `NOISY_DB` above its background is too noisy. These are facts: the control
  plane decides what to refuse.
- **Cleaned.** Mono, 44.1 kHz, 16-bit WAV, through a high-pass at 70 Hz, a
  denoiser, and loudness set to -18 LUFS with peaks at -2 dBTP
  (`CLEAN_FILTER`): the method a narrated video that cloned a voice well was
  made with. Its leading and trailing silence is trimmed here, from its
  windows' levels (`trimmed`), and not by ffmpeg's `silenceremove` and
  `areverse`, which with the denoiser and `loudnorm` in one graph stall
  ffmpeg 6.1 for good on some recordings.
- **Cut into clips.** The cloning service takes several clips of a few tens of
  seconds. A recording longer than `CLIP_MOST_SECONDS` is cut at its quietest
  moments near even places, and recordings shorter than `CLIP_LEAST_SECONDS`
  are joined to the next with a short pause, in order, so every clip is
  between the two where the speech allows; at most `CLIPS_MOST` clips and
  `KEPT_MOST_SECONDS` of sound are kept. Each clip says which recordings it
  holds and whether it is one recording whole, which is when its paragraph of
  the script can stand as its transcript.
- **Heard.** Where faster-whisper is installed, each cleaned recording is
  transcribed (`small` on the CPU), and the language heard is reported. A
  workspace without it reports why nothing was heard, and the clone goes on
  without the check.

Nothing here reaches a service: the clips stay on the workspace until the
control plane reads them.
"""

from __future__ import annotations

import array
import json
import math
import subprocess
import sys
import wave
from pathlib import Path
from typing import Any

MARK = "MOODY-VOICE "
SAMPLE_RATE = 44100
JUDGED_RATE = 16000
WINDOW_SECONDS = 0.05
# A recording whose loudest speech is quieter than this is silent
SILENT_DB = -50.0
# Speech that stands less than this above its background is too noisy to learn a voice from
NOISY_DB = 10.0
# A window is speech within this of the loud level, and this far above the background
SPEECH_RANGE_DB = 30.0
SPEECH_ABOVE_FLOOR_DB = 6.0
CLIP_LEAST_SECONDS = 10.0
CLIP_MOST_SECONDS = 45.0
# Where a long recording is cut: even parts of about this, each cut at the quietest window this near its place
CLIP_AIM_SECONDS = 30.0
CUT_SEARCH_SECONDS = 3.0
JOIN_PAUSE_SECONDS = 0.4
CLIPS_MOST = 5
KEPT_MOST_SECONDS = 180.0
CLEAN_FILTER = "highpass=f=70,afftdn=nf=-30,loudnorm=I=-18:TP=-2:LRA=11"
# A cleaned recording's ends are trimmed of windows quieter than this, keeping this much sound around its speech
TRIM_DB = -45.0
TRIM_KEPT_SECONDS = 0.15
FETCH_SECONDS = 600
# How much of one recording is read, and how long one ffmpeg run over it may take
RECORDING_MOST_SECONDS = 300
DECODE_SECONDS = 180


def run(command: list[str], seconds: int = FETCH_SECONDS) -> subprocess.CompletedProcess[bytes]:
    """Run a command for `seconds` at most, its output captured; a failure is the caller's to read.

    Raises:
        subprocess.TimeoutExpired: the command ran past `seconds`, and was ended.
    """
    return subprocess.run(command, capture_output=True, check=False, timeout=seconds)


def fetched(source: dict[str, Any], folder: Path, index: int) -> Path:
    """The recording a source names, on this machine.

    Raises:
        RuntimeError: a fetch that failed, in words to pass on.
    """
    if source["kind"] == "file":
        path = Path(source["path"])
        if not path.is_file():
            raise RuntimeError("there is no such file in the project folder")
        return path
    target = folder / f"in-{index:02d}"
    target.mkdir(parents=True, exist_ok=True)
    if source["kind"] == "library":
        path = target / (source.get("name") or "recording")
        done = run(["curl", "-fsSL", "--max-time", str(FETCH_SECONDS), "-o", str(path), source["url"]])
        if done.returncode != 0 or not path.is_file():
            raise RuntimeError("the library file could not be fetched")
        return path
    done = run(["selkies-modal-download", source["url"], "--to", str(target)])
    kept = [json.loads(line) for line in done.stdout.decode("utf-8", "replace").splitlines() if line.startswith("{")]
    if done.returncode != 0 or not kept:
        said = done.stderr.decode("utf-8", "replace").strip().splitlines()
        raise RuntimeError(said[-1] if said else "the link could not be downloaded")
    return Path(kept[0]["path"])


def samples_of(path: Path, rate: int) -> array.array:
    """A recording's sound, its first `RECORDING_MOST_SECONDS`, as mono 16-bit samples at `rate`.

    Raises:
        RuntimeError: ffmpeg found no sound in it to read.
        subprocess.TimeoutExpired: reading it took longer than `DECODE_SECONDS`.
    """
    done = run(
        ["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-vn", "-t", str(RECORDING_MOST_SECONDS), "-ac", "1",
         "-ar", str(rate), "-f", "s16le", "-"],
        DECODE_SECONDS,
    )
    if done.returncode != 0:
        raise RuntimeError("it holds no sound that could be read")
    samples = array.array("h")
    samples.frombytes(done.stdout[: len(done.stdout) // 2 * 2])
    if sys.byteorder == "big":
        samples.byteswap()
    return samples


def levels(samples: array.array, rate: int) -> list[float]:
    """Each 50 ms window's level in dBFS, its RMS against full scale; a window of digital silence is -120."""
    size = max(1, int(rate * WINDOW_SECONDS))
    found = []
    for start in range(0, len(samples) - size + 1, size):
        window = samples[start : start + size]
        power = sum(value * value for value in window) / size
        found.append(10 * math.log10(power / (32768.0 * 32768.0)) if power > 0 else -120.0)
    return found


def percentile(values: list[float], share: float) -> float:
    """The value `share` of the way up the sorted values."""
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(share * len(ordered)))]


def judged(samples: array.array, rate: int) -> dict[str, Any]:
    """What a recording's raw sound says of it: its length, loud level, background, speech, and whether it is silent or noisy."""
    found = levels(samples, rate)
    if not found:
        return {"seconds": 0.0, "speech_seconds": 0.0, "level_db": -120.0, "floor_db": -120.0, "silent": True, "noisy": False}
    loud, floor = percentile(found, 0.95), percentile(found, 0.10)
    speech = sum(1 for level in found if level > loud - SPEECH_RANGE_DB and level > floor + SPEECH_ABOVE_FLOOR_DB)
    silent = loud < SILENT_DB
    return {
        "seconds": round(len(samples) / rate, 2),
        "speech_seconds": round(speech * WINDOW_SECONDS, 2),
        "level_db": round(loud, 1),
        "floor_db": round(floor, 1),
        "silent": silent,
        "noisy": not silent and loud - floor < NOISY_DB,
    }


def trimmed(samples: array.array, rate: int) -> array.array:
    """Samples without the windows quieter than `TRIM_DB` at either end, keeping `TRIM_KEPT_SECONDS` around the rest."""
    found = levels(samples, rate)
    loud = [at for at, level in enumerate(found) if level > TRIM_DB]
    if not loud:
        return samples
    size = int(rate * WINDOW_SECONDS)
    kept = int(rate * TRIM_KEPT_SECONDS)
    start = max(0, loud[0] * size - kept)
    end = min(len(samples), (loud[-1] + 1) * size + kept)
    return samples[start:end]


def cleaned(path: Path, out: Path) -> array.array:
    """A recording cleaned for cloning (`CLEAN_FILTER`) and trimmed at its ends (`trimmed`), as 44.1 kHz mono samples.

    Raises:
        RuntimeError: ffmpeg could not clean it.
    """
    done = run(
        ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(path), "-vn", "-t", str(RECORDING_MOST_SECONDS), "-af",
         CLEAN_FILTER, "-ac", "1", "-ar", str(SAMPLE_RATE), "-c:a", "pcm_s16le", str(out)],
        DECODE_SECONDS,
    )
    if done.returncode != 0 or not out.is_file():
        raise RuntimeError("its sound could not be read")
    with wave.open(str(out), "rb") as read:
        samples = array.array("h")
        samples.frombytes(read.readframes(read.getnframes()))
    if sys.byteorder == "big":
        samples.byteswap()
    return trimmed(samples, SAMPLE_RATE)


def cut_points(samples: array.array, rate: int) -> list[int]:
    """Where a long recording is cut into clips: at the quietest window near each even place, in samples."""
    seconds = len(samples) / rate
    parts = max(1, math.ceil(seconds / CLIP_AIM_SECONDS))
    if seconds <= CLIP_MOST_SECONDS or parts == 1:
        return []
    found = levels(samples, rate)
    size = int(rate * WINDOW_SECONDS)
    reach = int(CUT_SEARCH_SECONDS / WINDOW_SECONDS)
    cuts = []
    for place in range(1, parts):
        aim = int(place * len(found) / parts)
        near = range(max(0, aim - reach), min(len(found), aim + reach + 1))
        quietest = min(near, key=lambda at: found[at])
        cuts.append(quietest * size)
    return cuts


def clips_of(recordings: list[array.array], rate: int) -> list[tuple[array.array, list[int]]]:
    """The clips the cleaned recordings make, each with the indexes of the recordings it holds (`clip rules` above)."""
    pieces: list[tuple[array.array, int]] = []
    for index, samples in enumerate(recordings):
        bounds = [0, *cut_points(samples, rate), len(samples)]
        pieces += [(samples[start:end], index) for start, end in zip(bounds, bounds[1:]) if end > start]
    pause = array.array("h", bytes(int(rate * JOIN_PAUSE_SECONDS) * 2))
    clips: list[tuple[array.array, list[int]]] = []
    for samples, index in pieces:
        if clips and len(clips[-1][0]) < CLIP_LEAST_SECONDS * rate and len(clips[-1][0]) + len(samples) <= CLIP_MOST_SECONDS * rate:
            held, indexes = clips[-1]
            clips[-1] = (held + pause + samples, indexes + ([index] if index not in indexes else []))
        else:
            clips.append((samples, [index]))
    if len(clips) > 1 and len(clips[-1][0]) < CLIP_LEAST_SECONDS * rate and len(clips[-2][0]) + len(clips[-1][0]) <= CLIP_MOST_SECONDS * rate:
        last, indexes = clips.pop()
        held, before = clips[-1]
        clips[-1] = (held + pause + last, before + [one for one in indexes if one not in before])
    kept, total = [], 0
    for samples, indexes in clips[:CLIPS_MOST]:
        if total >= KEPT_MOST_SECONDS * rate:
            break
        kept.append((samples, indexes))
        total += len(samples)
    return kept


def written(samples: array.array, path: Path) -> None:
    """Write mono 16-bit 44.1 kHz samples as a WAV file."""
    data = samples
    if sys.byteorder == "big":
        data = array.array("h", samples)
        data.byteswap()
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(SAMPLE_RATE)
        out.writeframes(data.tobytes())


def transcripts(paths: list[Path], language: str | None) -> tuple[list[str | None], str | None, str]:
    """What faster-whisper hears in each recording, the language it heard, and why nothing was heard where it was not."""
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return [None] * len(paths), language, "faster-whisper is not installed on the workspace"
    try:
        model = WhisperModel("small", device="cpu", compute_type="int8")
    except Exception as failed:  # A model that cannot be had (no network for its first download) leaves the check out
        return [None] * len(paths), language, f"faster-whisper could not load its model ({type(failed).__name__})"
    heard: list[str | None] = []
    found = language
    for path in paths:
        segments, info = model.transcribe(str(path), language=language or None, vad_filter=True)
        heard.append(" ".join(segment.text.strip() for segment in segments).strip())
        found = found or info.language
    return heard, found, ""


def prepare(job: dict[str, Any]) -> dict[str, Any]:
    """Fetch, judge, clean, cut, and hear a job's recordings, as the module docblock says; returns what is printed."""
    folder = Path(job["folder"])
    folder.mkdir(parents=True, exist_ok=True)
    sources: list[dict[str, Any]] = []
    recordings: list[array.array] = []
    clean_paths: list[Path] = []
    for index, source in enumerate(job["sources"]):
        told: dict[str, Any] = {"index": index}
        try:
            path = fetched(source, folder, index)
            told |= judged(samples_of(path, JUDGED_RATE), JUDGED_RATE)
            if not told["silent"]:
                out = folder / f"clean-{index:02d}.wav"
                recordings.append(cleaned(path, out))
                clean_paths.append(out)
                told["clean_index"] = len(recordings) - 1
        except subprocess.TimeoutExpired:
            told["error"] = "it took too long to read"
        except (RuntimeError, OSError, wave.Error) as failed:
            told["error"] = str(failed) or type(failed).__name__
        sources.append(told)
    clips = []
    whole_of = [told["index"] for told in sources if "clean_index" in told]
    for number, (samples, indexes) in enumerate(clips_of(recordings, SAMPLE_RATE), start=1):
        path = folder / f"clip-{number:02d}.wav"
        written(samples, path)
        held = [whole_of[one] for one in indexes]
        whole = len(held) == 1 and len(samples) == len(recordings[indexes[0]])
        clips.append({"path": str(path), "seconds": round(len(samples) / SAMPLE_RATE, 2), "sources": held, "whole": whole})
    heard, language, why_not = transcripts(clean_paths, job.get("language")) if clean_paths else ([], job.get("language"), "")
    for told in sources:
        if "clean_index" in told:
            told["heard"] = heard[told.pop("clean_index")]
    return {"sources": sources, "clips": clips, "language": language, "transcribed": not why_not, "why_not": why_not}


def main(argv: list[str]) -> int:
    """Read the job named on the command line, prepare it, and print what came of it after `MARK`."""
    job = json.loads(Path(argv[1]).read_text())
    print(MARK + json.dumps(prepare(job)), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
