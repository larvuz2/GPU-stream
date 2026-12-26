# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The board a film made with Kling opens on, given time of its own and cut off the finished file.

Kling 4.5's reference endpoint opens every film on all its reference pictures
side by side, as the very first frames, and no wording of the prompt prevents
it. Asking for the board does work: the call is sent longer by the board's
time (`lead`), the prompt says that time is the board, counts it among the
shots, and says that a hard cut follows (`led`), and the finished film is cut
at the first frame that is no longer the board (`trimmed`). The cut falls on
the exact frame, so what the person gets is the film they asked for, at the
length they asked for, less whatever a board that ran over took from it.

The film's own times move past the board with it. A shot's time is its
bracketed span, and the seconds written inside a shot's line or its sound count
from that shot's start, so they stay. The music and lighting paragraphs of the
timed family have no spans: they name moments of the whole take in words ("At
29 s:", "from 14 to 21 seconds"), which move too (`moment_later`), in those two
sections and no other. A moment is a range with its unit that opens a clause,
a single number with its unit that opens one ending in a colon or a comma, or
either following a word such as "at", "from", or "between"; after "at", "from",
"by", or "until" the unit may be left out before punctuation. A length ("for 2
s", "2 s later", "2 to 3 s of silence", "90 bpm") names no moment, and neither
does a number past the take's length.

`led` rewrites a submission only (`generation.Fal.submit` is its one caller),
so every prompt, record, length, and card elsewhere stays in the film's own
time; the board's seconds appear only in what is charged.

The cut is found by comparing each of the first frames with the first one, as
48 by 48 gray (`cut_time`). The board holds still (under 1 of 255 of
difference) and the film's first frame differs from it by far more, so a jump
after nothing but still frames is where the board ends. With two pictures or
more that holds wherever the jump comes in the frames looked at, since a board
can run seconds over. One picture of a place is the film's own first view,
where no jump marks the board's end and the first one may be the film's own
cut, so there a jump counts only soon after the asked time. A film that holds
still for the asked time with no jump that counts loses the asked seconds. A
film that moves from its start has no board (a take that continues from a
frame), and nothing is cut: a jump after moving frames is one of the film's
own cuts. The file Kling makes has one keyframe, at its start, so
a film that is cut is encoded again from the cut rather than copied, with the
frame size, rate, and sound kept, and a 20 ms fade-in over the sound's first
samples so the cut does not click.

The file is one a model made, so ffmpeg parses it as `look` parses one
(`looking.py`): in a directory made for it, by a child that is not the
worker's user, with an empty environment, reading files and nothing over the
network, for a bounded time, a frame over `thumbs.MAX_PIXELS` declined before
it is decoded, and nothing written past `CUT_BYTES`.
"""

from __future__ import annotations

import re
import shutil
from typing import Any

from fitting import FIT_SECONDS, limited
from looking import LOOK_SECONDS, SOURCE, NoPicture, holding, run
from thumbs import MAX_PIXELS

# The longest film a board's time is added to: Kling makes no more
LONGEST = 45
# The length a call with none is taken to be, which is Kling's own default
UNSTATED = 10
# How far past the asked board the cut is looked for, in seconds
SEARCHED = 5
# The side of the gray frames compared; the mean difference from the first frame, of 255, past which one is not the
# board, and up to which frames are the board holding still; and how long past the asked time one picture's board may end
SIDE = 48
CUT_DIFFERENCE = 12
STILL_DIFFERENCE = 1.5
LATE_SECONDS = 1.5
# How near the asked time a frame may be and still be left out of what has to hold still: the last frame or two of a
# board already blend into what follows
MARGIN_SECONDS = 0.05
# The sound's fade-in at the cut, in seconds
FADE_SECONDS = 0.02
# The most the trimmed film may come to; storage's own cap is fitted afterwards (`fitting.fit`)
CUT_BYTES = 512 * 1024 * 1024
FRAMES, TIMES, CUT = "frames.gray", "times.txt", "cut.mp4"

# A time span as prompts write it, in brackets or parentheses: `[0-3s]`, `(0-3 s)`, `[2.5-6s]`
SPAN = re.compile(r"([\[(])(\d+(?:\.\d+)?)(\s*[-–]\s*)(\d+(?:\.\d+)?)(\s*s)([\])])")
# The header of the timed family's prompt (`takes.TimedFamily`): `[TITLE - 15s - 4 SHOTS]`
HEADER = re.compile(r"\A(\[[^\n]* - )(\d+(?:\.\d+)?)s - (\d+) SHOTS?\]")
SHOTS = re.compile(r"^SHOTS\n", re.MULTILINE)
SOUND = re.compile(r"^SOUND\n", re.MULTILINE)
# The sections of that prompt whose words name moments of the whole take, each to the next heading
BY_THE_SECOND = re.compile(r"^((?:MUSIC|LIGHTING)\n)(.*?)(?=\n\n[A-Z]{4,}\n|\Z)", re.MULTILINE | re.DOTALL)
NUMBER = r"\d+(?:\.\d+)?(?![.:]?\d)"
# A dash after the unit ties it to a word ("a 2 s-long hold"), unless a number follows ("3s-10s")
UNIT = r"\s?(?:seconds?|secs?|s)\b(?!-(?!\d))"
# What follows a range that opens a clause and says how long rather than when
HOW_LONG = re.compile(r"[^\S\n]*(?:[.\n]|\Z|(?:of|long|later|earlier|after|before|each|apart|per|in|at)\b)", re.IGNORECASE)
# A number or a range that may name a moment, with what leads to it: "between", another such word, or a clause's start.
# A "to" that is the middle of a range ("every 2 to 3 seconds") or of "up to" leads to nothing. The space after a clause's
# start stays on its line, so that a text of empty lines is read in linear time
MOMENT = re.compile(
    r"(?P<lead>(?P<between>\bbetween\s+)|(?P<word>\b(?:at|from|by|until|before|after|around|near|through|"
    r"(?<!\d\s)(?<!\ds\s)(?<!\d\ss\s)(?<!\bup\s)to)\s+)|(?:^|[.;:!?,(—])[^\S\n]*)"
    rf"(?P<first>{NUMBER})(?P<unit>{UNIT})?"
    rf"(?:(?P<joint>(?(between)\s+and\s+|(?:\s+to\s+|\s*[-–]\s*)))(?P<second>{NUMBER})(?P<last>{UNIT})?)?",
    re.IGNORECASE | re.MULTILINE,
)


class Uncut(Exception):
    """Why a film could not be cut at the end of its board, in words for the log."""


def lead(pictures: int) -> int:
    """The seconds of board a film of this many reference pictures opens with: none, 1 up to 6, and 2 past that."""
    if pictures <= 0:
        return 0
    return 1 if pictures <= 6 else 2


def said(value: float) -> str:
    """A time as a prompt writes it: whole seconds without a decimal."""
    return f"{round(value, 2):g}"


def later(text: str, seconds: int) -> str:
    """A text with every bracketed time span in it moved `seconds` later, its punctuation as it was."""
    return SPAN.sub(
        lambda found: f"{found[1]}{said(float(found[2]) + seconds)}{found[3]}{said(float(found[4]) + seconds)}{found[5]}{found[6]}",
        text,
    )


def moment_later(found: re.Match[str], seconds: int, length: float) -> str:
    """What `MOMENT` found, moved `seconds` later where it names a moment of a take of `length` seconds, else as it was.

    A range that opens a clause, other than in parentheses, needs no colon or
    comma after it: it is a moment unless what follows says it is a length
    (`HOW_LONG`).
    """
    numbers = [found[name] for name in ("first", "second") if found[name]]
    unit = found["last"] if found["second"] else found["unit"]
    after = found.string[found.end():]
    if found["word"]:
        word = found["word"].strip().lower()
        named = not re.match(r"\s*(?:later|earlier|long|of)\b", after) if unit else (
            word in ("at", "from", "by", "until") and (not after or after[0] in ".,;:!?)")
        )
    else:
        opening = found["second"] is not None and not found["lead"].startswith("(") and not HOW_LONG.match(after)
        named = unit is not None and (found["between"] is not None or after.startswith((":", ",")) or opening)
    if not named or any(float(number) > length for number in numbers):
        return found[0]
    moved = [said(float(number) + seconds) for number in numbers]
    text = f"{found['lead']}{moved[0]}{found['unit'] or ''}"
    return text if len(moved) == 1 else f"{text}{found['joint']}{moved[1]}{found['last'] or ''}"


def prompted(prompt: str, seconds: int) -> str:
    """A prompt whose first `seconds` are the board, and whose own times are moved past them.

    A prompt of the timed family gets the board as shot 0 of its shot list,
    its header's length and count of shots take the board in, its sound list,
    where it has one, opens on the board's silence, and the moments its music
    and lighting paragraphs name move with the shots (`moment_later`): a board
    left out of the count runs on, for up to three seconds. Any other prompt gets the
    board as a first paragraph.
    """
    board = f"[0-{seconds}s] The board: the reference pictures side by side, perfectly still, silent. At {seconds}s a hard cut, full frame, to"
    header = HEADER.match(prompt)
    if header is not None and SHOTS.search(prompt):
        shifted = BY_THE_SECOND.sub(
            lambda section: section[1] + MOMENT.sub(lambda found: moment_later(found, seconds, float(header[2])), section[2]),
            later(prompt, seconds),
        )
        counted = f"{header[1]}{said(float(header[2]) + seconds)}s - {int(header[3]) + 1} SHOTS]"
        shifted = HEADER.sub(lambda found: counted, shifted, count=1)
        shifted = SOUND.sub(lambda found: f"{found[0]}[0-{seconds}s] Silence.\n", shifted, count=1)
        line = f"0. {board} shot 1; the board is never seen again.\n"
        return SHOTS.sub(lambda found: found[0] + line, shifted, count=1)
    return f"{board} the film; the board is never seen again.\n\n{later(prompt, seconds)}"


def longer(duration: Any, seconds: int) -> Any:
    """A call's length with `seconds` added, at most `LONGEST`, as the type it came in; a missing one counts as `UNSTATED`."""
    if duration is None:
        return min(LONGEST, UNSTATED + seconds)
    if isinstance(duration, str):
        found = re.fullmatch(r"(\d+)(\D*)", duration.strip())
        return f"{min(LONGEST, int(found[1]) + seconds)}{found[2]}" if found else duration
    return min(LONGEST, duration + seconds)


def led(arguments: dict[str, Any]) -> dict[str, Any]:
    """A copy of a reference call's input with its prompt and duration given the board's time.

    An input with no reference picture has no board and comes back unchanged.
    """
    seconds = lead(len(arguments.get("image_urls") or ()))
    if not seconds:
        return dict(arguments)
    return {
        **arguments,
        "prompt": prompted(str(arguments.get("prompt") or ""), seconds),
        "duration": longer(arguments.get("duration"), seconds),
    }


def decode_command(ffmpeg: str, seconds: int) -> list[str]:
    """The decode of the opening of the film held as `SOURCE` into small gray `FRAMES`, their times written to `TIMES`."""
    # `signalstats` and `metadata` only write each frame's time; the gray comes after them, since `signalstats` takes no gray
    frames = f"scale={SIDE}:{SIDE}:flags=area,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file={TIMES},format=gray"
    return [
        ffmpeg, "-nostdin", "-loglevel", "error", "-protocol_whitelist", "file", "-y", "-max_pixels", str(MAX_PIXELS),
        "-t", str(seconds + SEARCHED), "-i", SOURCE, "-map", "0:v:0", "-an", "-vf", frames, "-fps_mode", "passthrough",
        "-f", "rawvideo", FRAMES,
    ]


def cut_command(ffmpeg: str, at: float) -> list[str]:
    """The encode of the film held as `SOURCE` from `at` seconds on, into `CUT`."""
    return [
        ffmpeg, "-nostdin", "-loglevel", "error", "-protocol_whitelist", "file", "-y", "-max_pixels", str(MAX_PIXELS),
        "-ss", f"{at:.6f}", "-i", SOURCE, "-map", "0:v:0", "-map", "0:a:0?",
        "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", "-fps_mode", "passthrough",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p",
        "-af", f"afade=t=in:d={FADE_SECONDS}", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", CUT,
    ]


def cut_time(frames: bytes, times: list[float], pictures: int) -> float:
    """Where the board of this many reference pictures ends, in seconds from the film's start, or 0 for a film that shows none.

    In this order: the first frame past `CUT_DIFFERENCE`, where every frame
    before it holds still and, with one picture, it comes no later than the
    asked seconds (`lead`) + `LATE_SECONDS`; else the asked seconds, where
    they hold still; else nothing.
    """
    seconds = lead(pictures)
    size = SIDE * SIDE
    first = frames[:size]
    differences = []
    for number in range(min(len(times), len(frames) // size)):
        frame = frames[number * size:(number + 1) * size]
        differences.append(sum(abs(a - b) for a, b in zip(frame, first)) / size)
    at = [time - times[0] for time in times[:len(differences)]]
    jump = next((number for number, difference in enumerate(differences) if difference > CUT_DIFFERENCE), None)
    if jump is not None and max(differences[:jump]) <= STILL_DIFFERENCE and (pictures > 1 or at[jump] <= seconds + LATE_SECONDS):
        # A millisecond early, so a time printed rounded up cannot drop the frame it names
        return max(0.0, at[jump] - 0.001)
    if all(difference <= STILL_DIFFERENCE for time, difference in zip(at, differences) if time < seconds - MARGIN_SECONDS):
        return float(seconds)
    return 0.0


def trimmed(data: bytes, pictures: int) -> tuple[bytes, float]:
    """The film from its first frame after the board of this many pictures, and by how many seconds that board ran over.

    A film that shows no board comes back as it was. The seconds are those cut
    past the asked ones (`lead`), which the film is shorter by than asked.

    Raises:
        Uncut: The machine has no ffmpeg or no account to run it as, ffmpeg could not read or
            encode the file, or it took too long.
    """
    seconds = lead(pictures)
    if not seconds:
        return data, 0.0
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        raise Uncut("this machine has no ffmpeg")
    try:
        with holding(data) as folder:
            ran = run(folder, decode_command(ffmpeg, seconds), LOOK_SECONDS)
            frames, times = folder / FRAMES, folder / TIMES
            if ran.returncode != 0 or not frames.is_file() or frames.is_symlink() or not times.is_file() or times.is_symlink():
                raise Uncut(ran.stderr.strip()[-300:] or "its frames could not be read")
            stamps = [float(at) for at in re.findall(r"pts_time:(-?[0-9.]+)", times.read_text(errors="replace"))]
            if not stamps:
                raise Uncut("its frames could not be read")
            at = cut_time(frames.read_bytes(), stamps, pictures)
            if at <= 0:
                return data, 0.0
            ran = run(folder, limited(cut_command(ffmpeg, at), CUT_BYTES), FIT_SECONDS)
            out = folder / CUT
            if ran.returncode != 0 or not out.is_file() or out.is_symlink() or not out.stat().st_size:
                raise Uncut(ran.stderr.strip()[-300:] or "ffmpeg made nothing of it")
            return out.read_bytes(), max(0.0, at - seconds)
    except NoPicture as reason:
        raise Uncut(str(reason)) from None
    except OSError as error:
        raise Uncut(str(error)) from None
