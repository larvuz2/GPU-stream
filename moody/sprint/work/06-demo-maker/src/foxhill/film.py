# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V88: a fox poster that comes apart into its layers, has its sky swapped, and shows that one gray looks two ways.

    film.py voice <dir>     speaks the lines into <dir>/voice.wav and lists the words (`captions.json`)
    film.py render <dir>    writes `silent.mp4` from the layers `draw.ts` left in <dir>
    film.py sound <dir>     writes `mix.wav`: the voice over a small band of recorded instruments

Every picture of the poster is VectorCraft's own export of one layer (`draw.ts`); this script only places those
sheets in space, moves the camera, and writes the words. A frame is a pure function of its time. `<dir>` also needs
`read_aloud.py` from the Scout's branch and `band.py` from the video factory.
"""

import json
import math
import subprocess
import sys
from functools import lru_cache
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import soundfile
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FPS, W, H, RATE = 30, 1080, 1920, 48_000
SECONDS = 25.6
# The picture is written on its own clock: it runs 2.5 times as fast while the sheets first stand apart
HURRY, SWAP, SAVED = 1.4, 4.9, 2.1
# Where the day's half of the split poster ends, as a part of its width: down the middle of the fox's coat
SPLIT = 0.42
CTA = "No camera ever met this fox. Chat one into a video of your own."
LINES = [
    (0.05, "Keep your eye on this fox."),
    (1.68, "It comes apart in layers."),
    (3.33, "Now swap the sky."),
    (4.80, "Did the fox just turn pale?"),
    (6.80, "Half day, half night. Which side is darker?"),
    (9.90, "Neither. Take both skies away. One gray."),
    (13.00, "Your eye judges a color by its surroundings."),
    (15.65, "Drawn as layers in VectorCraft, one of Moody's apps."),
    (18.95, CTA),
    (23.05, "Moody dot tools."),
]
# The flat poster: its width and height on screen, and where its center sits
PW, PH, CX, CY = 780, 1387, 540, 934
ART_W, ART_H = 810, 1440
FOCAL = 3000.0
NEUTRAL = (84, 78, 94)
# The part of VectorCraft's window the film shows, and in it the artboard
WINDOW = (135, 12, 1638, 1545)
BOARD = (202, 360, 751, 1338)
DIR = Path(".")


def clock(t: float) -> float:
    """The picture's own time at second `t` of the film."""
    landed = SWAP - SAVED
    if t >= landed:
        return t + SAVED
    return t if t < HURRY else HURRY + (t - HURRY) * (SWAP - HURRY) / (landed - HURRY)


def smooth(x: float) -> float:
    """Eases 0 to 1, clamped outside."""
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def ramp(t: float, start: float, length: float) -> float:
    """0 before `start`, eased to 1 over `length` seconds."""
    return smooth((t - start) / length)


def keys(t: float, points: list[tuple[float, float]]) -> float:
    """Eases between `(time, value)` keys."""
    if t <= points[0][0]:
        return points[0][1]
    for (a, x), (b, y) in zip(points, points[1:]):
        if t < b:
            return x + (y - x) * smooth((t - a) / (b - a))
    return points[-1][1]


@lru_cache(maxsize=None)
def layer(name: str) -> Image.Image:
    """One exported layer, at a size a little over what the screen shows of it."""
    return Image.open(DIR / f"{name}.png").convert("RGBA").resize((972, 1728), Image.Resampling.LANCZOS)


@lru_cache(maxsize=None)
def wall() -> Image.Image:
    """The studio wall behind the poster: deep plum with one warm pool of light."""
    y, x = np.mgrid[0:H, 0:W].astype(float)
    pool = np.exp(-(((x - 400) / 620) ** 2 + ((y - 700) / 850) ** 2))
    base = np.stack([26 + 70 * pool, 18 + 40 * pool, 36 + 36 * pool], axis=2)
    base += np.random.default_rng(88).uniform(-1.2, 1.2, base.shape[:2])[..., None]
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


def project(x: float, y: float, z: float, pose: dict) -> tuple[float, float]:
    """Where a point of the poster's space lands on screen; `x`, `y` in flat screen pixels from the poster's center."""
    a, b = math.radians(pose["yaw"]), math.radians(pose["pitch"])
    x, z = x * math.cos(a) + z * math.sin(a), -x * math.sin(a) + z * math.cos(a)
    y, z = y * math.cos(b) - z * math.sin(b), y * math.sin(b) + z * math.cos(b)
    k = FOCAL / (FOCAL + z) * pose["scale"]
    return CX + pose["dx"] + x * k, CY + pose["dy"] + y * k


def coefficients(screen: list[tuple[float, float]], source: list[tuple[float, float]]) -> list[float]:
    """PIL's eight perspective coefficients, mapping a screen point back to a source point."""
    rows, out = [], []
    for (x, y), (u, v) in zip(screen, source):
        rows.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        rows.append([0, 0, 0, x, y, 1, -v * x, -v * y])
        out += [u, v]
    return np.linalg.solve(np.array(rows), np.array(out)).tolist()


def corners(depth: float, pose: dict, shift: float = 0.0) -> list[tuple[float, float]]:
    """The screen corners of a sheet at `depth` (positive is away), slid `shift` screen pixels sideways."""
    return [project(sx * PW / 2 + shift, sy * PH / 2, depth, pose) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def sheet(frame: Image.Image, art: Image.Image, quad: list, spread: float, glass: bool, alpha: float = 1.0) -> None:
    """Lays one sheet on the frame: its shadow and pane while the poster is apart, then its art."""
    if alpha <= 0:
        return
    w, h = art.size
    source = [(0, 0), (w, 0), (w, h), (0, h)]
    warped = art.transform((W, H), Image.Transform.PERSPECTIVE, coefficients(quad, source), Image.Resampling.BICUBIC)
    if alpha < 1:
        warped.putalpha(warped.getchannel("A").point(lambda p: round(p * alpha)))
    apart = min(spread * 1.4, 1.0) * alpha
    if apart > 0.02:
        small = warped.getchannel("A").resize((W // 8, H // 8)).filter(ImageFilter.GaussianBlur(3))
        small = small.point(lambda p: round(p * 0.5 * apart))
        shade = Image.new("RGBA", (W, H), (8, 4, 16, 255))
        shade.putalpha(small.resize((W, H), Image.Resampling.BILINEAR))
        frame.alpha_composite(shade, (0, 0), (0, 0))
        if glass:
            pane = Image.new("RGBA", (W, H))
            draw = ImageDraw.Draw(pane)
            draw.polygon(quad, fill=(220, 228, 255, round(20 * apart)))
            draw.line([*quad, quad[0]], fill=(235, 240, 255, round(150 * apart)), width=3, joint="curve")
            frame.alpha_composite(pane)
    frame.alpha_composite(warped)


def pose_at(t: float) -> dict:
    """The camera and how far the sheets stand apart at time `t`."""
    spread = keys(t, [(0, 0.30), (1.6, 1.0), (5.7, 1.0), (7.0, 0.0), (20.9, 0.0), (22.4, 0.8), (24.6, 0.8), (26.0, 0.0)])
    yaw = keys(t, [(0, -12), (2.0, -42), (4.6, -31), (6.0, -36), (7.1, 0), (21.0, 0), (22.6, -28), (24.8, -18), (26.2, 0)])
    breathe = math.sin(t * 1.3)
    push = keys(t, [(6.9, 1.0), (8.8, 1.05), (9.3, 1.0), (11.8, 1.04), (15.0, 1.0), (17.7, 1.06)])
    return {
        "spread": spread,
        "yaw": yaw + 1.8 * breathe * (1 - spread),
        "pitch": -5 * spread + 0.7 * math.cos(t * 0.9),
        "scale": 1 - 0.28 * spread + (push - 1),
        "dx": -42 * spread,
        "dy": 10 * spread,
    }


def sky(t: float) -> list[tuple[str, float, tuple[float, float], float]]:
    """The sky sheets at `t`: `(layer, sideways slide, (left, right) part of the artboard, opacity)`."""
    whole, left, right = (0.0, 1.0), (0.0, SPLIT), (SPLIT, 1.0)
    if t < 4.9:
        return [("day", 0.0, whole, 1.0)]
    if t < 6.1:
        a = ramp(t, 4.9, 1.0)
        return [("day", -950 * a, whole, 1.0), ("night", 950 * (1 - a), whole, 1.0)]
    if t < 8.9:
        return [("night", 0.0, whole, 1.0)]
    if t < 12.45:
        # day comes across from the left as far as the fox's middle
        a = ramp(t, 8.9, 0.8)
        return [("night", 0.0, whole, 1.0), ("day", -PW * SPLIT * (1 - a), left, a)]
    if t < 15.0:
        a = ramp(t, 12.45, 0.7)
        return [("day", -900 * a, left, 1.0), ("night", 900 * a, right, 1.0)]
    if t < 20.9:
        a = ramp(t, 15.0, 0.8)
        return [("day", -900 * (1 - a), left, 1.0), ("night", 900 * (1 - a), right, 1.0)]
    # under the call to action the two skies take turns, sliding over each other
    turns = [(21.0, "day"), (22.6, "night"), (24.2, "day"), (25.8, "night")]
    now, since, before = "night", 0.0, "night"
    for at, name in turns:
        if t >= at:
            before, now, since = now, name, at
    a = ramp(t, since, 0.7)
    out = [(before, 0.0, whole, 1.0)] if a < 1 else []
    return [*out, (now, 950 * (1 - a), whole, 1.0)]


def art_point(x: float, y: float, depth: float, pose: dict) -> tuple[float, float]:
    """Where a point of the artboard, in its own units, lands on screen for a sheet at `depth`."""
    return project((x / ART_W - 0.5) * PW, (y / ART_H - 0.5) * PH, depth, pose)


def poster(t: float) -> Image.Image:
    """The frame's picture: the wall and the sheets."""
    pose = pose_at(t)
    spread = pose["spread"]
    frame = wall().copy()
    gap = 320 * spread + 6
    back = gap * 1.5
    if 12.45 <= t < 15.8:
        flat = Image.new("RGBA", (972, 1728), (*NEUTRAL, 255))
        sheet(frame, flat, corners(back + 1, pose), 0.0, False)
    for name, shift, (lo, hi), alpha in sky(t):
        art = layer(name)
        quad = corners(back, pose, shift)
        if (lo, hi) != (0.0, 1.0):
            art = art.crop((round(lo * 972), 0, round(hi * 972), 1728))
            quad = [project(((lo if i in (0, 3) else hi) - 0.5) * PW + shift, (-0.5 if i < 2 else 0.5) * PH, back, pose) for i in range(4)]
        sheet(frame, art, quad, spread, False, alpha)
    for i, (name, depth) in enumerate((("hills", gap * 0.5), ("fox", -gap * 0.5), ("words", -gap * 1.5))):
        # each sheet steps forward once as the line about layers is said
        nudge = 110 * math.sin(math.pi * min(max((t - 2.6 - 0.45 * i) / 0.7, 0), 1))
        sheet(frame, layer(name), corners(depth - nudge, pose), spread, True)
    return frame


@lru_cache(maxsize=None)
def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    """One of the machine's Inter faces."""
    return ImageFont.truetype(f"/usr/share/fonts/opentype/inter/{name}.otf", size)


def words(frame: Image.Image, lines: list[tuple[str, float, float, ImageFont.FreeTypeFont, tuple, float]]) -> None:
    """Draws centered lines `(text, center x, top, font, color, opacity)` over one soft shadow each."""
    over = Image.new("RGBA", frame.size)
    shadow = Image.new("RGBA", frame.size)
    for text, x, y, face, color, alpha in lines:
        if alpha <= 0:
            continue
        dark = (10, 8, 26, round(245 * alpha))
        ImageDraw.Draw(shadow).text((x, y + 4), text, font=face, fill=dark, anchor="ma", stroke_width=9, stroke_fill=dark)
        ImageDraw.Draw(over).text((x, y), text, font=face, fill=(*color, round(255 * alpha)), anchor="ma", stroke_width=2, stroke_fill=dark)
    frame.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(9)))
    frame.alpha_composite(over)


def wrapped(text: str, face: ImageFont.FreeTypeFont, width: float) -> list[str]:
    """The words broken into rows no wider than `width`, as far as each word allows."""
    out = [""]
    for word in text.split():
        joined = f"{out[-1]} {word}".strip()
        if face.getlength(joined) > width and out[-1]:
            out.append(word)
        else:
            out[-1] = joined
    return out


def rows(said: list[dict], face: ImageFont.FreeTypeFont) -> list[str]:
    """The line's words in as few rows as fit between the screen's safe edges, of lengths as even as they come."""
    text = " ".join(w["text"] for w in said).replace("Moody dot tools", "moody.tools").replace("Vector Craft", "VectorCraft")
    width = 780
    best = wrapped(text, face, width)
    while width > 300 and len(wrapped(text, face, width - 20)) == len(best):
        width -= 20
    return wrapped(text, face, width)


def captions() -> list[dict]:
    """The spoken lines with their word times."""
    return json.loads((DIR / "captions.json").read_text())


def window_shot(t: float, frame: Image.Image) -> Image.Image:
    """The poster flying into its artboard in VectorCraft's window, holding there, and flying out again."""
    a = ramp(t, 17.7, 0.6) - ramp(t, 19.65, 0.45)
    if a <= 0:
        return frame
    window = Image.open(DIR / "ui.png").convert("RGBA").crop(WINDOW)
    zoom = 1 + 0.05 * ramp(t, 18.3, 1.5)
    k = 1060 / window.width * zoom
    left, top = 10 - 1060 * (zoom - 1) * 0.6, 560 - 30 * (zoom - 1)
    bx, by = left + (BOARD[0] - WINDOW[0]) * k, top + (BOARD[1] - WINDOW[1]) * k
    bw, bh = (BOARD[2] - BOARD[0]) * k, (BOARD[3] - BOARD[1]) * k
    shown = window.resize((round(window.width * k), round(window.height * k)), Image.Resampling.LANCZOS)
    stage = wall().copy()
    stage.alpha_composite(shown, (max(round(left), 0), round(top)), (max(round(-left), 0), 0))
    # the poster's own picture travels from where it hangs to the artboard's place
    pose = pose_at(t)
    quad = corners(0, pose)
    now = frame.crop((round(quad[0][0]), round(quad[0][1]), round(quad[2][0]), round(quad[2][1])))
    board = shown.crop((round(bx - left), round(by - top), round(bx - left + bw), round(by - top + bh)))
    x0, y0 = quad[0][0] + (bx - quad[0][0]) * a, quad[0][1] + (by - quad[0][1]) * a
    w, h = (quad[2][0] - quad[0][0]) * (1 - a) + bw * a, (quad[2][1] - quad[0][1]) * (1 - a) + bh * a
    moving = Image.blend(now.resize((round(w), round(h))), board.resize((round(w), round(h))), smooth((a - 0.7) / 0.3))
    out = Image.blend(frame, stage, smooth(a / 0.7))
    out.alpha_composite(moving, (round(x0), round(y0)))
    return out


def closer(frame: Image.Image, u: float) -> Image.Image:
    """The picture brought close to the fox while its two halves are compared, so its coat is what there is to see."""
    a = ramp(u, 9.3, 0.7) - ramp(u, 11.8, 0.6)
    if a <= 0:
        return frame
    k = 1 + 0.7 * a
    x, y = art_point(360, 760, 0.0, pose_at(u))
    # the point of the coat travels toward the screen's middle as it grows
    tx, ty = x + (540 - x) * a, y + (1000 - y) * a
    return frame.transform((W, H), Image.Transform.AFFINE, (1 / k, 0, x - tx / k, 0, 1 / k, y - ty / k), Image.Resampling.BICUBIC)


def picture(n: int) -> bytes:
    """Frame `n` as raw RGB."""
    t = n / FPS
    u = clock(t)
    frame = closer(window_shot(u, poster(u)), u)
    white, gold = (255, 255, 255), (255, 214, 120)
    text = []
    # the proof: two samples of the coat, one from each half, drawn together until they are one patch
    if 12.9 <= u < 15.1:
        pose = pose_at(u)
        depth = -3.0
        spots = [art_point(290, 880, depth, pose), art_point(455, 500, depth, pose)]
        # read from the fox's own export, so the number is the swatch and not a resampled screen pixel
        colors = [layer("fox").getpixel((round(x * 1.2), round(y * 1.2)))[:3] for x, y in ((290, 880), (455, 500))]
        come = ramp(u, 13.55, 0.7)
        show = ramp(u, 12.9, 0.3) * (1 - ramp(u, 14.8, 0.3))
        over = Image.new("RGBA", frame.size)
        draw = ImageDraw.Draw(over)
        ink = (255, 214, 120, round(255 * show))
        # two patches, one per sample, that slide together until no seam is left between them
        centers = [(290 + i * (250 - 130 * come), 560) for i in range(2)]
        for (x, y), (ex, ey) in zip(spots, centers):
            draw.line((x, y, ex, ey), fill=ink, width=5)
            draw.ellipse((x - 26, y - 26, x + 26, y + 26), outline=ink, width=8)
        for (ex, ey), color in zip(centers, colors):
            draw.rectangle((ex - 60, ey - 85, ex + 60, ey + 85), fill=(*color, round(255 * show)))
        if come < 0.98:
            for ex, ey in centers:
                draw.rectangle((ex - 60, ey - 85, ex + 60, ey + 85), outline=ink, width=6)
        else:
            draw.rectangle((230, 475, 470, 645), outline=ink, width=8)
        frame.alpha_composite(over)
        text.append(("same gray", 350, 665, font("InterDisplay-Black", 56), white, show * ramp(u, 14.0, 0.3)))
    face = font("InterDisplay-Black", 66)
    said = captions()
    for i, (line, after) in enumerate(zip(said, said[1:] + [None])):
        if i == len(said) - 1:
            continue
        until = min(line["end"] + 0.35, after["start"] - 0.04)
        if line["start"] - 0.05 <= t < until:
            a = smooth((t - line["start"] + 0.05) / 0.12) if line["start"] > 0.2 else 1.0
            broken = rows(line["words"], face)
            top = 262 if not 17.7 <= u < 20.1 else 290
            text += [(row, 510, top + 78 * j, face, gold if line["start"] > 18.9 else white, a) for j, row in enumerate(broken)]
    if u >= 25.05:
        a = ramp(u, 25.05, 0.25)
        text.append(("moody.tools", 510, 262, font("InterDisplay-Black", 118), white, a))
    words(frame, text)
    return frame.convert("RGB").tobytes()


def start_worker(folder: Path) -> None:
    """Tells a render worker where the layers are."""
    global DIR
    DIR = folder


def render() -> None:
    """Writes the picture to `silent.mp4`."""
    ffmpeg = subprocess.Popen(
        ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", str(DIR / "silent.mp4")],
        stdin=subprocess.PIPE,
    )
    with Pool(4, start_worker, (DIR,)) as pool:
        for raw in pool.imap(picture, range(round(SECONDS * FPS)), chunksize=4):
            ffmpeg.stdin.write(raw)
    ffmpeg.stdin.close()
    if ffmpeg.wait():
        raise SystemExit("ffmpeg failed")


def speak() -> None:
    """Speaks each line at its time into `voice.wav` and writes `captions.json`."""
    sys.path.insert(0, str(DIR))
    import read_aloud

    voice = np.zeros(round(SECONDS * RATE))
    out = []
    for start, line in LINES:
        (DIR / "line.txt").write_text(line)
        sys.argv = ["read_aloud", str(DIR / "line.txt"), "--out", str(DIR / "say"), "--voice", "af_heart"]
        read_aloud.main()
        audio, rate = soundfile.read(DIR / "say.wav")
        audio = np.interp(np.arange(round(len(audio) / rate * RATE)) / RATE, np.arange(len(audio)) / rate, audio)
        i = round(start * RATE)
        voice[i : i + len(audio)] += audio[: len(voice) - i]
        said = json.loads((DIR / "say.words.json").read_text())["words"]
        out.append({"start": start, "end": round(start + len(audio) / RATE, 2), "words": said})
        print(start, out[-1]["end"], " ".join(w["text"] for w in said))
    soundfile.write(DIR / "voice.wav", voice, RATE)
    (DIR / "captions.json").write_text(json.dumps(out))


def sound() -> None:
    """Writes `mix.wav`: a music box, a nylon guitar, and a cello that change with the sky, under the voice."""
    sys.path.insert(0, str(DIR))
    from band import Band

    band = Band(bpm=96, seed=88, room=0.4)
    beat = 60 / 96
    day, night = [["D3", "A3", "D4", "F#4"], ["G2", "D3", "G3", "B3"]], [["B2", "F#3", "B3", "D4"], ["E3", "B3", "E4", "G4"]]
    guitar, bass, box = [], [], []
    for bar in range(11):
        at = clock(bar * 4 * beat)
        chords = night if 6.0 <= at < 8.8 or 9.0 <= at < 12.0 else day
        chord = chords[bar % 2]
        guitar += [(bar * 4 + i * 0.5, 1.0, chord[[0, 1, 2, 3, 2, 1, 2, 3][i]], 0.45 if i else 0.6) for i in range(8)]
        bass.append((bar * 4, 4, chord[0], 0.4))
    for at, notes in ((2.6, ["D5"]), (3.05, ["F#5"]), (3.5, ["A5"]), (4.95, ["A5", "D6"]), (8.95, ["B5"]), (12.45, ["G5"]), (13.55, ["D5", "A5"]),
                      (15.05, ["E5"]), (17.75, ["A5"]), (21.0, ["D6"]), (25.1, ["D5", "F#5", "A5", "D6"])):
        # cues are written on the picture's clock
        box.append(((at - SAVED if at >= SWAP else HURRY + (at - HURRY) * 0.4 if at > HURRY else at) / beat, 3, notes, 0.55))
    band.play("nylon guitar", guitar, pan=-0.2)
    band.play("cello", bass, pan=0.25, swell=0.3)
    band.play("music box", box, pan=0.15)
    music = band.render(SECONDS)
    voice, _ = soundfile.read(DIR / "voice.wav")
    n = len(voice)
    music = music[:n] / max(np.abs(music).max(), 1e-6)
    loud = np.convolve(np.abs(voice), np.ones(4800) / 4800, "same")
    bed = music * (0.34 * (1 - 0.55 * np.minimum(loud * 20, 1)))[: len(music), None]
    fade = np.minimum((SECONDS - np.arange(len(bed)) / RATE) / 1.0, 1).clip(0)
    mix = bed * fade[:, None] + voice[: len(bed), None]
    soundfile.write(DIR / "mix.wav", mix * 0.8 / np.abs(mix).max(), RATE)


if __name__ == "__main__":
    DIR = Path(sys.argv[2])
    {"voice": speak, "render": render, "sound": sound}[sys.argv[1]]()
