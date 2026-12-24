# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Build the look library from `look_frames.source.json`: the frames' pictures, what each measures as, and both catalogs.

Nothing here runs in the service; an operator runs it from the repository
root:

    python3 moody/control/looks_build.py make [--raw <dir>] [--only <frame id> ...]
    python3 moody/control/looks_build.py measure
    python3 moody/control/looks_build.py sheets --to <dir>
    python3 moody/control/looks_build.py --check

`make` generates every frame that has no picture yet on fal (`FAL_KEY`), a
person upright and a place wide, scales it to the size the page shows, and
writes it as a WebP of at most `PICTURE_BYTES` under
`moody/web/public/media/looks`; a picture kept in `--raw` from an earlier run is
scaled again rather than generated again, and `--only` remakes the frames named.
It then measures. `measure` also writes a small version of every picture under
`small/` there, which a card's half-width tiles and thumbnails show (the page
builds its address from the frame's id), and reads each WebP as `palettes.py` reads every
picture, so a frame and what is later compared with it are measured alike, and
writes `look_frames.json` beside this file and the site's
`moody/web/src/looks/frames.json`.

**What a frame must measure** (`AGREES`): a kind of light or a palette that has
a number of its own is held to it, so a "low key" frame that came out bright,
or a "black and white" one with color in it, fails `--check` instead of
teaching a person the wrong thing. A kind with no number (window light, rim
light) is screened by eye on the contact sheets alone, and every new frame is
looked at in full size, since no number sees a stray hand or a real maker's
name. An image model writes on whatever usually carries writing (containers,
machine panels, work jackets) however plainly it is told not to, so a frame's
request leaves such things out of the scene.

`--check` proves that the source and the two catalogs agree, that every picture
exists at its size and weight, that each measures what the catalog says, and
that the numbers agree with the kinds.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import palettes

HERE = Path(__file__).parent
SOURCE = HERE / "look_frames.source.json"
LIBRARY = HERE / "look_frames.json"
WEB = HERE.parent / "web"
PAGE = WEB / "src" / "looks" / "frames.json"
PICTURES = WEB / "public" / "media" / "looks"
# The image model the frames are made on: of the two compared on the same prompts, it follows a light's description
# more closely (a hard source stays hard, black stays black) and leaves skin unsharpened
MODEL = "fal-ai/nano-banana-pro"
# A person upright and a place wide, as the page shows them
SIZES = {"person": (720, 1280, "9:16"), "place": (1280, 720, "16:9")}
PICTURE_BYTES = 110 * 1024
# The width and height of a picture's small version, and its WebP quality
SMALL = {"person": (480, 854), "place": (640, 360)}
SMALL_QUALITY = 70
# The WebP qualities tried, best first, until a picture fits `PICTURE_BYTES`
QUALITIES = (84, 78, 72, 66, 60, 52, 44, 36, 30)
HOUSE = (
    "A full-frame photograph by an accomplished cinematographer, the scene itself filling the picture edge to edge.",
    "Shot on 35mm film through a real lens: true depth of field, fine grain, skin with pores and creases, only motivated "
    "light, no glow for its own sake, every surface and garment plain and unmarked, no text, letters, logos, badges, or "
    "watermarks, and no letterbox, pillarbox, border, frame, or rounded corners.",
)
AT_ONCE = 6
GENERATE_SECONDS = 600
RAW_BYTES = 40 * 1024 * 1024
# How far a measured number may move between machines' decoders before the catalog counts as stale
TOLERANCE = 1.0
# What a kind's frames must measure, each number as (least, most)
AGREES: dict[str, dict[str, tuple[float | None, float | None]]] = {
    "lt-low-key": {"key": (None, 32), "shadows": (0.45, None)},
    "lt-practicals": {"key": (None, 45), "warmth": (6, None)},
    "lt-overcast": {"shadows": (None, 0.3), "warmth": (-8, 8)},
    "lt-high-key": {"key": (62, None), "shadows": (None, 0.1)},
    "lt-golden-hour": {"warmth": (8, None)},
    "lt-hard-sun": {"key": (40, None), "contrast": (2.5, None)},
    "lt-blue-hour": {"warmth": (None, 0)},
    "lt-moonlight": {"key": (None, 32), "warmth": (None, 0)},
    "lt-firelight": {"warmth": (4, None), "key": (None, 45)},
    "lt-silhouette": {"contrast": (3.5, None)},
    "lt-spotlight": {"shadows": (0.55, None)},
    "lt-neon": {"key": (None, 40)},
    "lt-screen": {"shadows": (0.45, None), "warmth": (None, 0)},
    "cl-teal-orange": {"split": (0, None), "chroma": (10, None)},
    "cl-amber": {"warmth": (10, None)},
    "cl-steel": {"warmth": (None, -1), "chroma": (None, 18)},
    "cl-mono": {"chroma": (None, 2.5)},
    "cl-bleach": {"chroma": (None, 14), "contrast": (3, None)},
    "cl-pastel": {"key": (55, None), "shadows": (None, 0.1)},
    "cl-electric": {"key": (None, 45), "chroma": (15, None), "warmth": (None, 8)},
    "cl-vivid": {"chroma": (28, None)},
    "cl-faded": {"shadows": (None, 0.25), "warmth": (3, None)},
}


def source() -> dict[str, Any]:
    """The source catalog."""
    return json.loads(SOURCE.read_text(encoding="utf-8"))


def frames_of(data: dict[str, Any]) -> list[tuple[str, str, dict[str, Any], dict[str, Any]]]:
    """Every frame of the source as (id, aspect, kind, frame), light first, in the order the page shows them."""
    return [
        (f"{kind['id']}-{frame['scene']}", aspect, kind, frame)
        for aspect in ("light", "color") for kind in data[aspect] for frame in kind["frames"]
    ]


def prompt_of(kind: dict[str, Any], frame: dict[str, Any]) -> str:
    """What the image model is asked for a frame: what it shows, then the kind's light or color as every prompt says it."""
    return f"{HOUSE[0]} {frame['prompt']} {kind['say']} {HOUSE[1]}"


def ffmpeg(*arguments: str) -> bytes:
    """What an ffmpeg run writes to its output.

    Raises:
        subprocess.CalledProcessError: ffmpeg refused the input.
    """
    return subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-y", *arguments], check=True, capture_output=True
    ).stdout


def scaled(raw: Path, scene: str, to: Path) -> None:
    """A generated picture as the page shows it: cropped to its frame, scaled, and compressed under `PICTURE_BYTES`.

    Raises:
        RuntimeError: No quality tried brings it under the limit.
    """
    width, height, _ = SIZES[scene]
    fit = f"scale={width}:{height}:force_original_aspect_ratio=increase:flags=lanczos,crop={width}:{height}"
    partial = to.with_suffix(".part.webp")
    for quality in QUALITIES:
        ffmpeg("-i", str(raw), "-vf", fit, "-frames:v", "1", "-c:v", "libwebp", "-quality", str(quality), str(partial))
        if partial.stat().st_size <= PICTURE_BYTES:
            partial.rename(to)
            return
    partial.unlink()
    raise RuntimeError(f"{raw.name} does not fit {PICTURE_BYTES} bytes at any quality")


def small(frame_id: str, scene: str) -> None:
    """A picture's small version, scaled from the one the page shows."""
    width, height = SMALL[scene]
    (PICTURES / "small").mkdir(exist_ok=True)
    ffmpeg(
        "-i", str(PICTURES / f"{frame_id}.webp"), "-vf", f"scale={width}:{height}:flags=lanczos", "-frames:v", "1",
        "-c:v", "libwebp", "-quality", str(SMALL_QUALITY), str(PICTURES / "small" / f"{frame_id}.webp"),
    )


def reading_of(picture: Path) -> palettes.Reading:
    """What a picture measures as."""
    pixels = ffmpeg("-i", str(picture), "-vf", palettes.SAMPLE_FILTER, "-frames:v", "1", "-f", "rawvideo", "-")
    return palettes.measure(pixels)


def generate(wanted: list[tuple[str, str, dict[str, Any], dict[str, Any]]], raw: Path) -> list[str]:
    """Make the frames named on fal and keep each as it came under `raw`; returns why any was not made."""
    from generation import Fal

    fal = Fal(os.environ["FAL_KEY"])

    def one(item: tuple[str, str, dict[str, Any], dict[str, Any]]) -> str | None:
        frame_id, _, kind, frame = item
        arguments = {
            "prompt": prompt_of(kind, frame), "aspect_ratio": SIZES[frame["scene"]][2], "resolution": "2K",
            "num_images": 1, "output_format": "png",
        }
        try:
            output, _ = fal.run(MODEL, arguments, lambda: True, GENERATE_SECONDS)
            data, _ = fal.download(output["images"][0]["url"], RAW_BYTES)
        except Exception as error:
            return f"{frame_id}: {error}"
        (raw / f"{frame_id}.png").write_bytes(data)
        print(frame_id, flush=True)
        return None

    with ThreadPoolExecutor(AT_ONCE) as pool:
        return [failed for failed in pool.map(one, wanted) if failed]


def make(raw: Path, only: list[str]) -> None:
    """Make every missing picture, or those named, then measure the library (the module's docblock).

    Raises:
        SystemExit: A frame was not made.
    """
    raw.mkdir(parents=True, exist_ok=True)
    PICTURES.mkdir(parents=True, exist_ok=True)
    every = frames_of(source())
    unknown = sorted(set(only) - {frame_id for frame_id, *_ in every})
    if unknown:
        raise SystemExit(f"no frame is named {', '.join(unknown)}")
    for frame_id in only:
        (raw / f"{frame_id}.png").unlink(missing_ok=True)
        (PICTURES / f"{frame_id}.webp").unlink(missing_ok=True)
    missing = [item for item in every if not (PICTURES / f"{item[0]}.webp").is_file()]
    failed = generate([item for item in missing if not (raw / f"{item[0]}.png").is_file()], raw)
    for frame_id, _, _, frame in missing:
        if (raw / f"{frame_id}.png").is_file():
            scaled(raw / f"{frame_id}.png", frame["scene"], PICTURES / f"{frame_id}.webp")
    if failed:
        raise SystemExit("not made:\n" + "\n".join(failed))
    measure()


def built(readings: dict[str, palettes.Reading]) -> tuple[dict[str, Any], dict[str, Any]]:
    """The control plane's catalog and the page's, from the source and each frame's reading."""
    data = source()
    library: dict[str, Any] = {"version": data["version"], "light": [], "color": []}
    page: dict[str, Any] = {"version": data["version"], "light": [], "color": []}
    for aspect in ("light", "color"):
        for kind in data[aspect]:
            kept = []
            for frame in kind["frames"]:
                frame_id = f"{kind['id']}-{frame['scene']}"
                reading = readings[frame_id]
                words = [*frame["tags"].get("moods", ()), frame["tags"].get("setting", "")]
                kept.append({
                    "id": frame_id, "scene": frame["scene"], "reading": reading.as_data(),
                    "words": [], "tags": frame["tags"],
                })
                width, height, _ = SIZES[frame["scene"]]
                page[aspect].append({
                    "id": frame_id, "kind": kind["id"], "name": kind["name"], "line": kind["line"], "scene": frame["scene"],
                    "picture": f"/media/looks/{frame_id}.webp", "width": width, "height": height,
                    "palette": reading.as_data()["palette"],
                    "words": list(dict.fromkeys(word for word in (*kind["words"], *words) if word)),
                })
            library[aspect].append({
                "id": kind["id"], "name": kind["name"], "line": kind["line"], "say": kind["say"],
                "words": kind["words"], "frames": kept,
            })
    return library, page


def write(path: Path, data: dict[str, Any]) -> None:
    """A catalog as the repository keeps it."""
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def measure() -> None:
    """Write every picture's small version, read every picture, and write both catalogs."""
    every = frames_of(source())
    ids = [frame_id for frame_id, *_ in every]
    with ThreadPoolExecutor(AT_ONCE) as pool:
        list(pool.map(lambda one: small(one[0], one[3]["scene"]), every))
    with ThreadPoolExecutor(AT_ONCE) as pool:
        readings = dict(zip(ids, pool.map(lambda one: reading_of(PICTURES / f"{one}.webp"), ids)))
    library, page = built(readings)
    write(LIBRARY, library)
    write(PAGE, page)
    print(f"{len(ids)} frames measured")


def disagreements(kind: str, frame_id: str, reading: palettes.Reading) -> list[str]:
    """Where a frame's numbers are not what its kind stands for (`AGREES`)."""
    found = []
    for name, (least, most) in AGREES.get(kind, {}).items():
        value = getattr(reading, name)
        if (least is not None and value < least) or (most is not None and value > most):
            found.append(f"{frame_id}: {name} is {value:g}, and a {kind} frame has {name} from {least} to {most}")
    return found


def dimensions(picture: Path) -> tuple[int, int]:
    """A picture's width and height."""
    ran = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0",
         str(picture)], check=True, capture_output=True, text=True,
    )
    width, height = ran.stdout.strip().split(",")
    return int(width), int(height)


def barred(picture: Path) -> bool:
    """Whether a picture has a flat black or white strip along an edge: a letterbox or a border the model drew.

    A scene's own black keeps some grain or light, which a drawn bar does not.
    """
    width, height = dimensions(picture)
    for crop in (f"8:{height}:0:0", f"8:{height}:{width - 8}:0", f"{width}:8:0:0", f"{width}:8:0:{height - 8}"):
        strip = ffmpeg("-i", str(picture), "-vf", f"crop={crop},format=gray", "-frames:v", "1", "-f", "rawvideo", "-")
        mean = sum(strip) / len(strip)
        if (mean < 3 or mean > 250) and sum((value - mean) ** 2 for value in strip) / len(strip) < 4:
            return True
    return False


def moved(one: palettes.Reading, other: palettes.Reading) -> bool:
    """Whether two readings of a picture differ by more than decoders do."""
    numbers = ("key", "contrast", "warmth", "split", "chroma")
    return any(abs(getattr(one, name) - getattr(other, name)) > TOLERANCE for name in numbers) or \
        palettes.apart(one.palette, other.palette) > TOLERANCE


def problems() -> list[str]:
    """Everything `--check` finds wrong with the library."""
    found: list[str] = []
    library = json.loads(LIBRARY.read_text(encoding="utf-8"))
    readings: dict[str, palettes.Reading] = {}
    for aspect in ("light", "color"):
        for kind in library[aspect]:
            for frame in kind["frames"]:
                readings[frame["id"]] = palettes.Reading.from_data(frame["reading"])
    expected = frames_of(source())
    if set(readings) != {frame_id for frame_id, *_ in expected}:
        return ["look_frames.json does not list the source's frames: run measure"]
    stale_library, stale_page = built(readings)
    if stale_library != library or stale_page != json.loads(PAGE.read_text(encoding="utf-8")):
        found.append("the catalogs are not what the source builds: run measure")
    shipped = {path.stem for path in PICTURES.glob("*.webp")}
    if shipped != set(readings):
        found.append(f"pictures and frames differ: {sorted(shipped ^ set(readings))}")
    for frame_id, _, kind, frame in expected:
        picture = PICTURES / f"{frame_id}.webp"
        if not picture.is_file():
            continue
        if picture.stat().st_size > PICTURE_BYTES:
            found.append(f"{frame_id}: {picture.stat().st_size} bytes, over {PICTURE_BYTES}")
        if dimensions(picture) != SIZES[frame["scene"]][:2]:
            found.append(f"{frame_id}: {dimensions(picture)}, not {SIZES[frame['scene']][:2]}")
        little = PICTURES / "small" / f"{frame_id}.webp"
        if not little.is_file() or dimensions(little) != SMALL[frame["scene"]]:
            found.append(f"{frame_id}: no small version of {SMALL[frame['scene']]}: run measure")
        if barred(picture):
            found.append(f"{frame_id}: a flat black or white strip runs along an edge")
        if moved(reading_of(picture), readings[frame_id]):
            found.append(f"{frame_id}: the picture does not measure what the catalog says")
        found += disagreements(kind["id"], frame_id, readings[frame_id])
    return found


def sheets(to: Path) -> None:
    """Draw every picture with its id and main numbers on contact sheets, for screening by eye."""
    from PIL import Image, ImageDraw

    to.mkdir(parents=True, exist_ok=True)
    library = json.loads(LIBRARY.read_text(encoding="utf-8"))
    for scene, (width, height, across, rows) in {"person": (240, 427, 7, 2), "place": (427, 240, 4, 4)}.items():
        items = [
            frame for aspect in ("light", "color") for kind in library[aspect] for frame in kind["frames"]
            if frame["scene"] == scene
        ]
        for number, start in enumerate(range(0, len(items), across * rows), 1):
            sheet = Image.new("RGB", (width * across, (height + 40) * rows), "white")
            draw = ImageDraw.Draw(sheet)
            for place, frame in enumerate(items[start : start + across * rows]):
                x, y = (place % across) * width, (place // across) * (height + 40)
                sheet.paste(Image.open(PICTURES / f"{frame['id']}.webp").convert("RGB").resize((width, height)), (x, y + 40))
                reading = frame["reading"]
                draw.text((x + 3, y + 2), frame["id"], fill="black")
                draw.text(
                    (x + 3, y + 13),
                    f"K{reading['key']:.0f} C{reading['contrast']:.1f} S{reading['shadows']:.2f} "
                    f"W{reading['warmth']:.0f} Sp{reading['split']:.0f} Ch{reading['chroma']:.0f}", fill="black",
                )
                for index, swatch in enumerate(reading["palette"]):
                    draw.rectangle((x + 3 + 20 * index, y + 26, x + 21 + 20 * index, y + 38), fill=swatch["hex"])
            target = to / f"{scene}-{number}.jpg"
            sheet.save(target, quality=85)
            print(target)


def main() -> None:
    """Run one step, as the module's docblock lists them."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("step", nargs="?", choices=["make", "measure", "sheets"])
    parser.add_argument("--check", action="store_true", help="Prove the library whole; changes nothing.")
    parser.add_argument("--raw", type=Path, default=Path("/dev/shm/looks-raw"), help="Where generated pictures are kept.")
    parser.add_argument("--only", nargs="+", default=[], help="Frames to make again.")
    parser.add_argument("--to", type=Path, help="Where contact sheets go.")
    given = parser.parse_args()
    if given.check:
        found = problems()
        print("\n".join(found) or "the look library is whole")
        sys.exit(1 if found else 0)
    if given.step == "make":
        make(given.raw, given.only)
    elif given.step == "measure":
        measure()
    elif given.step == "sheets" and given.to:
        sheets(given.to)
    else:
        parser.error("give a step (sheets needs --to), or --check")


if __name__ == "__main__":
    main()
