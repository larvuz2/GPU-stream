# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Study the style of videos as numbers: cuts, shot lengths, camera moves, colors, and light.

    cutroom study FILES... --out DIR

One to five videos of the project folder, each up to 20 minutes. It writes
into `DIR` (in the project):

- `style.json`: every shot of every video with its times, the sharpest frame's
  time, palette and light, and camera move, then what they add up to.
- `style.md`: what the pictures share, in numbers and plain words, and what
  varies, which is what to read before writing a shot list or a look.
- `sheet.jpg`: one frame a shot, to look at.

A style is taken as numbers. A frame of a studied film is never sent to a
model as a reference; the sheet is for looking.

**The reading.** FFmpeg decodes each video at 12 frames a second and 320
pixels wide, so a ten-minute file takes about a minute. A cut is where the
picture changes far more than it does around it: the distance between color
histograms, the share of edges that are new or lost, and what is left after the
camera's motion is taken out are added, and a peak over the local median by a
multiple of the local spread is a cut, at least `SHORTEST_SHOT` after the one
before. A dissolve or a fade is not a peak and is not counted.

**The camera** is read from how features move between frames (Lucas-Kanade),
fitted to one shift and zoom with the outliers left out, so a person crossing
the frame does not become a pan: the picture sliding left is the camera turning
or moving right, and the picture growing is a push-in. A pan and a sideways
track look the same from the picture alone and are both called a pan. The jitter
left after the slow motion is what marks a handheld camera.

**Color and light** are `palettes.measure` of the sharpest frame of each shot,
with the black bars of a letterbox cut off first.
"""

from __future__ import annotations

import argparse
import importlib
import json
import math
import os
import statistics
import subprocess
import sys
from collections import Counter
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
LIB = HERE.parent / "lib"
if not LIB.is_dir():
    LIB = HERE.parents[3] / "moody" / "control"
sys.path.insert(0, str(LIB))
palettes = importlib.import_module("palettes")

MOST_FILES = 5
MOST_SECONDS = 20 * 60
MOST_BYTES = 4 * 1024**3
MOST_PIXELS = 8192 * 8192
# The containers read: none of them is a playlist, which would have FFmpeg open other files
CONTAINERS = "mov,matroska,avi,mpegts,flv,ogg,gif"
RATE = 12
WIDTH = 320
SHORTEST_SHOT = 0.4
# The frames either side of a candidate that say how much the picture usually changes there
NEIGHBORS = int(1.5 * RATE)
# The least a change must score to be a cut, and how many local spreads over the local median
FLOOR, SPREADS = 0.55, 5.0
# Camera speeds under these are still: of the frame's width or height, and of the picture's size, a second
STILL_SHIFT, STILL_ZOOM = 0.025, 0.02
# The jitter from one frame to the next, of the frame's width, that marks a handheld camera
HANDHELD = 0.004


class Refused(ValueError):
    """A request the study does not take, with why in a sentence."""


def inside_project(path: str) -> Path:
    """A path of the project folder (the working directory), resolved, or a refusal where it leads elsewhere."""
    root = os.path.realpath(".")
    found = os.path.realpath(path)
    if "\x00" in path or os.path.isabs(path) or not (found == root or found.startswith(root + os.sep)):
        raise Refused(f"{path!r} is not a path inside the project folder.")
    return Path(found)


def probe(path: Path) -> dict[str, Any]:
    """A video's size, frame rate, and length, or a refusal for what is not one this study takes."""
    if not path.is_file():
        raise Refused(f"{path.name} is not a file.")
    if path.stat().st_size > MOST_BYTES:
        raise Refused(f"{path.name} is over {MOST_BYTES // 1024**3} GB.")
    done = subprocess.run(
        ["ffprobe", "-v", "error", "-protocol_whitelist", "file", "-format_whitelist", CONTAINERS, "-select_streams", "v:0",
         "-show_entries", "stream=width,height,avg_frame_rate:stream_side_data=rotation:format=duration", "-of", "json",
         f"file:{path}"],
        capture_output=True, text=True, timeout=60, check=False,
    )
    try:
        data = json.loads(done.stdout)
        stream = data["streams"][0]
        width, height = int(stream["width"]), int(stream["height"])
        seconds = float(data["format"]["duration"])
        top, bottom = str(stream["avg_frame_rate"]).split("/")
        fps = int(top) / int(bottom)
    except (ValueError, KeyError, IndexError, ZeroDivisionError):
        raise Refused(f"{path.name} is not a video this study reads.") from None
    if not (0 < width * height <= MOST_PIXELS) or not 0 < seconds:
        raise Refused(f"{path.name} has no picture within the size this study reads.")
    if seconds > MOST_SECONDS:
        raise Refused(f"{path.name} runs {seconds / 60:.0f} minutes; study at most {MOST_SECONDS // 60}. Cut a passage out first.")
    if any(abs(int(float(item.get("rotation", 0)))) % 180 == 90 for item in stream.get("side_data_list", [])):
        width, height = height, width
    return {"width": width, "height": height, "seconds": seconds, "fps": round(fps, 2)}


def frames(path: Path, width: int, height: int) -> Iterator[np.ndarray]:
    """The video's frames at `RATE`, `width` by `height`, decoded by FFmpeg into BGR arrays."""
    command = [
        "ffmpeg", "-nostdin", "-v", "error", "-protocol_whitelist", "file,pipe", "-format_whitelist", CONTAINERS,
        "-threads", "4", "-i", f"file:{path}", "-map", "0:v:0", "-t", str(MOST_SECONDS),
        "-vf", f"fps={RATE},scale={width}:{height}:flags=area", "-f", "rawvideo", "-pix_fmt", "bgr24", "pipe:1",
    ]
    size = width * height * 3
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as decoder:
        assert decoder.stdout is not None
        try:
            while len(raw := decoder.stdout.read(size)) == size:
                yield np.frombuffer(raw, np.uint8).reshape(height, width, 3)
        finally:
            if decoder.poll() is None:
                decoder.kill()


def _histogram(frame: np.ndarray) -> np.ndarray:
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    histogram = cv2.calcHist([hsv], [0, 1, 2], None, [12, 4, 4], [0, 180, 0, 256, 0, 256])
    return histogram / max(1.0, float(histogram.sum()))


def motion(before: np.ndarray, after: np.ndarray) -> tuple[float, float, float] | None:
    """How the picture shifted and grew from one gray frame to the next: (right, down) in pixels and the scale.

    Nothing where too few features were followed to say.
    """
    points = cv2.goodFeaturesToTrack(before, 200, 0.01, 7)
    if points is None or len(points) < 8:
        return None
    moved, found, _ = cv2.calcOpticalFlowPyrLK(before, after, points, None, winSize=(21, 21), maxLevel=3)
    kept = found.ravel() == 1
    if kept.sum() < 8:
        return None
    start, end = points[kept].reshape(-1, 2), moved[kept].reshape(-1, 2)
    matrix, inliers = cv2.estimateAffinePartial2D(start, end, method=cv2.RANSAC, ransacReprojThreshold=1.5)
    if matrix is None or inliers is None or inliers.sum() < 8:
        return None
    scale = math.hypot(matrix[0, 0], matrix[1, 0])
    center = np.array([before.shape[1] / 2, before.shape[0] / 2])
    shift = matrix[:, :2] @ center + matrix[:, 2] - center
    return float(shift[0]), float(shift[1]), float(scale)


def _change(before: np.ndarray, after: np.ndarray, edges: np.ndarray, new: np.ndarray, histograms: tuple[np.ndarray, np.ndarray],
            moved: tuple[float, float, float] | None) -> float:
    """How unlike two neighboring frames are: histograms, edges new or lost, and what motion does not explain."""
    color = 0.5 * float(np.abs(histograms[0] - histograms[1]).sum())
    kernel = np.ones((3, 3), np.uint8)
    lost = np.count_nonzero(edges & ~cv2.dilate(new, kernel)) / max(1, np.count_nonzero(edges))
    gained = np.count_nonzero(new & ~cv2.dilate(edges, kernel)) / max(1, np.count_nonzero(new))
    warped = before
    if moved is not None:
        right, down, scale = moved
        height, width = before.shape
        matrix = np.array([[scale, 0, right + width / 2 * (1 - scale)], [0, scale, down + height / 2 * (1 - scale)]], np.float32)
        warped = cv2.warpAffine(before, matrix, (width, height), borderMode=cv2.BORDER_REPLICATE)
    left = float(cv2.absdiff(warped, after).mean()) / 64
    return color + 0.5 * max(lost, gained) + min(left, 1.0)


def cuts(scores: list[float]) -> list[int]:
    """The frames that begin a new shot: `scores[i]` is how unlike frame `i` is to the one before it, 0 for the first."""
    found: list[int] = []
    gap = max(2, round(SHORTEST_SHOT * RATE))
    for index in range(1, len(scores)):
        score = scores[index]
        if score < FLOOR or index < gap:
            continue
        low, high = max(1, index - NEIGHBORS), min(len(scores), index + NEIGHBORS + 1)
        around = [scores[i] for i in range(low, high) if abs(i - index) > 1]
        if around:
            middle = statistics.median(around)
            spread = statistics.median(abs(value - middle) for value in around)
            if score < middle + SPREADS * max(spread, 0.04):
                continue
        if score < max(scores[max(0, index - gap):index + gap]):
            continue
        if not found or index - found[-1] >= gap:
            found.append(index)
    return found


def camera(steps: list[tuple[float, float, float] | None], width: int, height: int) -> dict[str, Any]:
    """A shot's camera move from its frame-to-frame motions: a name, speeds a second of the frame's size, and how far the picture grew.

    The name is `still`, `handheld`, or the parts that pass stillness, such as
    `pan right` or `push in and tilt up`; `unclear` where nothing could be followed.
    `grows` is how many times larger the picture is at the end of the shot than
    at its start, which is what tells a push that fell short of its plan.
    """
    known = [step for step in steps if step is not None]
    if len(known) < max(2, len(steps) // 3):
        return {"move": "unclear", "pan": 0.0, "tilt": 0.0, "zoom": 0.0, "grows": 1.0, "jitter": 0.0}
    right = [step[0] / width for step in known]
    down = [step[1] / height for step in known]
    grown = [math.log(step[2]) for step in known]
    # A camera moving right slides the picture left; one tilting up slides it down
    pan = -statistics.median(right) * RATE
    tilt = statistics.median(down) * RATE
    zoom = statistics.median(grown) * RATE
    jitter = 0.0
    if len(known) > 4:
        rest = []
        for series in (right, down):
            for index in range(2, len(series) - 2):
                rest.append(series[index] - statistics.median(series[index - 2:index + 3]))
        jitter = math.sqrt(sum(value * value for value in rest) / len(rest))
    parts = []
    if abs(pan) > STILL_SHIFT:
        parts.append("pan right" if pan > 0 else "pan left")
    if abs(tilt) > STILL_SHIFT:
        parts.append("tilt up" if tilt > 0 else "tilt down")
    if abs(zoom) > STILL_ZOOM:
        parts.append("push in" if zoom > 0 else "pull back")
    move = " and ".join(parts) or "still"
    if jitter > HANDHELD:
        move = f"handheld, {move}" if parts else "handheld"
    grows = math.exp(sum(grown) * len(steps) / len(known))
    return {
        "move": move, "pan": round(pan, 3), "tilt": round(tilt, 3), "zoom": round(zoom, 3), "grows": round(grows, 2), "jitter": round(jitter, 4),
    }


def letterbox(pictures: list[np.ndarray]) -> tuple[int, int, int, int]:
    """The rows and columns that are not black in any of the pictures, as top, bottom, left, right."""
    bright = np.max(np.stack([cv2.cvtColor(picture, cv2.COLOR_BGR2GRAY) for picture in pictures]), axis=0) > 24
    rows, columns = np.flatnonzero(bright.mean(axis=1) > 0.02), np.flatnonzero(bright.mean(axis=0) > 0.02)
    height, width = bright.shape
    if len(rows) < height // 3 or len(columns) < width // 3:
        return 0, height, 0, width
    return int(rows[0]), int(rows[-1]) + 1, int(columns[0]), int(columns[-1]) + 1


def read_picture(picture: np.ndarray) -> Any:
    """A frame's palette and light, its long side averaged down as `palettes.SAMPLE_FILTER` does."""
    height, width = picture.shape[:2]
    share = palettes.SAMPLE / max(height, width)
    small = cv2.resize(picture, (max(1, round(width * share)), max(1, round(height * share))), interpolation=cv2.INTER_AREA)
    return palettes.measure(cv2.cvtColor(small, cv2.COLOR_BGR2RGB).tobytes())


def study_file(path: Path, name: str) -> tuple[dict[str, Any], list[np.ndarray]]:
    """One video's shots and facts, and each shot's sharpest frame."""
    facts = probe(path)
    width = WIDTH - WIDTH % 2
    height = max(2, round(facts["height"] * width / facts["width"] / 2) * 2)
    if height > 2 * WIDTH:
        height, width = 2 * WIDTH, max(2, round(facts["width"] * 2 * WIDTH / facts["height"] / 2) * 2)
    scores: list[float] = []
    moves: list[tuple[float, float, float] | None] = []
    sharp: list[float] = []
    kept: list[np.ndarray] = []
    previous: tuple[np.ndarray, np.ndarray, np.ndarray] | None = None
    for frame in frames(path, width, height):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 60, 150)
        histogram = _histogram(frame)
        if previous is None:
            scores.append(0.0)
            moves.append(None)
        else:
            moved = motion(previous[0], gray)
            scores.append(_change(previous[0], gray, previous[1], edges, (previous[2], histogram), moved))
            moves.append(moved)
        previous = (gray, edges, histogram)
        sharp.append(float(cv2.Laplacian(gray, cv2.CV_64F).var()))
        kept.append(cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 92])[1])
    if not kept:
        raise Refused(f"No frame of {name} could be decoded.")
    edges_at = [0, *cuts(scores), len(kept)]
    chosen = []
    for first, last in zip(edges_at, edges_at[1:]):
        margin = (last - first) // 10
        inner = range(first + margin, max(first + margin + 1, last - margin))
        chosen.append(max(inner, key=lambda index: sharp[index]))
    pictures = [cv2.imdecode(kept[index], cv2.IMREAD_COLOR) for index in chosen]
    top, bottom, left, right = letterbox(pictures)
    pictures = [picture[top:bottom, left:right] for picture in pictures]
    shots = []
    for number, (first, last, at, picture) in enumerate(zip(edges_at, edges_at[1:], chosen, pictures), 1):
        shots.append({
            "shot": number, "start": round(first / RATE, 2), "end": round(last / RATE, 2), "seconds": round((last - first) / RATE, 2),
            "frame_time": round(at / RATE, 2), **camera(moves[first + 1:last], width, height), **read_picture(picture).as_data(),
        })
    shown = (facts["width"] * (right - left) / width) / (facts["height"] * (bottom - top) / height)
    report = {
        "file": name, **facts, "aspect": round(facts["width"] / facts["height"], 3), "picture_aspect": round(shown, 2),
        "letterboxed": (bottom - top) < height * 0.95 or (right - left) < width * 0.95, "shots": shots,
    }
    return report, pictures


def _spread(values: list[float]) -> dict[str, float]:
    low, middle, high = np.percentile(values, [10, 50, 90])
    return {"low": round(float(low), 2), "middle": round(float(middle), 2), "high": round(float(high), 2)}


def summary(files: list[dict[str, Any]], pictures: list[np.ndarray]) -> dict[str, Any]:
    """What the shots of all the videos add up to."""
    shots = [shot for file in files for shot in file["shots"]]
    seconds = [shot["seconds"] for shot in shots]
    total = sum(seconds)
    moves: Counter[str] = Counter()
    for shot in shots:
        for part in shot["move"].removeprefix("handheld, ").split(" and "):
            moves[part] += shot["seconds"]
        if shot["move"].startswith("handheld, "):
            moves["handheld"] += shot["seconds"]
    row = np.hstack([cv2.resize(picture, (64, 36), interpolation=cv2.INTER_AREA) for picture in pictures])
    mixed = palettes.measure(cv2.cvtColor(row, cv2.COLOR_BGR2RGB).tobytes())
    first = [shot["seconds"] for shot in shots[: len(shots) // 2]]
    second = [shot["seconds"] for shot in shots[len(shots) // 2:]]
    pace = "steady"
    if first and statistics.median(second) < 0.75 * statistics.median(first):
        pace = "quickens toward the end"
    elif first and statistics.median(second) > 1.33 * statistics.median(first):
        pace = "slows toward the end"
    return {
        "shots": len(shots), "seconds": round(total, 1),
        "shot_seconds": {**_spread(seconds), "mean": round(total / len(shots), 2), "cuts_per_minute": round((len(shots) - len(files)) * 60 / total, 1)},
        "rhythm": pace,
        "camera_share_of_time": {move: round(value / total, 2) for move, value in moves.most_common()},
        "picture_aspects": sorted({file["picture_aspect"] for file in files}),
        "frame_rates": sorted({file["fps"] for file in files}),
        "palette": [{"hex": swatch.hex, "share": swatch.share} for swatch in mixed.palette],
        "light": {name: _spread([shot[name] for shot in shots]) for name in ("key", "contrast", "shadows", "highlights", "warmth", "chroma")},
        "light_in_words": palettes.said(mixed),
    }


def written(report: dict[str, Any]) -> str:
    """The style as Markdown: what the videos share, what varies, and each video's shots in a line."""
    overall = report["overall"]
    light, length = overall["light"], overall["shot_seconds"]
    shares = overall["camera_share_of_time"]
    held = ", ".join(f"{move} {share:.0%}" for move, share in shares.items())
    common, varies = [], []
    for name, label, unit, narrow in (
        ("key", "lightness", " of 100", 18), ("contrast", "contrast", " stops", 1.5), ("warmth", "warmth (CIELAB b, above 0 is warm)", "", 8),
        ("chroma", "colorfulness", "", 10), ("shadows", "share in deep shadow", "", 0.2), ("highlights", "share near white", "", 0.1),
    ):
        spread = light[name]
        line = f"{label}: {spread['middle']}{unit}, {spread['low']} to {spread['high']} in eight shots of ten"
        (common if spread["high"] - spread["low"] <= narrow else varies).append(line)
    swatches = ", ".join(f"{item['hex']} {item['share']:.0%}" for item in overall["palette"])
    lines = [
        "# Style study", "",
        "Numbers from the videos named below. Write them into the look and the shot list; never send a frame of these videos to a model.", "",
        "## Cutting", "",
        f"- {overall['shots']} shots in {overall['seconds']} s, {length['cuts_per_minute']} cuts a minute; rhythm {overall['rhythm']}.",
        f"- A shot lasts {length['middle']} s in the middle, {length['mean']} s on average; eight in ten run {length['low']} to {length['high']} s.", "",
        "## Camera (share of screen time)", "", f"- {held}.", "",
        "## Color", "", f"- Palette across all shots: {swatches}.", f"- In words: {overall['light_in_words']}.", "",
        "## Frame", "",
        f"- Picture shape {', '.join(f'{aspect}:1' for aspect in overall['picture_aspects'])}; {', '.join(map(str, overall['frame_rates']))} frames a second.", "",
        "## Shared by the shots", "", *([f"- {line}" for line in common] or ["- Nothing in the light is steady across them."]), "",
        "## Varies", "", *([f"- {line}" for line in varies] or ["- Little: the light holds steady."]), "",
        "## Videos", "",
    ]
    for file in report["files"]:
        lines.append(f"### {file['file']} ({file['seconds']:.1f} s, {file['width']}x{file['height']}"
                     f"{', letterboxed' if file['letterboxed'] else ''})")
        lines.append("")
        lines.append("| shot | start | seconds | camera | grows | lightness | contrast | warmth | colors |")
        lines.append("|---|---|---|---|---|---|---|---|---|")
        for shot in file["shots"]:
            colors = " ".join(item["hex"] for item in shot["palette"][:3])
            lines.append(f"| {shot['shot']} | {shot['start']} | {shot['seconds']} | {shot['move']} | ×{shot['grows']:.2f} | {shot['key']} | {shot['contrast']} "
                         f"| {shot['warmth']} | {colors} |")
        lines.append("")
    return "\n".join(lines)


def contact_sheet(files: list[dict[str, Any]], pictures: list[np.ndarray], path: Path) -> None:
    """One frame a shot, in order, each under its video's number, shot number, and start."""
    cell = (240, 160)
    labels = [(number, shot) for number, file in enumerate(files, 1) for shot in file["shots"]]
    columns = min(6, len(labels))
    step = max(1, math.ceil(len(labels) / 96))
    shown = list(zip(labels, pictures))[::step]
    sheet = np.zeros((math.ceil(len(shown) / columns) * cell[1], columns * cell[0], 3), np.uint8)
    for index, ((number, shot), picture) in enumerate(shown):
        share = min(cell[0] / picture.shape[1], cell[1] / picture.shape[0])
        small = cv2.resize(picture, (max(1, int(picture.shape[1] * share)), max(1, int(picture.shape[0] * share))), interpolation=cv2.INTER_AREA)
        y, x = index // columns * cell[1], index % columns * cell[0]
        sheet[y:y + small.shape[0], x:x + small.shape[1]] = small
        label = f"{number}.{shot['shot']}  {shot['start']}s"
        cv2.putText(sheet, label, (x + 5, y + 15), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(sheet, label, (x + 5, y + 15), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
    path.write_bytes(cv2.imencode(".jpg", sheet, [cv2.IMWRITE_JPEG_QUALITY, 90])[1].tobytes())


def study(sources: list[str], out: str) -> dict[str, Any]:
    """Study the videos into `out`, and return what was written.

    Raises:
        Refused: Too many files, a path outside the project, or a file that is not a video within the bounds.
    """
    if not 1 <= len(sources) <= MOST_FILES:
        raise Refused(f"Study one to {MOST_FILES} videos.")
    folder = inside_project(out)
    # Each file is resolved too, so a link already there cannot send a write elsewhere
    reports = [inside_project(os.path.join(out, name)) for name in ("style.json", "style.md", "sheet.jpg")]
    paths = [inside_project(source) for source in sources]
    for path in paths:
        probe(path)
    files, pictures = [], []
    for path, source in zip(paths, sources):
        report, shown = study_file(path, source)
        files.append(report)
        pictures.extend(shown)
    result = {"files": files, "overall": summary(files, pictures)}
    folder.mkdir(parents=True, exist_ok=True)
    reports[0].write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    reports[1].write_text(written(result), encoding="utf-8")
    contact_sheet(files, pictures, reports[2])
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("videos", nargs="+", metavar="FILE", help="one to five videos of the project folder")
    parser.add_argument("--out", required=True, help="the project folder to write style.json, style.md, and sheet.jpg into")
    args = parser.parse_args()
    try:
        result = study(args.videos, args.out)
    except (Refused, OSError, subprocess.TimeoutExpired, cv2.error) as error:
        print(f"cutroom study: {error}", file=sys.stderr)
        return 1
    overall = result["overall"]
    print(f"{overall['shots']} shots in {overall['seconds']} s; a shot lasts {overall['shot_seconds']['middle']} s in the middle.")
    print(f"Wrote {args.out}/style.md, style.json, and sheet.jpg.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
