# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Make a film drawn by C++ code in one of the C++ 3D Styles: find a style, take its source, proof it, render it.

    cutroom codefilm find WORDS... [--simple]       up to three styles for a look
    cutroom codefilm show N                         one style's recipe: form, surface, light, motion, the check frame
    cutroom codefilm code N                         where its C++ starts, what to keep and what to change
    cutroom codefilm extract N [--name NAME]        its working C++ into codefilm/NAME, to adapt
    cutroom codefilm proof DIR [--at 0,72,143] [--width 512] [--height N]
                                                    chosen frames as pictures, and DIR/out/proof.jpg of them
    cutroom codefilm render DIR [--width 1024] [--height N] [--start 0] [--frames 144]
                                [--solo shot.cpp] [--name NAME] [--cover-frame N] [--jobs N]
                                                    DIR/out/NAME.mp4, its cover NAME.jpg, and NAME-sheet.jpg

The library is petergpt/cpp-3d-styles (MIT): 630 numbered styles, each a
recipe and a C++20 program that draws a silent six-second study, 144
frames at 24 fps, 1024x576 at its stock size. The image holds it at
`CODEFILM_LIBRARY` (/opt/cutroom/code-film), with its license, and these
commands run its own lookup script there (`scripts/styles.py`), so `find`,
`show`, `code`, and `extract` answer exactly as upstream's do. `extract`
writes into the project folder, never into the library.

An extracted style is a folder with `run.sh`, `recipe.json`, `README.md`,
`reference.webp` (the reviewed still), and `src/<unit>/`, the C++ and its
`build.sh`. Its program is `render LETTER WIDTH HEIGHT FIRST COUNT` (the
letter of the take it draws), which writes COUNT packed RGB frames to its
standard output; a program of your own in `--solo shot.cpp` takes the same
arguments without the letter, compiled against the unit's headers. Both are
what upstream's printer runs; this command runs them differently in one way:

- **Every core at once.** A study draws one frame at a time on one core,
  and a frame takes 0.5 to 3 s at the stock size. `render` builds the
  program once, splits the frames into short runs, draws and encodes up to
  `--jobs` runs side by side (every core by default), and joins the parts
  without encoding them again: the same frames and the same encoder settings
  as upstream's printer (x264, film tune, CRF 17, a key frame a second,
  BT.709), in a fraction of the time.
- **A film opens lit.** The first frame's brightness is measured, and a
  film whose first frame is near black (mean below `DARK_OPENING` of 255)
  is written but the command fails, naming it: start later or light the
  opening, since a video never opens on black.
- **What you look at.** The cover is the recipe's check frame where it is in
  the range (the frame the style is judged by), or the middle frame, or
  `--cover-frame`. The sheet is twelve frames evenly spaced, four across,
  read left to right and down, for `preview` with `look`.

`proof` builds the program and draws only the frames named, at a small
width, for checking a change before any film is rendered. Without `--height`
widths are divisible by 32, and the height follows 16:9 as upstream's printer
has it. With `--height` a film has any even size, a phone's 1080x1920 among
them: the study draws the whole tall picture, at the next width divisible by
32, since some studies draw no other, and the film is its middle (`trim`).
Prints what was written, the time it took, and the facts of the film.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Sequence

from common import tool

LIBRARY = Path(os.environ.get("CODEFILM_LIBRARY", "/opt/cutroom/code-film"))
# Where `extract` writes, under the project folder
WORK = Path("codefilm")
FPS = 24
STUDY_FRAMES = 144
# A first frame darker than this mean (of 255) is near black
DARK_OPENING = 24.0
# The frames a run of the renderer draws: short enough that the slow stretches of a study, where it takes
# more exposures a frame, spread over every core, and long enough that building the scene once a run is
# a small part of it; shorter where that leaves a core idle
RUN_FRAMES = 12
# Upstream's printer's encoder settings for a study's film. The frames carry the BT.709 tags too
# (`setparams`): the image's FFmpeg 8 writes unknown primaries and transfer from the output options alone
ENCODE = [
    "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,"
    "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709",
    "-c:v", "libx264", "-threads", "1", "-tune", "film", "-preset", "fast", "-crf", "17", "-g", str(FPS),
    "-colorspace", "bt709", "-color_trc", "bt709", "-color_primaries", "bt709",
]  # fmt: skip
SHEET_FRAMES = 12


def styles(arguments: Sequence[str]) -> int:
    """Run upstream's lookup script with `arguments`, its output passed through; its exit status."""
    script = LIBRARY / "scripts" / "styles.py"
    if not script.is_file():
        sys.exit(f"The C++ 3D Styles library is not at {LIBRARY}; set CODEFILM_LIBRARY to where it is.")
    return subprocess.run([sys.executable, "-I", str(script), *arguments], check=False).returncode


def slug(text: str) -> str:
    """A folder name from a style's name: lowercase words joined by hyphens."""
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40] or "style"


def style_name(number: str) -> str:
    """The name of style `number`, read from its recipe."""
    recipe = LIBRARY / "library" / "recipes" / f"{int(number)}.json"
    if not recipe.is_file():
        sys.exit(f"There is no style {number}; the styles are numbered 1 to 630.")
    return json.loads(recipe.read_text(encoding="utf-8"))["style"]


def study_code(folder: Path) -> str:
    """The take an extracted style draws, such as `126c`, read from its `run.sh`."""
    run_sh = folder / "run.sh"
    if not run_sh.is_file():
        sys.exit(f"{folder} has no run.sh: give the folder `cutroom codefilm extract` wrote.")
    found = re.search(r"tools/[\w.]+\.py (\d{1,3}[a-d])\b", run_sh.read_text(encoding="utf-8"))
    if not found:
        sys.exit(f"{run_sh} names no take; it is not a folder `extract` wrote.")
    return found[1]


def frame_size(width: int, height: int | None = None) -> tuple[int, int]:
    """The film's size: with no `height`, a width divisible by 32 and the 16:9 height upstream's printer gives it."""
    if height is not None:
        if min(width, height) < 64 or width % 2 or height % 2:
            sys.exit("Choose an even width and height of at least 64, such as 1080 and 1920.")
        return width, height
    if width < 64 or width % 32:
        sys.exit("Choose a width divisible by 32 and at least 64, such as 512, 1024, or 1920, or give a --height too.")
    return width, width * 9 // 16


def drawn_width(width: int) -> int:
    """The width a study draws for a film of `width`: the next one divisible by 32."""
    return -(-width // 32) * 32


def trim(width: int, height: int) -> str:
    """The FFmpeg filter that takes a film's middle from the wider picture drawn for it."""
    return f"crop={width}:{height}"


def build(folder: Path, code: str, solo: Path | None) -> list[str]:
    """Compile the study's program, or `solo` against its headers; the command that draws frames, before its sizes.

    The study builds with its own `build.sh`, which names its compiler
    flags; a solo program builds as upstream's printer builds one, clang++
    at -O3 and C++20, with the unit's folder on the include path.
    """
    unit = folder / "src" / code[:-1]
    if solo is None:
        done = subprocess.run(["bash", "build.sh"], cwd=unit, check=False, capture_output=True, text=True)
        if done.returncode or not (unit / "render").is_file():
            sys.exit(f"The C++ did not build:\n{(done.stderr or done.stdout)[-3000:]}")
        return [str((unit / "render").resolve()), code[-1]]
    source = solo if solo.is_absolute() else folder / solo
    if source.suffix.lower() not in (".cc", ".cpp", ".cxx") or not source.is_file():
        sys.exit(f"{source} is not a C++ file in the folder.")
    binary = unit / "scratch" / f"{source.stem}-solo"
    binary.parent.mkdir(parents=True, exist_ok=True)
    done = subprocess.run(
        [tool("clang++"), "-O3", "-std=c++20", "-I", str(unit), str(source), "-o", str(binary)],
        check=False, capture_output=True, text=True,
    )  # fmt: skip
    if done.returncode:
        sys.exit(f"{source.name} did not build:\n{done.stderr[-3000:]}")
    return [str(binary.resolve())]


def runs(start: int, frames: int, size: int = RUN_FRAMES) -> list[tuple[int, int]]:
    """`frames` frames from `start` as consecutive runs of at most `size`: each run's first frame and count."""
    return [(first, min(size, start + frames - first)) for first in range(start, start + frames, size)]


def draw(program: list[str], unit: Path, width: int, height: int, first: int, count: int, out: Path) -> None:
    """Draw frames `first` to `first + count` and encode them as one part of the film, at `out`."""
    drawn = drawn_width(width)
    flag, colors, *encode = ENCODE
    with subprocess.Popen(
        [*program, str(drawn), str(height), str(first), str(count)], cwd=unit, stdout=subprocess.PIPE
    ) as renderer:
        encoder = subprocess.run(
            [
                tool("ffmpeg"), "-hide_banner", "-nostdin", "-loglevel", "error", "-y",
                "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{drawn}x{height}", "-framerate", str(FPS),
                "-i", "pipe:0", "-an", flag, f"{trim(width, height)},{colors}", *encode, str(out),
            ],
            stdin=renderer.stdout, check=False, capture_output=True, text=True,
        )  # fmt: skip
        assert renderer.stdout is not None
        renderer.stdout.close()
        status = renderer.wait()
    if status or encoder.returncode:
        raise RuntimeError(f"frames {first}-{first + count - 1}: C++ status {status}, FFmpeg {encoder.stderr[-400:]}")


def frame_at(video: Path, frame: int, out: Path) -> None:
    """Write frame `frame` of `video` as a picture at `out`."""
    subprocess.run(
        [tool("ffmpeg"), "-v", "error", "-y", "-i", str(video), "-vf", f"select=eq(n\\,{frame})", "-frames:v", "1",
         "-q:v", "3", str(out)],
        check=True,
    )  # fmt: skip


def brightness(video: Path) -> float:
    """The mean brightness of the first frame of `video`, 0 to 255."""
    gray = subprocess.run(
        [tool("ffmpeg"), "-v", "error", "-i", str(video), "-frames:v", "1", "-vf", "format=gray,scale=64:36",
         "-f", "rawvideo", "-"],
        check=True, capture_output=True,
    ).stdout  # fmt: skip
    return sum(gray) / max(1, len(gray))


def sheet(video: Path, frames: int, out: Path) -> None:
    """Twelve evenly spaced frames of `video`, four across, at `out`."""
    every = max(1, frames // SHEET_FRAMES)
    subprocess.run(
        [tool("ffmpeg"), "-v", "error", "-y", "-i", str(video),
         "-vf", f"select=not(mod(n\\,{every})),scale=480:-2,tile=4x3:padding=4", "-frames:v", "1", "-q:v", "3",
         str(out)],
        check=True,
    )  # fmt: skip


def facts(video: Path) -> dict[str, Any]:
    """The video stream's size, rate, frame count, and length, as ffprobe reads them."""
    info = json.loads(
        subprocess.run(
            [tool("ffprobe"), "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
             "stream=width,height,r_frame_rate,nb_read_packets,codec_name,pix_fmt,color_primaries:format=duration", "-of", "json",
             str(video)],
            check=True, capture_output=True, text=True,
        ).stdout
    )  # fmt: skip
    stream = info["streams"][0]
    return {
        "width": stream["width"], "height": stream["height"], "rate": stream["r_frame_rate"],
        "frames": int(stream.get("nb_read_packets", 0)), "seconds": round(float(info["format"]["duration"]), 3),
        "codec": stream["codec_name"], "pix_fmt": stream["pix_fmt"], "primaries": stream.get("color_primaries"), "bytes": video.stat().st_size,
    }  # fmt: skip


def cover_frame(folder: Path, start: int, frames: int, chosen: int | None) -> int:
    """The frame of the film its cover is taken from, counted from the film's first frame.

    `chosen` where given; else the recipe's check frame where the film
    holds it, the frame the style is judged by; else the middle.
    """
    if chosen is not None:
        if not start <= chosen < start + frames:
            sys.exit(f"--cover-frame {chosen} is not among the frames rendered, {start} to {start + frames - 1}.")
        return chosen - start
    recipe = folder / "recipe.json"
    check = json.loads(recipe.read_text(encoding="utf-8"))["recipe"].get("frame") if recipe.is_file() else None
    if isinstance(check, int) and start <= check < start + frames:
        return check - start
    return frames // 2


def render(args: argparse.Namespace) -> int:
    """Render a film of an extracted style on every core, with its cover and its sheet; the exit status."""
    folder = Path(args.dir)
    code = study_code(folder)
    width, height = frame_size(args.width, args.height)
    if args.start < 0 or args.frames < 1:
        sys.exit("Use a start of 0 or more and at least one frame.")
    if args.solo is None and args.start + args.frames > STUDY_FRAMES:
        sys.exit(f"A study draws frames 0 to {STUDY_FRAMES - 1}; a longer timeline is a --solo program of your own.")
    name = args.name or (Path(args.solo).stem if args.solo else code)
    if not re.fullmatch(r"[\w.-]+", name):
        sys.exit("Use a --name of letters, digits, '.', '_' and '-'.")
    began = time.monotonic()
    program = build(folder, code, Path(args.solo) if args.solo else None)
    built = time.monotonic() - began
    out = folder / "out"
    out.mkdir(exist_ok=True)
    film = out / f"{name}.mp4"
    cores = max(1, args.jobs or os.cpu_count() or 1)
    parts = runs(args.start, args.frames, max(1, min(RUN_FRAMES, -(-args.frames // cores))))
    jobs = min(cores, len(parts))
    unit = folder / "src" / code[:-1]
    with tempfile.TemporaryDirectory(dir=out, prefix=".render-") as temporary:
        work = Path(temporary)
        files = [work / f"part{index:04d}.mp4" for index in range(len(parts))]
        try:
            with ThreadPoolExecutor(jobs) as pool:
                list(pool.map(lambda job: draw(program, unit, width, height, *job[0], job[1]), zip(parts, files)))
        except RuntimeError as failure:
            sys.exit(f"The render failed at {failure}")
        listing = work / "parts.txt"
        listing.write_text("".join(f"file '{part.name}'\n" for part in files))
        joined = work / "film.mp4"
        subprocess.run(
            [tool("ffmpeg"), "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy",
             "-movflags", "+faststart", "-metadata", f"title={name}", str(joined)],
            check=True,
        )  # fmt: skip
        joined.replace(film)
    made = facts(film)
    if (made["frames"], made["rate"], made["width"], made["height"]) != (args.frames, f"{FPS}/1", width, height):
        sys.exit(f"{film} came out as {made}, not {args.frames} frames at {FPS} fps and {width}x{height}.")
    cover = out / f"{name}.jpg"
    frame_at(film, cover_frame(folder, args.start, args.frames, args.cover_frame), cover)
    contact = out / f"{name}-sheet.jpg"
    sheet(film, args.frames, contact)
    seconds = time.monotonic() - began
    opening = brightness(film)
    print(
        f"{film}: {width}x{height}, {args.frames} frames ({args.start} to {args.start + args.frames - 1}) at {FPS} fps, "
        f"{made['seconds']} s, {made['bytes'] / 1e6:.1f} MB; built in {built:.1f} s, drawn on {jobs} cores in "
        f"{seconds - built:.1f} s ({(seconds - built) / args.frames:.2f} s a frame), {seconds:.1f} s in all"
    )
    print(f"cover: {cover}\nsheet: {contact} (every {max(1, args.frames // SHEET_FRAMES)} frames, left to right, down)")
    print(f"first frame: brightness {opening:.0f} of 255")
    if opening < DARK_OPENING:
        print(
            f"The first frame is near black (brightness {opening:.0f}): a video never opens on black. Start later "
            "(--start) or light the opening in the C++, and render again.",
            file=sys.stderr,
        )
        return 1
    return 0


def proof(args: argparse.Namespace) -> int:
    """Draw the frames `--at` names as pictures, and one sheet of them; the exit status."""
    folder = Path(args.dir)
    code = study_code(folder)
    width, height = frame_size(args.width, args.height)
    if not re.fullmatch(r"\d+(,\d+)*", args.at):
        sys.exit("Use --at with frame numbers, such as 0,72,143.")
    wanted = [int(frame) for frame in args.at.split(",")]
    if args.solo is None and max(wanted) >= STUDY_FRAMES:
        sys.exit(f"A study's frames run from 0 to {STUDY_FRAMES - 1}.")
    began = time.monotonic()
    program = build(folder, code, Path(args.solo) if args.solo else None)
    out = folder / "out"
    out.mkdir(exist_ok=True)
    unit = folder / "src" / code[:-1]
    drawn = drawn_width(width)

    def one(frame: int) -> Path:
        picture = out / f"proof-{frame:03d}.png"
        pixels = subprocess.run(
            [*program, str(drawn), str(height), str(frame), "1"], cwd=unit, check=True, capture_output=True
        ).stdout
        if len(pixels) != drawn * height * 3:
            raise RuntimeError(f"frame {frame} came out as {len(pixels)} bytes, not {drawn * height * 3}")
        subprocess.run(
            [tool("ffmpeg"), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{drawn}x{height}",
             "-i", "pipe:0", "-vf", trim(width, height), "-frames:v", "1", str(picture)],
            input=pixels, check=True,
        )  # fmt: skip
        return picture

    try:
        with ThreadPoolExecutor(max(1, min(args.jobs or os.cpu_count() or 1, len(wanted)))) as pool:
            pictures = list(pool.map(one, wanted))
    except (RuntimeError, subprocess.CalledProcessError) as failure:
        sys.exit(f"The proof failed: {failure}")
    across = min(3, len(pictures))
    down = -(-len(pictures) // across)
    contact = out / "proof.jpg"
    subprocess.run(
        [tool("ffmpeg"), "-v", "error", "-y", *sum((["-i", str(p)] for p in pictures), []),
         "-filter_complex", "".join(f"[{i}]" for i in range(len(pictures)))
         + f"concat=n={len(pictures)}:v=1,tile={across}x{down}:padding=4", "-frames:v", "1", "-q:v", "3", str(contact)],
        check=True,
    )  # fmt: skip
    print(f"{contact}: frames {args.at}, {across} across, at {width}x{height}, in {time.monotonic() - began:.1f} s")
    for picture in pictures:
        print(picture)
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Parse the command line and run one verb; the exit status."""
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    verbs = ap.add_subparsers(dest="verb", required=True)
    find = verbs.add_parser("find", help="up to three styles for a look")
    find.add_argument("words", nargs="+")
    find.add_argument("--simple", action="store_true", help="one clear visual idea, restrained staging")
    for verb, said in (("show", "one style's recipe"), ("code", "where its C++ starts and what to keep and change")):
        verbs.add_parser(verb, help=said).add_argument("number")
    extract = verbs.add_parser("extract", help="a style's working C++ into codefilm/NAME")
    extract.add_argument("number")
    extract.add_argument("--name", help="the folder's name under codefilm/ (default: the number and the style's name)")
    extract.add_argument("--new-subject", action="store_true", help="the style's second example, where it has one")
    for verb in ("proof", "render"):
        one = verbs.add_parser(verb)
        one.add_argument("dir", help="the folder extract wrote, such as codefilm/503-wet-streets-at-night")
        one.add_argument("--solo", help="a C++20 program of your own in the folder, drawn instead of the study")
        one.add_argument("--height", type=int, help="the film's height, for another shape than 16:9, such as 1920 at a width of 1080")
        one.add_argument("--jobs", type=int, help="runs drawn side by side (default: every core)")
    verbs.choices["proof"].add_argument("--at", default="0,72,143", help="frames to draw, such as 0,72,143")
    verbs.choices["proof"].add_argument("--width", type=int, default=512)
    rendering = verbs.choices["render"]
    rendering.add_argument("--width", type=int, default=1024)
    rendering.add_argument("--start", type=int, default=0)
    rendering.add_argument("--frames", type=int, default=STUDY_FRAMES)
    rendering.add_argument("--name", help="the film's name in DIR/out (default: the take, such as 126c)")
    rendering.add_argument("--cover-frame", type=int, help="the frame the cover is taken from")
    args = ap.parse_args(argv)
    if args.verb == "find":
        return styles(["find", *args.words, *(["--simple"] if args.simple else [])])
    if args.verb == "show":
        return styles(["show", args.number, "--full"])
    if args.verb == "code":
        return styles(["code", args.number])
    if args.verb == "extract":
        if not args.number.isdigit():
            sys.exit("Give the style's number, such as 503.")
        number = str(int(args.number))
        target = WORK / (args.name or f"{number}-{slug(style_name(number))}")
        if target.exists():
            sys.exit(f"{target} exists: adapt it, or give another --name.")
        WORK.mkdir(exist_ok=True)
        status = styles(["extract", number, str(target), *(["--new-subject"] if args.new_subject else [])])
        if status or args.new_subject:
            return status
        return styles(["code", number])
    return proof(args) if args.verb == "proof" else render(args)


if __name__ == "__main__":
    shutil.which("ffmpeg") or sys.exit("ffmpeg not found on this machine.")
    sys.exit(main())
