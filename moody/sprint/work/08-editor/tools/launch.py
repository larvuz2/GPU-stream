# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Cut the film at the top of the launch page, cards L19 and E24, from four passed videos, with one sound under all of it.

    /opt/moody-tools/bin/python moody/sprint/work/08-editor/tools/launch.py [--sheet sheet.jpg]

The order is the Launch lead's (`L19-launch-video.md`). A stranger has to know what Moody is at once, so the film
opens on the home page's own two lines, and each of the four parts then carries a white label. The ending shows the
four results again, half a second each, and puts the address on a bright, moving picture. A still of a result that
only exists above a studio chat is cropped out of it, so that the ending holds no chat.

The pictures are the Sound designer's mixed files; their sound is not joined, since each has music of its own in a
key and a place in its bar that the next does not share. It is made again instead: the Demo maker's voice lines and
effects on their own times, under the Sound designer's one bed for this film, `L19-bed.flac`, whose beats land on
the joins. A pass-by covers each join. Each part starts and ends between two spoken lines.

"The studio chat is an illustration." sits under the chat wherever the chat is on screen. That line is below the
sprint's safe box on purpose: the film is for a page, where nothing covers it.

Needs ``setup.py`` run and the Sound designer's and Demo maker's branches fetched. Writes ``L19-launch.mp4`` and
``L19-launch.json`` into this seat's ``media``, and exits with an error if the film misses the card's length, its
size, or the sprint's loudness.
"""

from __future__ import annotations

import argparse
import importlib
import json
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "media"
MOST_BYTES = 12_000_000
FONT = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"
NOTE = "The studio chat is an illustration."
BOLD = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
INK, BRAND = (13, 12, 17), (217, 255, 110)
FLASH, CARD_SECONDS = 0.5, 2.5
# The card after the flashes: the lighthouse's clean, moving seconds, held on its last frame to fill the time. It
# starts after V35's last caption has left the frame.
CARD_FROM, CARD_TO = 13.05, 14.4


@dataclass(frozen=True)
class Label:
    """A white plate of words from `start` to `end` of the film, its top at `y`, never smaller than `box`."""

    lines: tuple[tuple[str, int], ...]
    start: float
    end: float
    y: int = 280
    box: tuple[int, int, int, int] | None = None


LABELS = (
    # Covers V35's own label, which the home page's words replace for the first three seconds.
    Label((("Moody, your creative agent", 54), ("Describe it. Moody builds it with you.", 40)), 0.0, 3.2, y=270, box=(80, 270, 945, 405)),
    Label((("Pick the look first", 50),), 3.2, 6.2),
    # Covers V37's own label, and says at the join that the table is the same product, not another film's advertisement.
    Label((("Not only films", 54), ("Ask Blender for a table", 40)), 12.8, 16.9, y=262, box=(232, 266, 848, 402)),
    Label((("Describe your flat. Get a drawn plan.", 40),), 25.0, 27.0, y=252),
    # Covers the street's own "ONE STREET" plate and leaves the name of its look in sight.
    Label((("One street. Four looks.", 56),), 35.3, 38.3, box=(148, 284, 884, 436)),
)
# (card, second of it, the part of its frame as left, top, width, height) for each result the ending shows again.
RESULTS = (("V35", 13.6, None), ("V37", 12.5, (236, 0, 585, 1040)), ("V41", 7.5, (0, 0, 1080, 995)), ("V25", 10.0, None))


@dataclass(frozen=True)
class Part:
    """One stretch of a passed video: from `start` to `end` of it, then `hold` seconds of its last frame.

    `chat` is how long, from the part's start, the studio chat is on screen.
    """

    card: str
    start: float
    end: float
    chat: float = 0.0
    hold: float = 0.0

    @property
    def seconds(self) -> float:
        """How long the part lasts in the film."""
        return self.end - self.start + self.hold


PARTS = (
    Part("V35", 0.0, 12.8, chat=10.4),
    Part("V37", 0.0, 12.2, chat=12.2),
    Part("V41", 4.6, 14.9, chat=10.3),
    Part("V25", 0.0, 10.5),
)
ENDING = sum(part.seconds for part in PARTS)
LENGTH = ENDING + len(RESULTS) * FLASH + CARD_SECONDS


def git(path: str, seat: str) -> bytes:
    """A file of a seat's work, as its branch has it."""
    spec = f"origin/claude/sprint-{seat}:moody/sprint/work/{seat}/{path}"
    return subprocess.run(["git", "-C", str(HERE), "show", spec], capture_output=True, check=True).stdout


def fetched(work: Path) -> tuple[Any, Any, Any]:
    """The Sound designer's `synth`, `mix`, and `split` modules, and every source laid out in `work`."""
    tools = work / "tools"
    tools.mkdir()
    for name in ("synth.py", "mix.py", "split.py"):
        (tools / name).write_bytes(git(f"tools/{name}", "07-sound-designer"))
    for card in {part.card for part in PARTS}:
        (work / f"{card}.mp4").write_bytes(git(f"media/{card}.mp4", "07-sound-designer"))
    # The maker's script finds `say.py` three folders above itself, as in their tree.
    script = work / "sprint" / "work" / "06-demo-maker" / "src" / "sound.py"
    script.parent.mkdir(parents=True)
    script.write_bytes(git("src/sound.py", "06-demo-maker"))
    (work / "sprint" / "tools").mkdir()
    (work / "sprint" / "tools" / "say.py").write_bytes((HERE.parents[2] / "tools" / "say.py").read_bytes())
    sys.path.insert(0, str(tools))
    return tuple(importlib.import_module(name) for name in ("synth", "mix", "split"))


def soundtrack(work: Path, synth: Any, mix: Any, split: Any) -> tuple[np.ndarray, np.ndarray]:
    """The voice, and everything else, for the whole film."""
    rate = synth.RATE
    spoken, effects = (np.zeros((round(LENGTH * rate), 2)) for _ in range(2))
    at, level, quiet_from = 0.0, 0.3, 0.0
    for part in PARTS:
        if at:
            synth.place(effects, synth.whoosh(0.5, round(at)), at - 0.25, 0.18)
        if part.card == "V25":
            quiet_from = at
            for change in (3.0, 6.0, 9.0):
                synth.place(effects, synth.whoosh(0.5, int(change)), at + change - 0.25, 0.16)
        else:
            audio = work / part.card
            script = work / "sprint" / "work" / "06-demo-maker" / "src" / "sound.py"
            subprocess.run([sys.executable, "-I", str(script), str(audio), part.card.lower()], check=True, capture_output=True)
            voice = synth.filtered(mix.load(audio / "voice" / "voice.wav"), synth.HighpassFilter(75))
            level = 0.6 / np.abs(voice).max()
            synth.place(spoken, voice[round(part.start * rate) : round(part.end * rate)], at, level)
            for effect, when, gain, *cut in split.CARDS[part.card].effects:
                if part.start <= when < part.end:
                    sound = mix.load(audio / "sfx" / f"{effect}.wav")
                    most = min(cut[0] if cut else part.end - when, part.end - when)
                    sound = sound[: round(most * rate)].copy()
                    fade = min(len(sound), rate // 20)
                    sound[-fade:] *= np.linspace(1, 0, fade)[:, None]
                    synth.place(effects, sound, at + when - part.start, level * 10 ** (gain / 20))
        at += part.seconds
    for number in range(len(RESULTS)):
        synth.place(effects, synth.boom(62, 0.5, number), ENDING + number * FLASH, 0.2)
    bed = work / "bed.flac"
    bed.write_bytes(git("media/L19-bed.flac", "07-sound-designer"))
    music = mix.load(bed)[: len(spoken)]
    key = work / "key.wav"
    synth.write(key, spoken)
    music = mix.under(mix.duck(music, key, work, 0.025, 4), spoken, 13)
    # Nobody speaks from the street on, so the bed comes up to carry it.
    lift = np.interp(np.arange(len(music)) / rate, (quiet_from - 0.5, quiet_from + 0.5), (1.0, 10 ** (5 / 20)))
    return spoken, music * lift[:, None] + mix.duck(effects, key, work, 0.05, 1.8)


def plate(label: Label, out: Path) -> None:
    """Draw the label as a frame-sized transparent picture: dark words on a white, rounded plate."""
    frame = Image.new("RGBA", (1080, 1920))
    draw = ImageDraw.Draw(frame)
    fonts = [ImageFont.truetype(BOLD, size) for _, size in label.lines]
    heights = [round(size * 1.3) for _, size in label.lines]
    wide = max(draw.textlength(text, font=font) for (text, _), font in zip(label.lines, fonts))
    edges = [540 - wide / 2 - 38, label.y, 540 + wide / 2 + 38, label.y + sum(heights) + 44]
    if label.box:
        edges = [min(edges[0], label.box[0]), min(edges[1], label.box[1]), max(edges[2], label.box[2]), max(edges[3], label.box[3])]
    if edges[0] < 0 or edges[1] < 250 or edges[2] > 950:
        sys.exit(f"a label leaves the safe box: {label.lines}")
    draw.rounded_rectangle(edges, 30, fill="white")
    middle, top = (edges[0] + edges[2]) / 2, (edges[1] + edges[3] - sum(heights)) / 2
    for (text, _), font, height in zip(label.lines, fonts, heights):
        draw.text((middle, top + height / 2), text, font=font, fill=INK, anchor="mm")
        top += height
    frame.save(out)


def address(out: Path) -> None:
    """Draw the end card's words over a clear frame: the name, then what to do."""
    frame = Image.new("RGBA", (1080, 1920))
    draw = ImageDraw.Draw(frame)
    name, ask = ImageFont.truetype(BOLD, 110), ImageFont.truetype(BOLD, 72)
    draw.rounded_rectangle((300, 890, 780, 1060), 40, fill="white")
    draw.text((540, 975), "Moody", font=name, fill=INK, anchor="mm")
    draw.rounded_rectangle((180, 1100, 900, 1240), 70, fill=BRAND)
    draw.text((540, 1170), "Open moody.tools", font=ask, fill=INK, anchor="mm")
    frame.save(out)


def still(work: Path, card: str, second: float, crop: tuple[int, int, int, int] | None, out: Path) -> None:
    """One result as a full frame: the frame itself, or `crop` of it, filled out to 1080x1920.

    A crop as narrow as the frame's own shape is scaled up; a wider one is set on its own background color.
    """
    frame = work / "frame.png"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-ss", str(second), "-i", str(work / f"{card}.mp4"), "-frames:v", "1", str(frame)],
        check=True,
    )
    shown = Image.open(frame).convert("RGB")
    if crop:
        left, top, width, height = crop
        shown = shown.crop((left, top, left + width, top + height))
        if width * 1920 <= height * 1080 * 1.01:
            shown = shown.resize((1080, 1920), Image.Resampling.LANCZOS)
        else:
            canvas = Image.new("RGB", (1080, 1920), shown.getpixel((8, 8)))
            canvas.paste(shown, (0, (1920 - height) // 2))
            shown = canvas
    shown.save(out)


def picture(work: Path, out: Path) -> None:
    """Join the parts and the ending, with the labels and the note under the chat."""
    inputs, graph, chats, at = [], [], [], 0.0
    for index, part in enumerate(PARTS):
        inputs += ["-i", str(work / f"{part.card}.mp4")]
        graph.append(f"[{index}:v]trim=start={part.start}:end={part.end},setpts=PTS-STARTPTS,fps=30,setsar=1[v{index}]")
        if part.chat:
            chats.append(f"between(t,{at - 0.01:.3f},{at + part.chat - 0.02:.3f})")
        at += part.seconds
    pieces = len(PARTS)
    for number, (card, second, crop) in enumerate(RESULTS):
        shown = work / f"result{number}.png"
        still(work, card, second, crop, shown)
        inputs += ["-loop", "1", "-framerate", "30", "-t", str(FLASH), "-i", str(shown)]
        graph.append(f"[{pieces}:v]format=yuv420p,setsar=1[v{pieces}]")
        pieces += 1
    address(work / "address.png")
    inputs += ["-i", str(work / "V35.mp4"), "-i", str(work / "address.png")]
    graph.append(
        f"[{pieces}:v]trim=start={CARD_FROM}:end={CARD_TO},setpts=PTS-STARTPTS,fps=30,"
        f"tpad=stop_mode=clone:stop_duration={CARD_SECONDS - (CARD_TO - CARD_FROM):.3f}[moving]"
    )
    graph.append(f"[moving][{pieces + 1}:v]overlay,format=yuv420p,setsar=1[v{pieces}]")
    joined = "".join(f"[v{index}]" for index in range(pieces + 1))
    graph.append(
        f"{joined}concat=n={pieces + 1}:v=1:a=0,drawtext=fontfile={FONT}:text='{NOTE}':fontsize=28:"
        f"fontcolor=0x9a98a6:box=1:boxcolor=0x0b0b0b:boxborderw=8:x=(w-text_w)/2:y=1886:enable='{'+'.join(chats)}'[l0]"
    )
    for number, label in enumerate(LABELS):
        drawn = work / f"label{number}.png"
        plate(label, drawn)
        inputs += ["-i", str(drawn)]
        graph.append(f"[l{number}][{pieces + 2 + number}:v]overlay=enable='gte(t,{label.start})*lt(t,{label.end})'[l{number + 1}]")
    most = int(MOST_BYTES * 8 * 0.95 / LENGTH) - 192_000
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(graph), "-map", f"[l{len(LABELS)}]", "-an",
         "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-maxrate", str(most), "-bufsize", str(2 * most),
         "-pix_fmt", "yuv420p", str(out)],
        check=True,
    )  # fmt: skip


def record() -> dict[str, Any]:
    """The film's `.json`: what it is made of, and every claim and credit of the videos in it."""
    sources = [json.loads(git(f"media/{card}.json", "07-sound-designer")) for card in dict.fromkeys(p.card for p in PARTS)]
    return {
        "card": "L19",
        "title": "Moody, four things it does",
        "style": "montage of V35, V37, V41, and V25",
        "feature": "the film at the top of the launch page",
        "claims": [
            {
                "text": "Moody, your creative agent. Describe it. Moody builds it with you.",
                "source": "https://moody.tools/ (\"Your creative agent\", \"Describe a film, game, song, or 3D world. Moody builds it with you.\"; moody/web/src/landing/Hero.tsx)",
            },
            *(claim for source in sources[:3] for claim in source["claims"]),
            {
                "text": "One street. Four looks.",
                "source": "The film itself: clay, neon rain, ink, and cut paper, drawn by the renderer written for V25.",
            },
        ],
        "credits": list(dict.fromkeys(credit for source in sources for credit in source["credits"])),
        "parts": [{"card": p.card, "from": p.start, "to": p.end, "hold": p.hold} for p in PARTS],
        "ending": f"{', '.join(card for card, _, _ in RESULTS)} again for {FLASH} s each, then the address for {CARD_SECONDS} s",
        "page_note": f"{NOTE} It is also written in the picture, under the chat.",
        "seconds": round(LENGTH, 2),
        "sound": "final",
        "remake": "python3 moody/sprint/tools/setup.py && /opt/moody-tools/bin/python moody/sprint/work/08-editor/tools/launch.py",
    }


def main() -> None:
    """Make the film and its `.json`, and check it against the card."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sheet", type=Path, help="also write a frame a second as one picture")
    arguments = parser.parse_args()
    out = OUT / "L19-launch.mp4"
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        synth, mix, split = fetched(work)
        silent = work / "picture.mp4"
        picture(work, silent)
        spoken, rest = soundtrack(work, synth, mix, split)
        mix.finish(silent, out, spoken, rest, fade=0.4)
    facts = record()
    (OUT / "L19-launch.json").write_text(json.dumps(facts, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    lufs, peak = mix.measure(out)
    size = out.stat().st_size
    print(f"{facts['seconds']} s, {size} bytes, {lufs} LUFS, {peak} dBTP")
    if not (40 <= facts["seconds"] <= 60 and size < MOST_BYTES and abs(lufs + 14) <= 1 and peak < -1):
        sys.exit("the film misses a limit")
    if arguments.sheet:
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-i", str(out), "-vf", "fps=1,scale=216:384,tile=9x6", "-frames:v", "1", str(arguments.sheet)],
            check=True,
        )


if __name__ == "__main__":
    main()
