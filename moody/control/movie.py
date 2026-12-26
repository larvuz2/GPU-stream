# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A movie's two one-call jobs: a sound's stems, and one shot made again and swapped in.

A movie of up to three minutes is generated in chunks of up to 45 seconds,
each several shots with dialogue and effects, and cut in the Cut Room's editor
(`cutroom edit`, `addons/modal/cutroom/scripts/edit.py`), which splits a chunk
into shots, holds each shot's takes and stems, and writes the timeline the
page draws (`timeline.py`). The person then points at a moment ("replace the
scene at 0:43") and only that shot is made again. Each of those jobs is one
call of the agent's (`Agent.tool_audio_stems`, `Agent.tool_shot_redo`), since
a dozen calls a shot is what makes video work slow; this module holds what
the two decide and every command line they give the engine, so the editor's
verbs are spelled in one place.

**Stems.** A sound is separated on fal into dialogue and effects, and music
only where asked (`STEMS_ENDPOINT`, Seed Audio's stem separation, which
answers labeled stems: `speaker`, `sfx`, `bgm`). The sound is taken out of a
video on the machine first (`extract_lines`: 48 kHz stereo PCM, which the
model reads), so a video's picture never travels, and the stems are written
on the machine as `stems/<base>-<lane>.wav` (`stem_paths`), the names
`cutroom edit NAME stems --chunk ... --dialogue ... --effects ...` takes.
Several speakers' stems are mixed into the one dialogue file, and a stem the
model labels as nothing this module knows goes with the effects, as music
does where none was asked for, so nothing separated is lost (`stem_lane`).
Where Seed Audio is not in fal's catalog, refuses the sound's length
(`STEMS_SECONDS`), or fails, SAM Audio separates it instead
(`STEMS_FALLBACK`): its target for the prompt `speech` is the dialogue and
its residual the effects, and a second call on that residual, prompted
`music`, takes the music out where it was asked for.

**A shot made again.** The shot is found on the edit (`at_command` for a
time, else the timeline by its id, `show_command`), cut out exact to the
frame with its first and last frames and the neighbors' frames at the cuts
(`shot_command`), and only those files go to the model, by `how`
(`REDO_ENDPOINTS`): `change` edits the clip itself and keeps the rest, the
output following the source's length; `new` makes it again from the prompt
on Happy Wan's endpoint with the cast's references and the cut-out
frames as pictures, a second or two longer than its slot (`made_seconds`);
`extend` makes the seconds that follow it, which are joined after it
(`join_command`); and `between` makes it again from the previous shot's last
frame to the next shot's first, for action that runs through both cuts. A
take is generated at least as long as its slot and cut to it exactly
(`trimmed`), since the editor shortens a clip whose take runs out and moves
every later clip earlier; only `extend` changes the shot's length. The slot is
the shot's frames on the edit (`shot`'s `seconds`), not the frames of its
source it touches (`source_seconds`), which are one more where its cut falls
less than half a frame into one: a take cut to those plays a frame longer, and
every later shot moves. The take is
swapped in with the editor's `replace` (`replace_command`), which keeps the
old take, with stems of its own, or the old dialogue and only its effects
(`--keep-dialogue`). The output is asked for at the resolution
tier of the shot's own source, which the shots beside it share, and at the
edit's shape (`tier`, `shape`).

Every command names the project's folder twice: as the directory it runs in,
and as `CUTROOM_HOME`, the folder the `cutroom` wrapper otherwise finds from
the session, so a workspace and an engine run the same lines on the same
files.
"""

from __future__ import annotations

import json
import math
import re
import shlex
from typing import Any

from generation import HAPPY_WAN

# Where the stems of a sound are written, from the project's folder, and the rate and form they are written at
STEMS_FOLDER = "stems"
SAMPLE_RATE = 48000
# The lanes a sound is separated into: the editor's stems (`STEMS` in edit.py)
LANES = ("dialogue", "effects", "music")
# Seed Audio's stem separation, the sound it takes (2 to 360 seconds, wav or mp3, up to 90 MB), and its prompts
STEMS_ENDPOINT = "bytedance/seed-audio-1.5/stem-separation"
STEMS_SECONDS = (2.0, 360.0)
STEMS_BYTES = 90 * 1000 * 1000
STEMS_PROMPTS = {
    False: "Split this audio into separate tracks for speech (every speaker's voice, each on its own track) and sound "
    "effects with ambience, and provide the name and content description for each track.",
    True: "Split this audio into separate tracks for speech (every speaker's voice, each on its own track), sound "
    "effects with ambience, and background music, and provide the name and content description for each track.",
}
# SAM Audio's separation, the fallback, and what it is asked to take out, in order
STEMS_FALLBACK = "fal-ai/sam-audio/separate"
FALLBACK_PROMPTS = {"dialogue": "speech", "music": "music"}
# Words of a Seed Audio stem's `type` that make it dialogue or music; any other is effects
SPOKEN = ("speak", "speech", "voice", "vocal", "dialog", "narrat")
SUNG = ("bgm", "music", "song", "score")
# The endpoint each way of making a shot again runs on
REDO_ENDPOINTS = {
    "change": "alibaba/happy-wan/edit-video",
    "new": HAPPY_WAN,
    "extend": "alibaba/happy-wan/extend-video",
    "between": "alibaba/happy-wan/image-to-video",
}
HOWS = tuple(REDO_ENDPOINTS)
# The ways that take the cast's references, and the kinds of library media they take
REFERENCED = ("change", "new")
REFERENCE_KINDS = ("image", "audio")
# The shortest and longest take a Happy Wan endpoint makes, in whole seconds
TAKE_SECONDS = (2, 45)
# The handle a shot made anew is given beyond its slot, at least, in seconds
HANDLE = 1.0
# How much of the source beyond the shot a `change` sends, at each end, so the edited take has room to trim
CHANGE_PAD = 0.5
# The resolution tiers the endpoints make, by the short side of the frame they fit
TIERS = ((480, "480p"), (720, "720p"), (1080, "1080p"))
# The shapes the endpoints that take one make; another edit's shape follows the pictures sent
SHAPES = ("21:9", "16:9", "4:3", "1:1", "3:4", "9:16")
ADAPTIVE = "adaptive"
# The longest a redo's note on its take is, from its prompt
NOTE_CHARACTERS = 80
# The editor's slug of an edit's name (`slug` in edit.py), and the longest name taken
SLUG = re.compile(r"[^a-z0-9]+")
NAME_CHARACTERS = 64
# The status `extract_lines` stops with for a file that has no sound, apart from those `Agent.file_on_engine` uses
NO_SOUND = 46


def edit_name(given: str) -> str:
    """An edit's name as the editor names its folder: lowercase letters, digits, and dashes.

    Raises:
        ValueError: a name with no letter or digit, a longer one than `NAME_CHARACTERS`, or a glimpse's.
    """
    found = SLUG.sub("-", given.lower()).strip("-")
    if not found or len(found) > NAME_CHARACTERS or found.endswith("-glimpse"):
        raise ValueError(f"{given!r} is no edit's name; cutroom edit lists the edits there are.")
    return found


def cutroom(folder: str, name: str, *arguments: str) -> str:
    """The shell line that runs one `cutroom edit` verb on an edit, in the project's folder."""
    where = shlex.quote(folder)
    return f"cd {where} && CUTROOM_HOME={where} {shlex.join(['cutroom', 'edit', name, *arguments])}"


def show_command(folder: str, name: str) -> str:
    """The edit's timeline, printed as JSON (`show --json`); it changes nothing."""
    return cutroom(folder, name, "show", "--json")


def at_command(folder: str, name: str, seconds: float) -> str:
    """The shot that plays at a time on the edit, printed as JSON (`at`); a time past the end is refused, status 1."""
    return cutroom(folder, name, "at", f"{seconds:.3f}")


def shot_command(folder: str, name: str, n: int, pad: float) -> str:
    """Cut clip `n` out with its frames, `pad` seconds more of its source at each end where there is any (`shot`)."""
    return cutroom(folder, name, "shot", str(n), "--pad", f"{pad:g}")


def replace_command(
    folder: str, name: str, n: int, file: str, cut: tuple[float, float], note: str, keep_dialogue: bool,
    stems: dict[str, str], expected: tuple[str, str] | None = None,
) -> str:
    """Put `file` in clip `n`'s place from source second `cut[0]` to `cut[1]`, keeping the old take (`replace`).

    `stems` are the new take's, by lane; `keep_dialogue` keeps the old take's
    dialogue stem in place of a new one. With `expected`, the editor uses the
    shot id and checks the export token before replacing the take.
    """
    arguments = ["replace", str(n), file, "--in", f"{cut[0]:.3f}", "--out", f"{cut[1]:.3f}", "--note", note]
    if keep_dialogue:
        arguments.append("--keep-dialogue")
    if expected is not None:
        shot, token = expected
        arguments += ["--expect-shot", shot, "--expect", token]
    for lane in LANES:
        if lane in stems and not (keep_dialogue and lane == "dialogue"):
            arguments += [f"--{lane}", stems[lane]]
    return cutroom(folder, name, *arguments)


def glimpse_command(folder: str, name: str) -> str:
    """Make the edit's glimpse, its quick render, from the pieces that changed (`glimpse`)."""
    return cutroom(folder, name, "glimpse")


def printed(output: str) -> dict[str, Any] | None:
    """The JSON object a verb printed on its last line, or nothing where it printed none."""
    lines = output.strip().splitlines()
    try:
        found = json.loads(lines[-1]) if lines else None
    except ValueError:
        return None
    return found if isinstance(found, dict) else None


def refusal(output: str) -> str:
    """What the editor said in refusing, in one line: its last, which is its sentence."""
    lines = [line.strip() for line in output.strip().splitlines() if line.strip()]
    return lines[-1][:300] if lines else "it gave no reason"


def stem_base(given: str) -> str:
    """The name a sound's stems are written under: a file's name without its ending, or a tag without `@`."""
    stem = given.rsplit("/", 1)[-1].lstrip("@")
    stem = stem.rsplit(".", 1)[0] if "." in stem else stem
    return re.sub(r"[^A-Za-z0-9_-]+", "-", stem).strip("-")[:80] or "sound"


def stem_paths(base: str, music: bool) -> dict[str, str]:
    """Where each stem of a sound is written, from the project's folder, by lane."""
    return {lane: f"{STEMS_FOLDER}/{base}-{lane}.wav" for lane in LANES if lane != "music" or music}


def stem_lane(kind: Any, music: bool) -> str:
    """The lane a Seed Audio stem goes to by its `type`: dialogue, music where music was asked for, else effects."""
    said = str(kind).lower()
    if any(word in said for word in SPOKEN):
        return "dialogue"
    if music and any(word in said for word in SUNG):
        return "music"
    return "effects"


def seed_stems(output: Any, music: bool) -> dict[str, list[str]]:
    """The files of Seed Audio's answer by the lane each goes to, in its order."""
    lanes: dict[str, list[str]] = {}
    stems = output.get("stems") if isinstance(output, dict) else None
    for stem in stems if isinstance(stems, list) else []:
        audio = stem.get("audio") if isinstance(stem, dict) else None
        if isinstance(audio, dict) and isinstance(audio.get("url"), str):
            lanes.setdefault(stem_lane(stem.get("type"), music), []).append(audio["url"])
    return lanes


def extract_lines(source: str, out: str) -> list[str]:
    """The lines that write a file's sound as 48 kHz stereo PCM to `out`, then print its length in seconds and its size.

    `source` is quoted as given, from the directory the lines run in. A file
    that was read and has no audio stream stops them with status `NO_SOUND`;
    any other failure stops them with that step's own status and error,
    whether or not `set -e` is on. Errors go to stdout from here on, so that a
    warning cannot follow the two lines `measured` reads off the end.
    """
    target = shlex.quote(out)
    folder = shlex.quote(out.rsplit("/", 1)[0])
    take = shlex.join(
        ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", source, "-vn", "-map", "0:a:0", "-ac", "2", "-ar", str(SAMPLE_RATE),
         "-c:a", "pcm_s16le", out]
    )
    probe = shlex.join(
        ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", source]
    )
    return [
        "exec 2>&1",
        f"mkdir -p {folder} || exit",
        f"streams=$({probe}) || exit",
        f'[ -n "$streams" ] || exit {NO_SOUND}',
        f"{take} || exit",
        f"ffprobe -v error -show_entries format=duration -of csv=p=0 {target} || exit",
        f"stat -c %s {target} || exit",
    ]


def measured(output: str) -> tuple[float, int]:
    """The length in seconds and the size in bytes `extract_lines` printed last.

    Raises:
        ValueError: it printed no such two lines.
    """
    lines = [line.strip() for line in output.strip().splitlines() if line.strip()]
    if len(lines) < 2:
        raise ValueError("no length and size")
    seconds = float(lines[-2])
    if not math.isfinite(seconds) or seconds < 0:
        raise ValueError("no length")
    return seconds, int(lines[-1])


def fetch_lines(url: str, out: str) -> list[str]:
    """The lines that fetch one file to `out` on the machine."""
    return [
        f"mkdir -p {shlex.quote(out.rsplit('/', 1)[0])}",
        shlex.join(["curl", "-fsSL", "--max-time", "600", "-o", out, url]),
    ]


def save_command(folder: str, scratch: str, lanes: dict[str, list[str]], paths: dict[str, str]) -> str:
    """The script that fetches each lane's files from fal and writes each lane as one 48 kHz PCM file at its path.

    A lane of several files (several speakers) is their mix at their own
    levels. A lane with no path is not written. It stops at the first step
    that fails.
    """
    lines = ["set -e", f"cd {shlex.quote(folder)}", f"mkdir -p {shlex.quote(STEMS_FOLDER)}"]
    for lane, urls in lanes.items():
        if lane not in paths or not urls:
            continue
        parts = [f"{scratch}/{lane}-{place}" for place in range(len(urls))]
        for url, part in zip(urls, parts):
            lines += fetch_lines(url, part)
        mixed = ["-filter_complex", f"amix=inputs={len(parts)}:normalize=0:duration=longest"] if len(parts) > 1 else []
        inputs = [word for part in parts for word in ("-i", part)]
        lines.append(shlex.join(
            ["ffmpeg", "-nostdin", "-v", "error", "-y", *inputs, *mixed, "-ac", "2", "-ar", str(SAMPLE_RATE), "-c:a", "pcm_s16le", paths[lane]]
        ))
    return "\n".join(lines)


def tier(size: Any) -> str:
    """The endpoints' resolution tier for a picture of `size` [width, height]: the smallest that fits its short side."""
    short = min(size) if isinstance(size, list) and size and all(isinstance(side, int) for side in size) else 1080
    return next((name for lines, name in TIERS if short <= lines), TIERS[-1][1])


def shape(aspect: Any) -> str:
    """The aspect ratio the endpoints are asked for: the edit's own where they make it, else the pictures' own."""
    return aspect if aspect in SHAPES else ADAPTIVE


def made_seconds(how: str, slot: float) -> int:
    """How many whole seconds a take made anew runs: its slot and a handle for `new`, its slot rounded up for `between`."""
    wanted = math.ceil(slot + (HANDLE if how == "new" else 0.0) - 1e-6)
    return max(TAKE_SECONDS[0], min(TAKE_SECONDS[1], wanted))


def trimmed(how: str, made: float, slot: float, starts_at: float) -> tuple[float, float]:
    """The source seconds of a new take that fill its slot exactly: from `--in` to `--out`.

    A `change` keeps the clip's own timing, so the slot starts where the shot
    started in the cut-out clip (`starts_at`, past its pad). A take made anew
    is centered in what was made, its extra spread over both ends. A take
    shorter than its slot is all of it.
    """
    if how == "change":
        start = min(starts_at, max(0.0, made - slot))
    else:
        start = max(0.0, (made - slot) / 2)
    return round(start, 3), round(start + min(slot, made - start), 3)


def join_command(folder: str, first: str, then: str, out: str, size: list[int], fps: str) -> str:
    """The script that joins a shot's clip and the segment that extends it into one file, then prints its length.

    Each is fitted to the clip's `size` and rate, and given silence where it
    has no sound, since the join takes a picture and a sound from each; the
    result is encoded once as H.264 and AAC.
    """
    width, height = size
    fit = f"scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps},format=yuv420p"
    sound = "aresample=48000,aformat=channel_layouts=stereo"
    quiet = "anullsrc=r=48000:cl=stereo,atrim=duration="
    graph = f'[0:v]{fit}[v0];[1:v]{fit}[v1];$a0;$a1;[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]'
    encode = ["-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p",
              "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", out]
    return "\n".join(
        [
            "set -e",
            f"cd {shlex.quote(folder)}",
            'heard() { ffprobe -v error -select_streams a:0 -show_entries stream=codec_type -of csv=p=0 "$1" | grep -q audio; }',
            'length() { ffprobe -v error -show_entries format=duration -of csv=p=0 "$1"; }',
            f"if heard {shlex.quote(first)}; then a0='[0:a]{sound}[a0]'; else a0=\"{quiet}$(length {shlex.quote(first)})[a0]\"; fi",
            f"if heard {shlex.quote(then)}; then a1='[1:a]{sound}[a1]'; else a1=\"{quiet}$(length {shlex.quote(then)})[a1]\"; fi",
            f'ffmpeg -nostdin -v error -y -i {shlex.quote(first)} -i {shlex.quote(then)} -filter_complex "{graph}" {shlex.join(encode)}',
            f"length {shlex.quote(out)}",
        ]
    )


def redo_note(how: str, prompt: str) -> str:
    """The note the new take carries in the editor: how it was made, and the start of what was asked."""
    return f"{how}: {' '.join(prompt.split())}"[:NOTE_CHARACTERS]


def take_command(folder: str, url: str, take: str) -> str:
    """The script that fetches a new take from fal to `take`, from the project's folder, then prints its length in seconds."""
    return "\n".join(
        ["set -e", f"cd {shlex.quote(folder)}", *fetch_lines(url, take), f"ffprobe -v error -show_entries format=duration -of csv=p=0 {shlex.quote(take)}"]
    )


def extended_command(folder: str, url: str, segment: str, clip: str, take: str, size: list[int], fps: str) -> str:
    """The script that fetches the segment extending a shot to `segment` and joins it after the shot's `clip` as `take`, then prints its length."""
    return "\n".join(["set -e", *fetch_lines(url, segment), join_command(folder, clip, segment, take, size, fps)])


def length_of(output: str) -> float:
    """The length in seconds a script printed on its last line.

    Raises:
        ValueError: it printed no length.
    """
    lines = output.strip().splitlines()
    seconds = float(lines[-1]) if lines else math.nan
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError("no length")
    return seconds


def replace_line(name: str, n: int, file: str, cut: tuple[float, float]) -> str:
    """The editor's command that swaps a take in by hand, for a failure after the take was made to name."""
    return shlex.join(["cutroom", "edit", name, "replace", str(n), file, "--in", f"{cut[0]:.3f}", "--out", f"{cut[1]:.3f}"])
