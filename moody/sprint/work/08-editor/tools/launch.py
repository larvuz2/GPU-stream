# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Cut the film at the top of the launch page, card L19, from four passed videos, with one sound under all of it.

    /opt/moody-tools/bin/python moody/sprint/work/08-editor/tools/launch.py [--sheet sheet.jpg]

The order is the Launch lead's (`L19-launch-video.md`). The pictures are the Sound designer's mixed files; their sound
is not joined, since each has music of its own in a key and a place in its bar that the next does not share. It is made
again from the same sources instead: the Demo maker's voice lines and effects on their own times, V25's passes and
hits on its changes of look, and one bed from the Sound designer's `split.py` that runs from the first frame to the
last and lands on the end card. A pass-by covers each join. Each part starts and ends between two spoken lines.

The last frame is held so that the address stays long enough to read, and "The studio chat is an illustration." sits
under the chat wherever the chat is on screen. That line is below the sprint's safe box on purpose: the film is for a
page, where nothing covers it.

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

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "media"
MOST_BYTES = 12_000_000
FONT = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"
NOTE = "The studio chat is an illustration."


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
    Part("V25", 21.0, 24.0, hold=1.5),
)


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
    length = sum(part.seconds for part in PARTS)
    spoken, effects = (np.zeros((round(length * rate), 2)) for _ in range(2))
    at, level, quiet_from = 0.0, 0.3, 0.0
    for part in PARTS:
        if at:
            synth.place(effects, synth.whoosh(0.5, round(at)), at - 0.25, 0.18)
        if part.card == "V25":
            quiet_from = quiet_from or at
            for change in (3.0, 6.0, 9.0):
                if part.start < change < part.end:
                    synth.place(effects, synth.whoosh(0.5, int(change)), at + change - part.start - 0.25, 0.2)
                    synth.place(effects, synth.boom(62, 0.7, int(change)), at + change - part.start, 0.2)
            if part.start == 21.0:
                synth.place(effects, synth.boom(52, 1.8), at, 0.35)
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
    end = length - PARTS[-1].seconds
    music = split.bed(split.Card(length, end, (split.C, split.G, split.AM, split.F), ()))
    key = work / "key.wav"
    synth.write(key, spoken)
    music = mix.under(mix.duck(music, key, work, 0.025, 4), spoken, 13)
    # Nobody speaks from the street on, so the bed comes up to carry it.
    lift = np.interp(np.arange(len(music)) / rate, (quiet_from - 0.5, quiet_from + 0.5), (1.0, 10 ** (5 / 20)))
    return spoken, music * lift[:, None] + mix.duck(effects, key, work, 0.05, 1.8)


def picture(work: Path, out: Path) -> None:
    """Join the parts' pictures, with the note under the chat."""
    inputs, graph, chats, at = [], [], [], 0.0
    for index, part in enumerate(PARTS):
        inputs += ["-i", str(work / f"{part.card}.mp4")]
        graph.append(
            f"[{index}:v]trim=start={part.start}:end={part.end},setpts=PTS-STARTPTS,fps=30,"
            f"tpad=stop_mode=clone:stop_duration={part.hold}[v{index}]"
        )
        if part.chat:
            chats.append(f"between(t,{at - 0.01:.3f},{at + part.chat - 0.02:.3f})")
        at += part.seconds
    joined = "".join(f"[v{index}]" for index in range(len(PARTS)))
    graph.append(
        f"{joined}concat=n={len(PARTS)}:v=1:a=0,drawtext=fontfile={FONT}:text='{NOTE}':fontsize=28:"
        f"fontcolor=0x9a98a6:x=(w-text_w)/2:y=1888:enable='{'+'.join(chats)}'[out]"
    )
    most = int(MOST_BYTES * 8 * 0.95 / at) - 192_000
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(graph), "-map", "[out]", "-an",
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
        "claims": [claim for source in sources for claim in source["claims"]],
        "credits": list(dict.fromkeys(credit for source in sources for credit in source["credits"])),
        "parts": [{"card": p.card, "from": p.start, "to": p.end, "hold": p.hold} for p in PARTS],
        "page_note": f"{NOTE} It is also written in the picture, under the chat.",
        "seconds": round(sum(part.seconds for part in PARTS), 2),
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
