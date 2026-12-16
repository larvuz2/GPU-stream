# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Build the Cut Room commands and role-bound input for a dialogue repair.

The editor exports a silent shot on the timeline's frame grid and gives it
a token identifying the take. The approved dialogue is placed at its
requested offset, padded to the slot, and sent alongside only that picture.
The same audio becomes the take's dialogue stem. The editor commits it with
the validated picture while holding the lock and checking the original token.
"""

from __future__ import annotations

import shlex
from fractions import Fraction

import movie

ENDPOINT = "fal-ai/sync-lipsync/v3"


def input_command(folder: str, edit: str, shot: str, file: str, at: float | None) -> str:
    """Export the exact shot's silent picture and report its slot, checking the playhead if supplied."""
    time = [] if at is None else ["--at", str(at)]
    return movie.cutroom(folder, edit, "dialogue-input", shot, file, *time)


def replace_command(folder: str, edit: str, shot: str, video: str, audio: str, token: str) -> str:
    """Validate and install the synchronized take using the target's exported token."""
    return movie.cutroom(folder, edit, "dialogue-replace", shot, video, audio, "--expect", token)


def audio_command(folder: str, url: str, source: str, decoded: str) -> str:
    """Decode the approved line to PCM and measure it before any model call."""
    lines = ["set -e", f"cd {shlex.quote(folder)}", *movie.fetch_lines(url, source)]
    lines += movie.extract_lines(source, decoded)
    return "\n".join(lines)


def padded_audio(folder: str, source: str, out: str, frames: int, fps: Fraction, offset: float) -> str:
    """Create the exact PCM stem for both the model and the edit, padding the requested offset and tail with silence."""
    offset_samples = round(offset * movie.SAMPLE_RATE)
    slot_samples = round(frames * movie.SAMPLE_RATE / fps)
    filters = f"adelay=delays={offset_samples}S:all=1,apad=whole_len={slot_samples}"
    convert = shlex.join(["ffmpeg", "-nostdin", "-v", "error", "-n", "-i", source, "-af", filters, "-c:a", "pcm_s16le", out])
    return "\n".join(["set -e", f"cd {shlex.quote(folder)}", f"mkdir -p {shlex.quote(out.rsplit('/', 1)[0])}", convert])


def take_command(folder: str, url: str, source: str, out: str) -> str:
    """Download the model's result and keep its video stream, with the project audio taken from the approved line."""
    copy = shlex.join([
        "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-n", "-i", source,
        "-map", "0:V:0", "-an", "-c:v", "copy", "-movflags", "+faststart", out,
    ])
    return "\n".join(["set -e", f"cd {shlex.quote(folder)}", *movie.fetch_lines(url, source), copy])
