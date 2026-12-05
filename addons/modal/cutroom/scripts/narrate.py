# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# This file incorporates work covered by the following copyright and
# permission notice:
#
#   MIT License
#
#   Copyright (c) 2026 Bodila51
#
#   Permission is hereby granted, free of charge, to any person obtaining a copy
#   of this software and associated documentation files (the "Software"), to deal
#   in the Software without restriction, including without limitation the rights
#   to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
#   copies of the Software, and to permit persons to whom the Software is
#   furnished to do so, subject to the following conditions:
#
#   The above copyright notice and this permission notice shall be included in all
#   copies or substantial portions of the Software.
#
#   THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
#   IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
#   FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
#   AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
#   LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
#   OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
#   SOFTWARE.
"""Lay spoken lines on a video's timeline: one voice track, and the caption lines that go with it.

    cutroom narrate spec.json --out jobs/<id>/narration [--check [--lang en]]

The lines are sound files that already exist: takes of a generated voice
brought into the project folder, or recordings. This script speaks nothing.
It trims each take, speeds it up where asked, places it, and mixes the track,
with any sounds the spec lays under it.

spec.json:

    {
      "gap": 0.15,                      seconds left after a captioned line
      "tempo": 1.25,                    optional speed-up of every line, pitch kept
      "master": false,                  optional broadcast chain over the whole track
      "speakers": {"A": {"color": "FFFFFF", "tempo": 1.25}},
      "lines": [
        {"audio": "library/line-01/01-take.wav",   the take, a path in the project folder
         "text": "Wait... is that a trumpet?",      what it says
         "caption": "Wait… is that a TRUMPET?",     what is shown (default: text; "" for none)
         "who": "A",                                optional: a speaker, for its caption color
         "tempo": 1.3,                              optional: this line's own speed
         "gain": 0.8,                               optional: this take's volume (default 1)
         "at": 0.2}                                 optional: the output second it starts at
      ],
      "sounds": [
        {"audio": "library/whoosh/01.wav",          a sound that is not speech
         "at": 0,                                   the output second it starts at (default 0)
         "gain": 0.18,                              its volume (default 1)
         "length": 5.2,                             seconds of it that play (default all)
         "fade": 0.6}                               seconds its end fades over (default none)
      ]
    }

Writes `<out>/voice.wav`, the whole track at 48 kHz mono, and
`<out>/lines.json`, `[[start, end, caption, color?], ...]` in output seconds,
which the cutters take as `--voice` and `--lines` (`cut.py` with
`--lines-time output`).

A line starts at its `at`, or right after the line before it. Captioned
lines never overlap each other: one whose `at` is too early waits for the
line before it to end. A line with an empty caption is a shout or a laugh
and may lie over anything. Each take is prepared once, trimmed of the
silence around it (below -45 dB) and resampled, and kept in `<out>/cache`
under a hash of its bytes, so laying the same lines again costs nothing and
sounds the same.

A sound is laid as it is: not trimmed, not sped up, never captioned, and it
moves no line. Under `"master"` the sounds join the track after the chain,
not through it: the chain is for a voice (denoise, de-ess, compression), and
through it a whoosh would be denoised and would pump the voice's compressor,
and its `gain` would no longer be the level heard.

`--check` hears each take as prepared (trimmed, before any tempo, so a sped-up
line is judged on its natural take) with the speech model `cutroom words`
uses, and prints a line per take: `ok`, or what the text says and what was
heard in its place. Case, punctuation, apostrophes, and dashes are ignored,
and in English a number from 0 to 99 matches its words ("42", "forty-two");
larger numbers are compared as written. A line with no `text` is not judged.
The track and `lines.json` are written either way; the status is 1 when a take
differs, so the take is made again before anything is cut to it.

The narration sets the length of a cut: lay it first, read the times it
prints, then fit the footage to them.
"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

# The broadcast voice-over chain a spec turns on with "master": rumble cut, denoise, low end, less mud, presence
# and air, de-ess, compression, a little room, and a limiter. `vo_master.py` is the drier, later chain.
MASTER = (
    "highpass=f=60,afftdn=nf=-35,"
    "equalizer=f=110:t=q:w=0.9:g=5,equalizer=f=300:t=q:w=1.2:g=-3,equalizer=f=3500:t=q:w=1.0:g=3,"
    "treble=g=2:f=10000,deesser=i=0.4,"
    "acompressor=threshold=-20dB:ratio=3:attack=5:release=80:makeup=3,"
    "aecho=0.9:0.35:28|47:0.10|0.06,alimiter=limit=0.9"
)
TRIM = (
    "silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
    "silenceremove=start_periods=1:start_threshold=-45dB,areverse"
)

ONES = (
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
    "seventeen eighteen nineteen"
).split()
TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()

Placed = tuple[float, float, str, Path, str]
# A sound laid under the lines: the second it starts, its gain, the seconds of it that play, and its fade.
Sound = tuple[float, float, float, float]


def ffmpeg(*arguments: str) -> None:
    """Run FFmpeg quietly, ending the script with its words where it fails."""
    done = subprocess.run(
        ["ffmpeg", "-y", "-v", "error", *arguments],
        capture_output=True,
        text=True,
        check=False,
    )
    if done.returncode != 0:
        sys.exit(f"ffmpeg failed: {done.stderr.strip()[-600:]}")


def duration(path: str | Path) -> float:
    """A sound file's length in seconds."""
    probe = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "csv=p=0",
    ]
    done = subprocess.run(
        [*probe, str(path)], capture_output=True, text=True, check=False
    )
    return float(done.stdout.strip())


def prepared(audio: Path, cache: Path) -> Path:
    """A take trimmed of the silence around it, at 48 kHz mono, made once per file content.

    Raises:
        SystemExit: The take is not there.
    """
    if not audio.is_file():
        sys.exit(f"no such take: {audio}")
    key = hashlib.sha1(audio.read_bytes()).hexdigest()[:16]
    wav = cache / f"{key}.wav"
    if not wav.exists():
        ffmpeg("-i", str(audio), "-af", TRIM, "-ar", "48000", "-ac", "1", str(wav))
    return wav


def at_tempo(wav: Path, tempo: float) -> Path:
    """A prepared take played `tempo` times as fast at the same pitch, kept beside it."""
    if tempo == 1.0:
        return wav
    fast = wav.with_name(f"{wav.stem}.x{tempo:g}.wav")
    if not fast.exists():
        ffmpeg("-i", str(wav), "-af", f"atempo={tempo}", str(fast))
    return fast


def place(
    lines: list[dict[str, Any]], lengths: list[float], gap: float
) -> list[tuple[float, float]]:
    """Where each line starts and ends on the timeline, given each take's length.

    A line starts at its `at`, else where the last captioned line ended plus
    `gap`. A captioned line never starts before that point; an uncaptioned
    one starts wherever it says and moves nothing.
    """
    cursor, out = 0.0, []
    for line, length in zip(lines, lengths):
        captioned = bool(line.get("caption", line.get("text", "")))
        start = float(line["at"]) if "at" in line else cursor
        if captioned:
            start = max(start, cursor)
            cursor = start + length + gap
        out.append((start, start + length))
    return out


def volume(gain: float) -> str:
    """The `volume` step of a chain at `gain`, or nothing at 1."""
    return "" if gain == 1.0 else f"volume={gain:g},"


def mix_graph(
    starts: list[float],
    master: bool,
    gains: list[float] | None = None,
    sounds: list[Sound] | None = None,
) -> str:
    """The filter graph that sets each take's volume, delays it to its start, and sums the takes, then the sounds.

    The takes are inputs `0..n-1` and the sounds the inputs after them. The
    broadcast chain, if asked, runs over the summed takes alone, and the
    sounds join after it (the module docblock says why). A sound is cut to its
    length, its end faded, its volume set, and it is made 48 kHz mono before
    it is delayed to its second, so that every input of the last sum agrees.
    """
    gains = gains or [1.0] * len(starts)
    sounds = sounds or []
    chains = [
        f"[{i}:a]{volume(gain)}adelay={int(start * 1000)}:all=1[d{i}]"
        for i, (start, gain) in enumerate(zip(starts, gains))
    ]
    summed = "".join(f"[d{i}]" for i in range(len(starts)))
    voice = "[l]" if sounds else "[v]"
    graph = (
        ";".join(chains)
        + f";{summed}amix=inputs={len(starts)}:normalize=0:duration=longest"
        + ("[m]" if master else voice)
    )
    if master:
        graph += f";[m]{MASTER}{voice}"
    for k, (at, gain, length, fade) in enumerate(sounds):
        fading = f"afade=t=out:st={length - fade:g}:d={fade:g}," if fade else ""
        graph += (
            f";[{len(starts) + k}:a]atrim=end={length:g},{fading}{volume(gain)}"
            f"aformat=sample_rates=48000:channel_layouts=mono,adelay={int(at * 1000)}:all=1[s{k}]"
        )
    if sounds:
        laid = "".join(f"[s{k}]" for k in range(len(sounds)))
        graph += (
            f";[l]{laid}amix=inputs={len(sounds) + 1}:normalize=0:duration=longest[v]"
        )
    return graph


def spoken(number: int) -> str:
    """A number from 0 to 99 in English words, as the speech model may write it."""
    if number < 20:
        return ONES[number]
    tens, ones = divmod(number, 10)
    return TENS[tens - 2] + (f" {ONES[ones]}" if ones else "")


def normalized(text: str, english: bool) -> list[str]:
    """The words of a text as they are compared: lower case, without punctuation or apostrophes, dashes as spaces.

    In English, a number below 100 written in digits becomes its words, so
    "42" and "forty-two" are one; other numbers stay as written.
    """
    text = re.sub(r"['’`]", "", text.lower())
    text = re.sub(r"(?<=\d)[,.](?=\d)", "", text)
    words = re.sub(r"[^\w\s]|_", " ", text).split()
    if english:
        words = [
            part
            for word in words
            for part in (
                spoken(int(word)).split()
                if word.isdecimal() and int(word) < 100
                else [word]
            )
        ]
    return words


def judgment(text: str, heard: list[str], english: bool) -> str:
    """`ok` where a take was heard saying its text, else each place they differ as `said "..." heard "..."`.

    The two are compared as word sequences by `difflib`, so a word missed,
    added, or heard as another is named where it falls, with its neighbors
    left out; a side with no words there reads `nothing`.
    """
    said = normalized(text, english)
    got = normalized(" ".join(heard), english)
    matcher = difflib.SequenceMatcher(None, said, got, autojunk=False)

    def quoted(words: list[str]) -> str:
        return f'"{" ".join(words)}"' if words else "nothing"

    differences = [
        f"said {quoted(said[i1:i2])} heard {quoted(got[j1:j2])}"
        for op, i1, i2, j1, j2 in matcher.get_opcodes()
        if op != "equal"
    ]
    return "; ".join(differences) or "ok"


def check(
    lines: list[dict[str, Any]], natural: list[Path], language: str | None
) -> bool:
    """Hear each prepared take and print whether it says its text; whether every take with a text does.

    The speech model is imported here, so that laying a track needs none.
    """
    from words import heard

    good = True
    for number, (line, take) in enumerate(zip(lines, natural), 1):
        name = f"{number:02d} {line['audio']}"
        if not line.get("text"):
            print(f"{name}: no text, not judged")
            continue
        words, spoken_in, _ = heard(str(take), language=language)
        verdict = judgment(
            line["text"], [word["w"] for word in words], spoken_in == "en"
        )
        print(f"{name}: {verdict}")
        good = good and verdict == "ok"
    return good


def laid_sounds(spec: dict[str, Any]) -> tuple[list[Path], list[Sound]]:
    """The spec's sounds, their files and how each is laid, a length never past the file's end.

    Raises:
        SystemExit: A sound names no file or one that is not there, starts
            before 0, or has a length or a fade that is not a span of time.
    """
    paths, sounds = [], []
    for sound in spec.get("sounds", []):
        path = Path(sound.get("audio", ""))
        if not path.is_file():
            sys.exit(f"no such sound: {sound.get('audio', '(no audio)')}")
        at = float(sound.get("at", 0))
        length = min(float(sound.get("length", 1e9)), duration(path))
        fade = min(float(sound.get("fade", 0)), length)
        if at < 0 or length <= 0 or fade < 0:
            sys.exit(
                f"{path}: a sound starts at 0 or later, plays for more than 0 seconds, and fades over 0 or more"
            )
        paths.append(path)
        sounds.append((at, float(sound.get("gain", 1)), length, fade))
    return paths, sounds


def main() -> None:
    """Prepare the takes, place them, mix the track with its sounds, write the caption lines, and check if asked."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("spec")
    ap.add_argument("--out", required=True)
    ap.add_argument(
        "--check",
        action="store_true",
        help="hear each take and compare it with its text; status 1 if any differs",
    )
    ap.add_argument(
        "--lang",
        default=None,
        help="with --check, the language spoken (en, es, ...); guessed where left out",
    )
    a = ap.parse_args()
    spec = json.loads(Path(a.spec).read_text(encoding="utf-8"))
    out = Path(a.out)
    cache = out / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    gap = float(spec.get("gap", 0.15))
    speakers = spec.get("speakers", {})
    lines = spec.get("lines") or sys.exit(
        "the spec has no lines: narrate lays spoken takes, and sounds only under them"
    )
    natural, takes, colors = [], [], []
    for line in lines:
        if "audio" not in line:
            sys.exit(
                f"a line has no audio: {line.get('text', '')!r}. Each line names the take that speaks it."
            )
        who = speakers.get(line.get("who", ""), {})
        tempo = float(line.get("tempo", who.get("tempo", spec.get("tempo", 1.0))))
        natural.append(prepared(Path(line["audio"]), cache))
        takes.append(at_tempo(natural[-1], tempo))
        colors.append(who.get("color", ""))
    sound_paths, sounds = laid_sounds(spec)
    spans = place(lines, [duration(take) for take in takes], gap)
    placed: list[Placed] = [
        (start, end, line.get("caption", line.get("text", "")), take, color)
        for (start, end), line, take, color in zip(spans, lines, takes, colors)
    ]
    inputs = [part for take in [*takes, *sound_paths] for part in ("-i", str(take))]
    graph = mix_graph(
        [start for start, _ in spans],
        bool(spec.get("master")),
        [float(line.get("gain", 1)) for line in lines],
        sounds,
    )
    voice = out / "voice.wav"
    ffmpeg(
        *inputs,
        "-filter_complex",
        graph,
        "-map",
        "[v]",
        "-ar",
        "48000",
        "-ac",
        "1",
        str(voice),
    )
    captions = [
        [round(start, 2), round(end, 2), caption, *([color] if color else [])]
        for start, end, caption, _, color in placed
        if caption
    ]
    (out / "lines.json").write_text(
        json.dumps(captions, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    for start, end, caption, _, _ in placed:
        print(f"{start:6.2f}-{end:6.2f}  {caption or '(no caption)'}")
    for path, (at, _, length, _) in zip(sound_paths, sounds):
        print(f"{at:6.2f}-{at + length:6.2f}  (sound) {path}")
    print(f"voice: {voice} ({duration(voice):.1f}s)")
    print(f"lines: {out / 'lines.json'}")
    if a.check and not check(lines, natural, a.lang):
        sys.exit(1)


if __name__ == "__main__":
    main()
