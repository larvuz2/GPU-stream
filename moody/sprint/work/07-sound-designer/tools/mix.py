# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A video's final sound: a track, an optional voice, and effects, mixed and put back on the picture.

    /opt/moody-tools/bin/python mix.py --video draft.mp4 --track track.flac [--voice voice.wav]
        [--cues cues.json] --out final.mp4

The cue sheet is `[{"effect": "whoosh", "at": 2.5, "gain": -6}]`, `at` being the second the picture shows the
moment: each effect of `synth.EFFECTS` is shifted so that its own peak lands there, and `"file"` may name a
sound instead of `"effect"`. With a voice, a sidechain compressor makes the music give way under each word, the effects less, and each is
then held 17 dB (the music) and 15 dB (the effects) under the voice; `--music-gain` moves the music from there.

The whole is brought to -14 LUFS integrated through a limiter run at four times the sample rate. The gain is
found by measuring the finished file, AAC included, since the encoder moves peaks: the ceiling is lowered until
the true peak of what is delivered is under -1 dBTP. The picture is copied, never re-encoded, and the sound is
cut to the picture's length with a short fade. A failure to meet the loudness or the peak raises.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile
import synth

TARGET = -14.0
PEAK = -1.0


def ffmpeg(*arguments: str) -> str:
    """Runs ffmpeg and returns what it wrote to stderr; a failed run raises."""
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-y", *arguments], capture_output=True, text=True, check=True).stderr


def measure(file: Path) -> tuple[float, float]:
    """The integrated loudness (LUFS) and true peak (dBTP) of a file's sound."""
    log = ffmpeg("-i", str(file), "-vn", "-af", "ebur128=peak=true:framelog=quiet", "-f", "null", "-")
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", log)[-1]), float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", log)[-1])


def load(file: Path) -> np.ndarray:
    """Any sound file as stereo float samples at the mix's rate."""
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / "in.wav"
        ffmpeg("-i", str(file), "-vn", "-ar", str(synth.RATE), "-ac", "2", "-c:a", "pcm_f32le", str(out))
        return soundfile.read(out, always_2d=True)[0]


def master(premix: Path, out: Path, codec: list[str], video: Path | None = None) -> tuple[float, float]:
    """Writes `premix` to `out` at the target loudness with its peaks held, and returns what the file measures."""
    gain, ceiling = TARGET - measure(premix)[0], -2.1
    inputs = ["-i", str(premix)] if video is None else ["-i", str(video), "-i", str(premix), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy"]
    for _ in range(8):
        chain = (f"volume={gain:.3f}dB,aresample={synth.RATE * 4},"
                 f"alimiter=limit={10 ** (ceiling / 20):.5f}:attack=4:release=80:level=false,aresample={synth.RATE}")
        ffmpeg(*inputs, "-af", chain, *codec, str(out))
        lufs, peak = measure(out)
        if abs(TARGET - lufs) < 0.3 and peak < PEAK:
            return lufs, peak
        gain += TARGET - lufs
        if peak >= PEAK:
            ceiling -= peak - PEAK + 0.2
    raise RuntimeError(f"{out}: {lufs} LUFS and {peak} dBTP after eight passes")


def duck(music: np.ndarray, key: Path, folder: Path, threshold: float, ratio: float) -> np.ndarray:
    """The music turned down while the sound in `key` speaks."""
    soundfile.write(folder / "music.wav", music, synth.RATE, subtype="FLOAT")
    ffmpeg("-i", str(folder / "music.wav"), "-i", str(key), "-filter_complex",
           f"[0:a][1:a]sidechaincompress=threshold={threshold}:ratio={ratio}:attack=8:release=380", "-c:a", "pcm_f32le",
           str(folder / "ducked.wav"))
    ducked = soundfile.read(folder / "ducked.wav", always_2d=True)[0]
    out = np.zeros_like(music)
    synth.place(out, ducked, 0)
    return out


def under(sound: np.ndarray, spoken: np.ndarray, margin: float) -> np.ndarray:
    """The sound turned down, never up, until it sits `margin` dB below the voice while the voice speaks.

    Loudness is taken as RMS over the half seconds that hold speech, which is what masks a word; fixed gains
    would depend on how peaky the track and the take happen to be.
    """
    step = synth.RATE // 2
    speaking = [a for a in range(0, len(spoken), step) if np.sqrt(np.mean(spoken[a : a + step] ** 2)) > 0.02]
    voice, other = (np.sqrt(np.mean(np.concatenate([x[a : a + step] for a in speaking]) ** 2)) for x in (spoken, sound))
    return sound * min(1.0, voice * 10 ** (-margin / 20) / max(other, 1e-9))


def hold(spoken: np.ndarray, rest: np.ndarray, margin: float = 6.5) -> np.ndarray:
    """The rest turned down, only where needed, so that no half second of speech has it within `margin` dB.

    The balance over the whole film (`under`) leaves single moments where an effect or a swell lands on the end of a
    word. Each such half second is turned down as far as it takes, with short ramps outside it; the windows are the
    ones `margin_report` measures.
    """
    step, ramp = synth.RATE // 2, synth.RATE // 10
    gain = np.ones(len(rest))
    for a in range(0, len(spoken), step):
        voice = np.sqrt(np.mean(spoken[a : a + step] ** 2))
        if voice <= 0.03:
            continue
        need = voice * 10 ** (-margin / 20) / max(np.sqrt(np.mean(rest[a : a + step] ** 2)), 1e-9)
        if need < 1:
            low, high = max(a - ramp, 0), min(a + step + ramp, len(rest))
            index = np.arange(low, high)
            away = np.maximum(np.maximum(a - index, index - (a + step - 1)), 0) / ramp
            gain[low:high] = np.minimum(gain[low:high], need + (1 - need) * away)
    if (gain < 1).any():
        print(f"voice held clear: the rest turned down by up to {-20 * np.log10(gain.min()):.1f} dB")
    return rest * gain[:, None]


def margin_report(spoken: np.ndarray, rest: np.ndarray) -> str:
    """How far the voice stands over everything else, per half second of speech: the median and the worst."""
    step = synth.RATE // 2
    margins = [(20 * np.log10(np.sqrt(np.mean(spoken[a : a + step] ** 2)) / np.sqrt(np.mean(rest[a : a + step] ** 2) + 1e-12)),
                a / synth.RATE)
               for a in range(0, len(spoken), step) if np.sqrt(np.mean(spoken[a : a + step] ** 2)) > 0.03]
    (low, at), median = min(margins), np.median([m for m, _ in margins])
    return f"voice over the rest: median {median:.1f} dB, lowest half second {low:.1f} dB at {at:.1f} s"


def finish(video: Path, out: Path, spoken: np.ndarray, rest: np.ndarray, fade: float = 0.4) -> None:
    """Sums the voice and the rest, fades the end, masters onto the picture, and prints what the file measures."""
    if spoken.any():
        rest = hold(spoken, rest)
    mixed = spoken + rest
    ends = round(fade * synth.RATE)
    mixed[-ends:] *= np.linspace(1, 0, ends)[:, None]
    with tempfile.TemporaryDirectory() as folder:
        premix = Path(folder) / "premix.wav"
        soundfile.write(premix, mixed, synth.RATE, subtype="FLOAT")
        out.parent.mkdir(parents=True, exist_ok=True)
        lufs, peak = master(premix, out, ["-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"], video)
    print(f"{out}: {lufs:.1f} LUFS, {peak:.1f} dBTP")
    if spoken.any():
        print(margin_report(spoken, rest))


def main() -> None:
    """Mix the sources named on the command line onto the video and print what the result measures."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--video", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--track", type=Path)
    parser.add_argument("--voice", type=Path)
    parser.add_argument("--cues", type=Path)
    parser.add_argument("--music-gain", type=float, default=0.0)
    parser.add_argument("--fade-out", type=float, default=0.4)
    arguments = parser.parse_args()
    length = float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration",
                                   "-of", "csv=p=0", str(arguments.video)], capture_output=True, text=True, check=True).stdout)
    music, effects, spoken = (np.zeros((round(length * synth.RATE), 2)) for _ in range(3))
    if arguments.track:
        synth.place(music, load(arguments.track), 0, 10 ** (arguments.music_gain / 20))
    for cue in json.loads(arguments.cues.read_text(encoding="utf-8")) if arguments.cues else []:
        if "file" in cue:
            sound, lead = load(arguments.cues.parent / cue["file"]), 0.0
        else:
            make, lead = synth.EFFECTS[cue["effect"]]
            sound = make()
        synth.place(effects, sound, cue["at"] - lead, 10 ** (cue.get("gain", 0) / 20))
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        if arguments.voice:
            synth.place(spoken, synth.filtered(load(arguments.voice), synth.HighpassFilter(75)), 0)
            spoken /= max(np.max(np.abs(spoken)), 1e-9) / 0.6
            soundfile.write(folder / "voice.wav", spoken, synth.RATE, subtype="FLOAT")
            music = under(duck(music, folder / "voice.wav", folder, 0.025, 4), spoken, 17 - arguments.music_gain)
            effects = under(duck(effects, folder / "voice.wav", folder, 0.05, 1.8), spoken, 15)
        rest = music + effects
        if arguments.voice:
            rest = hold(spoken, rest)
            print(margin_report(spoken, rest))
        mixed = spoken + rest
        fade = round(arguments.fade_out * synth.RATE)
        if fade:
            mixed[-fade:] *= np.linspace(1, 0, fade)[:, None]
        soundfile.write(folder / "premix.wav", mixed, synth.RATE, subtype="FLOAT")
        arguments.out.parent.mkdir(parents=True, exist_ok=True)
        lufs, peak = master(folder / "premix.wav", arguments.out, ["-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"], arguments.video)
    print(f"{arguments.out}: {length:.2f} s, {lufs:.1f} LUFS, {peak:.1f} dBTP")


if __name__ == "__main__":
    main()
