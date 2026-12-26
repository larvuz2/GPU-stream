# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Make the finished film from its silent picture, its lines, and its music.

    PY=/opt/moody-tools/bin/python
    $PY assemble.py film.json --voice-only              # speak the lines; prints when each one starts and ends
    $PY assemble.py film.json --still 0.5,4,12 --out s.jpg
    $PY assemble.py film.json --out film.mp4 --cover cover.jpg

`film.json`, with paths beside it:

    {"picture": "picture.mp4", "music": "music.wav", "effects": "effects.wav",
     "voice": "af_heart", "speed": 1.0, "music_under": 15, "cover_at": 3.2,
     "caption": {"font": "Archivo Black", "size": 62, "color": "#ffffff", "box": "#12101ae0", "y": 1400, "accent": "#ffd166"},
     "lines": [{"at": 0.2, "say": "Your nose is lying to you.", "show": "your nose is|*lying* to you", "until": 2.4}]}

A line may set `voice`, `speed`, and any caption key of its own; `say` alone is spoken without words on screen, and
`show` alone is shown without being spoken. `|` breaks a row, and `*word*` takes the accent color. A caption
stays until its line ends unless `until` says otherwise. Every caption must lie inside the safe area (90 to 950
across, 250 to 1550 down), and two spoken lines may not overlap: both stop the run instead of spoiling the film.
The voice is Kokoro's; spoken lines are kept in `.voice/` beside the film, so a second run is quick.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from functools import cache
from pathlib import Path

import numpy as np
import soundfile
from band import RATE, place, read
from mix import duck, finish, under
from PIL import Image, ImageColor, ImageDraw, ImageFont
from scipy.signal import butter, resample_poly, sosfilt

W, H, FPS = 1080, 1920, 30
SAFE = (90, 250, 950, 1550)
DEFAULT = {"font": "Archivo Black", "size": 62, "color": "#ffffff", "box": "#12101ae0", "accent": "#ffd166", "y": 1400, "x": 520, "stroke": 0}


def length_of(video: Path) -> float:
    """The length of the picture in seconds."""
    return float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration", "-of", "csv=p=0",
                                 str(video)], capture_output=True, text=True, check=True).stdout)


@cache
def reader() -> object:
    """The voice model, loaded once and only when a line was not spoken before."""
    from kokoro_onnx import Kokoro
    from read_aloud import MODEL, timed_model
    return Kokoro(str(timed_model()), str(MODEL / "voices-v1.0.bin"))


def spoken(film: dict, folder: Path) -> list[tuple[dict, np.ndarray]]:
    """Each line that is said, with its sound at 48 kHz, trimmed of the silence around it."""
    cache_folder = folder / ".voice"
    cache_folder.mkdir(exist_ok=True)
    result = []
    for line in film["lines"]:
        if not line.get("say"):
            continue
        voice, speed = line.get("voice", film.get("voice", "af_heart")), float(line.get("speed", film.get("speed", 1.0)))
        key = cache_folder / (hashlib.sha256(f"{voice}|{speed}|{line['say']}".encode()).hexdigest()[:16] + ".wav")
        if not key.exists():
            from read_aloud import RATE as SPOKEN
            from read_aloud import speak
            audio, _ = speak(reader(), [line["say"]], voice, speed, 0.0, "en-gb" if voice[0] == "b" else "en-us", 1)
            soundfile.write(key, audio, SPOKEN)
        mono, rate = soundfile.read(key)
        loud = np.flatnonzero(np.abs(mono) > 0.012)
        mono = mono[max(0, loud[0] - rate // 50): loud[-1] + rate // 12]
        result.append((line, np.repeat(resample_poly(mono, RATE, rate)[:, None], 2, axis=1)))
    return result


@cache
def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    """The installed font that fontconfig gives for `name`, which may carry a style (`Inter:bold`)."""
    return ImageFont.truetype(subprocess.run(["fc-match", "-f", "%{file}", name], capture_output=True, text=True, check=True).stdout, size)


def caption(text: str, style: dict) -> Image.Image:
    """The words of one caption on a transparent frame; a word outside the safe area raises."""
    sheet = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(sheet)
    size, face = int(style["size"]), font(style["font"], int(style["size"]))
    row_height, y = round(size * 1.42), float(style["y"])
    for number, row in enumerate(text.split("|")):
        parts = [(part.strip("*"), part.startswith("*")) for part in re.split(r"(\*[^*]+\*)", row) if part]
        wide = sum(draw.textlength(part, font=face) for part, _ in parts)
        left, top = style["x"] - wide / 2, y + number * row_height
        if left < SAFE[0] or left + wide > SAFE[2] or top < SAFE[1] or top + size * 1.25 > SAFE[3]:
            raise SystemExit(f"caption {row!r} leaves the safe area ({left:.0f} to {left + wide:.0f} across, at {top:.0f} down): break it with | or make it smaller")
        if style["box"]:
            draw.rounded_rectangle((left - size * 0.34, top - size * 0.1, left + wide + size * 0.34, top + size * 1.27), size * 0.3,
                                   fill=ImageColor.getcolor(style["box"], "RGBA"))
        for part, strong in parts:
            draw.text((left, top), part, font=face, fill=style["accent"] if strong else style["color"], stroke_width=int(style["stroke"]), stroke_fill="#000000c0")
            left += draw.textlength(part, font=face)
    return sheet


def captions(film: dict, ends: dict[int, float], seconds: float) -> list[tuple[float, float, Image.Image]]:
    """Every caption with the seconds it is seen from and to."""
    shown, base = [], {**DEFAULT, **film.get("caption", {})}
    for index, line in enumerate(film["lines"]):
        if not line.get("show"):
            continue
        until = float(line.get("until", ends.get(index, line["at"] + 2)))
        style = {**base, **{key: line[key] for key in DEFAULT if key in line}}
        shown.append((float(line["at"]), min(until, seconds), caption(line["show"], style)))
    return shown


def draw_over(picture: Path, shown: list[tuple[float, float, Image.Image]], out: Path, folder: Path) -> None:
    """Encode the picture once with its captions, each rising a little as it arrives, under the 12 MB a post may weigh."""
    seconds = length_of(picture)
    inputs, chain, last = ["-i", str(picture)], [f"[0:v]fps={FPS},scale={W}:{H}:flags=lanczos,setsar=1[v0]"], "v0"
    for index, (start, end, sheet) in enumerate(shown, 1):
        file = folder / f"caption{index}.png"
        box = sheet.getbbox()
        if box is None:
            continue
        sheet.crop(box).save(file)
        inputs += ["-loop", "1", "-framerate", str(FPS), "-t", f"{end - start:.3f}", "-i", str(file)]
        chain.append(f"[{index}:v]format=rgba,fade=in:st=0:d=0.12:alpha=1,setpts=PTS+{start:.3f}/TB[c{index}]")
        chain.append(f"[{last}][c{index}]overlay=x={box[0]}:y='{box[1]}+18*pow(1-min(1,max(0,(t-{start:.3f})/0.22)),3)':enable='between(t,{start:.3f},{end:.3f})':eof_action=pass[v{index}]")
        last = f"v{index}"
    chain.append(f"[{last}]format=yuv420p[out]")
    ceiling = int(11_000_000 * 8 / seconds / 1000) - 200
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(chain), "-map", "[out]", "-t", f"{seconds:.3f}", "-an",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-maxrate", f"{ceiling}k", "-bufsize", f"{ceiling * 2}k", "-r", str(FPS),
                    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", str(out)], check=True)


def main() -> None:
    """Speak, caption, mix, and encode the film that a JSON file describes."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("film", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--cover", type=Path)
    parser.add_argument("--voice-only", action="store_true")
    parser.add_argument("--still", help="captioned moments instead of the film, as seconds with commas")
    arguments = parser.parse_args()
    film, folder = json.loads(arguments.film.read_text(encoding="utf-8")), arguments.film.resolve().parent
    said, ends, busy = spoken(film, folder), {}, 0.0
    for line, sound in said:
        end = line["at"] + len(sound) / RATE
        ends[film["lines"].index(line)] = end
        print(f"{line['at']:6.2f} to {end:6.2f}  {line['say']}")
        if line["at"] < busy - 0.02:
            raise SystemExit(f"this line starts before the one above it ends at {busy:.2f}: move it")
        busy = end
    if arguments.voice_only:
        return
    picture = folder / film["picture"]
    seconds = length_of(picture)
    if busy > seconds:
        raise SystemExit(f"the voice ends at {busy:.2f}, after the picture ends at {seconds:.2f}")
    shown = captions(film, ends, seconds)
    if arguments.still:
        times = [float(t) for t in arguments.still.split(",")]
        sheet = Image.new("RGB", (432 * len(times), 768))
        for index, t in enumerate(times):
            raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(picture), "-frames:v", "1", "-vf", f"scale={W}:{H}", "-f", "rawvideo",
                                  "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
            frame = Image.frombytes("RGB", (W, H), raw).convert("RGBA")
            for start, end, words in shown:
                if start <= t < end:
                    frame.alpha_composite(words)
            sheet.paste(frame.convert("RGB").resize((432, 768), Image.Resampling.LANCZOS), (432 * index, 0))
        sheet.save(arguments.out or folder / "still.jpg", quality=92)
        return
    out = arguments.out or folder / "film.mp4"
    voice, rest = np.zeros((round(seconds * RATE), 2)), np.zeros((round(seconds * RATE), 2))
    for line, sound in said:
        place(voice, sound, line["at"])
    with tempfile.TemporaryDirectory() as name:
        work = Path(name)
        if voice.any():
            voice = sosfilt(butter(2, 75, "highpass", fs=RATE, output="sos"), voice, axis=0)
            voice /= np.max(np.abs(voice)) / 0.6
            soundfile.write(work / "voice.wav", voice, RATE, subtype="FLOAT")
        for key, margin, threshold, ratio in (("music", float(film.get("music_under", 15)), 0.025, 3), ("effects", 11.0, 0.05, 1.8)):
            if film.get(key):
                layer = np.zeros_like(rest)
                place(layer, read(folder / film[key]), 0)
                rest += under(duck(layer, work / "voice.wav", work, threshold, ratio), voice, margin) if voice.any() else layer
        draw_over(picture, shown, work / "captioned.mp4", work)
        finish(work / "captioned.mp4", out, voice, rest)
    if arguments.cover:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(film.get("cover_at", 1)), "-i", str(out), "-frames:v", "1", "-q:v", "2", str(arguments.cover)], check=True)


if __name__ == "__main__":
    main()
