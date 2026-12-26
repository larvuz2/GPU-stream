# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The sound of a motion video: soft foley at every element's event, laid under the voice, with an optional music bed.

The foley is synthesized from noise and sines, by no model and from no
recording, so it is the same every render and nobody else's:

- `slap`: paper landing, a short bright burst over a low thump;
- `marker`: a felt tip on paper, band-passed hiss in strokes;
- `type`: typewriter keys, a resonant click every few hundredths of a second;
- `scribble`: a fast back-and-forth scratch;
- `whoosh` and `slide`: air and paper moving, a band of noise that sweeps up and fades;
- `pop`: a small round drop in pitch.

Each comes in three variants picked by the event's frame, so a run of slaps is
not one sample repeated. A scene's `sounds` may name a folder of the person's
own (`{"folder": "sfx"}`, files named for the events: `slap.wav`, ...);
an event without a file there is synthesized. `"none"` silences the foley.
An element's `sound` names a built-in sound or a file of that folder: a
plain name, never a path, and a file that leads out of the project (a link)
is not read (`Kit.find`); `problems` reports a name that is neither.

Every sound file (the voice, the music, the person's own) is read by FFmpeg
only as a plain media container (`MEDIA_FORMATS`, passed as its
`format_whitelist`): a playlist or a list of other files, which would have
FFmpeg read whatever it lists, is refused, and `problems` says so before a
render.

Events come from the elements (`elements.events_of`) and the camera (a move
long and far enough whooshes). Hits of one name closer than two frames are
merged into one a little louder, and two instant hits of different names that
close keep the louder, so a dozen pieces landing together make one sound.

The foley's peaks sit at about a third of the voice's (the voice's peak is
read by FFmpeg's `volumedetect`). The track is written in ten-second chunks,
only the events touching a chunk synthesized into it, so a video of any
length mixes in the same memory. FFmpeg then lays the voice at
`voice_start`, the foley, and the music (looped, faded, and ducked under the
voice by a sidechain compressor), normalizes the result once to -14 LUFS
where there is a voice, and trims and pads it to the video's exact length in
the filter graph. The output takes no `-t`: the normalizer's output starts a
little after zero, so a duration cut there would drop as much from the end.

AAC puts back other samples than it was given, and their peaks can stand
decibels above the mix's, by an amount no setting of the encoder bounds. So
`encode` measures the file it made and, where it peaks over `SOUND_PEAK`,
makes it again that much quieter. The encoder's noise substitution is off:
it has each player draw noise of its own, whose peaks no measurement holds.
`music` is `{"file", "gain"}`, or just the file's name (the scene reads it
as `{"file": ...}`); the bed starts at `MUSIC_GAIN`.
"""

from __future__ import annotations

import math
import re
import shutil
import subprocess
import wave
from functools import lru_cache
from pathlib import Path
from typing import Any, Sequence

import numpy as np

from common import MUSIC_GAIN

from .elements import SoundEvent, events_of
from .spec import OutsideProject, confined, number, where, written

SR = 48000
# The highest true peak an encoded sound may have, in dBTP: under the -1 that platforms ask for, by the tenth it is measured to
SOUND_PEAK = -1.1
ENCODE_TRIES = 5
CHUNK_SECONDS = 10
MERGE_FRAMES = 2
NAMES = ("slap", "marker", "type", "scribble", "whoosh", "slide", "pop")
# Which instant hit wins when two of different names land together
PRIORITY = {"slap": 6, "pop": 5, "type": 4, "marker": 3, "scribble": 2, "whoosh": 1, "slide": 0}
LONGEST = 8.0
OWN_EXTENSIONS = (".wav", ".mp3", ".ogg", ".flac", ".m4a")
# The demuxers a sound file may be opened with: plain media containers, none that reads other files
MEDIA_FORMATS = "wav,w64,mp3,flac,ogg,mov,matroska,aac,aiff"
PLAIN_NAME = re.compile(r"[A-Za-z0-9_-]+")


def _noise(n: int, seed: int) -> np.ndarray:
    return np.random.default_rng(seed).standard_normal(n).astype(np.float32)


def band(signal: np.ndarray, low: float, high: float) -> np.ndarray:
    """A signal with only the frequencies between `low` and `high` hertz kept, the band's edges soft."""
    spec = np.fft.rfft(signal)
    freqs = np.fft.rfftfreq(len(signal), 1 / SR)
    lo = np.clip((freqs - low * 0.7) / max(1.0, low * 0.3), 0, 1)
    hi = np.clip((high * 1.3 - freqs) / max(1.0, high * 0.3), 0, 1)
    return np.fft.irfft(spec * lo * hi, len(signal)).astype(np.float32)


def _normalized(x: np.ndarray) -> np.ndarray:
    peak = float(np.abs(x).max()) if len(x) else 0.0
    return (x / peak).astype(np.float32) if peak > 0 else x.astype(np.float32)


def _fade(x: np.ndarray, attack: float = 0.004, release: float = 0.02) -> np.ndarray:
    n = len(x)
    a, r = max(1, int(attack * SR)), max(1, int(release * SR))
    env = np.ones(n, np.float32)
    env[: min(a, n)] = np.linspace(0, 1, min(a, n))
    env[max(0, n - r) :] *= np.linspace(1, 0, n - max(0, n - r))
    return x * env


@lru_cache(maxsize=64)
def synth(name: str, seconds: float, variant: int = 0) -> np.ndarray:
    """One foley sound as mono samples peaking at 1: `name` is one of `NAMES`, `seconds` its length where it has one."""
    seed = (NAMES.index(name) if name in NAMES else 9) * 101 + variant * 7 + int(seconds * 100)
    r = np.random.default_rng(seed)
    if name == "slap":
        n = int(0.16 * SR)
        t = np.arange(n) / SR
        burst = band(_noise(n, seed), 900 + 300 * variant, 5200) * np.exp(-t / 0.016)
        thump = np.sin(2 * np.pi * (95 + 12 * variant) * t) * np.exp(-t / 0.035) * 0.7
        return _normalized(_fade(burst + thump, 0.001, 0.04))
    if name == "pop":
        n = int(0.12 * SR)
        t = np.arange(n) / SR
        pitch = 380 + 520 * np.exp(-t / 0.018) + 40 * variant
        phase = 2 * np.pi * np.cumsum(pitch) / SR
        tone = np.sin(phase) * np.exp(-t / 0.03)
        click = band(_noise(n, seed), 2000, 8000) * np.exp(-t / 0.002) * 0.3
        return _normalized(_fade(tone + click, 0.001, 0.03))
    seconds = float(min(LONGEST, max(0.12, seconds)))
    n = int(seconds * SR)
    t = np.arange(n) / SR
    if name == "type":
        out = np.zeros(n, np.float32)
        click_n = int(0.03 * SR)
        ct = np.arange(click_n) / SR
        at = 0.0
        while at < seconds - 0.03:
            i = int(at * SR)
            k = int(r.integers(0, 1 << 30))
            body = band(_noise(click_n, k), 1500, 7000) * np.exp(-ct / 0.003)
            ring = np.sin(2 * np.pi * r.uniform(2100, 3300) * ct) * np.exp(-ct / 0.006) * 0.5
            out[i : i + click_n] += (body + ring) * r.uniform(0.6, 1.0)
            at += r.uniform(0.055, 0.09)
        return _normalized(out)
    if name in ("marker", "scribble"):
        rate = r.uniform(4.0, 6.5) if name == "marker" else r.uniform(9.0, 12.0)
        hiss = band(_noise(n, seed), 2400 if name == "marker" else 1400, 7500 if name == "marker" else 5000)
        strokes = np.abs(np.sin(np.pi * rate * t + r.uniform(0, np.pi))) ** (1.5 if name == "marker" else 0.8)
        level = 0.55 if name == "marker" else 0.8
        return _normalized(_fade(hiss * (0.25 + 0.75 * strokes), 0.02, 0.06)) * level
    if name in ("whoosh", "slide"):
        low = band(_noise(n, seed), 150 if name == "whoosh" else 300, 900)
        high = band(_noise(n, seed + 1), 900, 5000 if name == "whoosh" else 2500)
        sweep = np.clip(t / seconds, 0, 1)
        shape = np.sin(np.pi * np.clip(t / seconds, 0, 1)) ** 2
        mixed = low * (1 - sweep) + high * sweep * (0.8 if name == "whoosh" else 0.5)
        return _normalized(mixed * shape) * (0.7 if name == "whoosh" else 0.5)
    return np.zeros(n, np.float32)


def camera_events(scene: Any) -> list[SoundEvent]:
    """A whoosh for each camera move long and far enough to be heard: half a screen or more, or a zoom of a fifth or more."""
    out = []
    cam = scene.camera
    for m in cam.moves:
        if m.dur < 8 or m.ease == "cut":
            continue
        before = cam.at(max(0, m.start - 1))
        after = m.view
        shift = math.hypot(after.cx - before.cx, after.cy - before.cy) * after.zoom / max(scene.W, scene.H)
        zoom = abs(math.log(max(1e-6, after.zoom / max(1e-6, before.zoom))))
        if shift > 0.5 or zoom > 0.18:
            out.append(SoundEvent("whoosh", m.start, m.dur, 0.6))
    return out


def collect(scene: Any) -> list[SoundEvent]:
    """Every sound event of a scene, its elements' and its camera's, merged."""
    events: list[SoundEvent] = []
    for el in scene.elements:
        events.extend(events_of(el, scene))
    events.extend(camera_events(scene))
    return merge(events)


def merge(events: Sequence[SoundEvent], frames: int = MERGE_FRAMES) -> list[SoundEvent]:
    """Near-simultaneous hits made one: the same name within `frames` merged a little louder; instant hits of different names, the louder kept."""
    by_name: dict[str, list[SoundEvent]] = {}
    for e in sorted(events, key=lambda e: (e.name, e.frame)):
        group = by_name.setdefault(e.name, [])
        if group and e.frame - group[-1].frame <= frames:
            last = group[-1]
            gain = min(1.6, max(last.gain, e.gain) * 1.12)
            dur = max(last.dur, e.dur + e.frame - last.frame) if (last.dur or e.dur) else 0
            group[-1] = SoundEvent(last.name, last.frame, dur, gain)
        else:
            group.append(e)
    merged = sorted((e for group in by_name.values() for e in group), key=lambda e: e.frame)
    out: list[SoundEvent] = []
    for e in merged:
        if out and e.dur == 0 and out[-1].dur == 0 and e.frame - out[-1].frame <= frames:
            if PRIORITY.get(e.name, 0) * e.gain > PRIORITY.get(out[-1].name, 0) * out[-1].gain:
                out[-1] = e
            continue
        out.append(e)
    return out


def media(path: str | Path) -> list[str]:
    """FFmpeg's arguments for reading a sound file as an input, as a plain media container only (`MEDIA_FORMATS`)."""
    return ["-format_whitelist", MEDIA_FORMATS, "-i", str(path)]


def not_media(path: str | Path) -> str | None:
    """Why FFmpeg may not read a file as sound, as words to follow its name; nothing for a plain media file with sound in it."""
    if shutil.which("ffprobe") is None:
        return "cannot be checked: FFprobe is not on this machine"
    done = subprocess.run(
        ["ffprobe", "-v", "error", "-format_whitelist", MEDIA_FORMATS, "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(path)],
        capture_output=True,
        text=True,
        errors="replace",
    )
    if done.returncode != 0:
        return "is not a plain sound or video file (wav, mp3, flac, ogg, m4a, mp4, mov, mkv, webm, aac, aiff); a playlist or a list of other files is refused"
    if "audio" not in done.stdout.split():
        return "has no sound in it"
    return None


def decode(path: str | Path) -> np.ndarray:
    """Any sound file as mono 48 kHz samples, by FFmpeg; `RuntimeError` where it cannot be read."""
    done = subprocess.run(["ffmpeg", "-v", "error", *media(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True)
    if done.returncode != 0:
        raise RuntimeError(f"{Path(path).name}: {done.stderr.decode(errors='replace').strip()[-300:]}")
    return np.frombuffer(done.stdout, np.float32).copy()


class Kit:
    """Where each event's sound comes from: the person's folder where it has the file, else the synthesizer."""

    def __init__(self, folder: Path | None = None):
        self.folder = folder
        self._own: dict[str, np.ndarray | None] = {}

    def find(self, name: str) -> Path | None:
        """The person's file for a sound name: a plain name (no path) with one of `OWN_EXTENSIONS`, inside the project; else nothing."""
        if self.folder is None or not PLAIN_NAME.fullmatch(name):
            return None
        for ext in OWN_EXTENSIONS:
            p = self.folder / f"{name}{ext}"
            if p.exists():
                try:
                    return confined(p)
                except OutsideProject:
                    return None
        return None

    def own(self, name: str) -> np.ndarray | None:
        """The person's sound for an event, or nothing."""
        if name not in self._own:
            found = self.find(name)
            self._own[name] = None if found is None else _normalized(decode(found)[: int(LONGEST * SR)])
        return self._own[name]

    def clip(self, e: SoundEvent, fps: int) -> np.ndarray:
        """An event's samples, at its gain."""
        own = self.own(e.name)
        if own is not None:
            x = own
            if e.dur and e.name in ("marker", "type", "scribble", "whoosh", "slide"):
                n = int(min(LONGEST, max(0.12, e.dur / fps)) * SR)
                x = np.tile(x, int(math.ceil(n / max(1, len(x)))))[:n] if len(x) < n else _fade(x[:n], 0.002, 0.03)
        else:
            x = synth(e.name, round(e.dur / fps, 2), e.frame % 3)
        return x * float(e.gain)


def kit_of(scene: Any) -> Kit:
    """A scene's kit: its `sounds` folder where it names one inside the project (the scene reports one outside it)."""
    sounds = scene.data.get("sounds", "synth")
    return Kit(_inside(scene, sounds.get("folder")) if isinstance(sounds, dict) else None)


def _inside(scene: Any, name: Any) -> Path | None:
    """A file the scene names, through `Scene.path`; nothing where it names none or one outside the project."""
    try:
        return scene.path(name) if isinstance(name, str) else None
    except OutsideProject:
        return None


def write_foley(scene: Any, out: str | Path, level: float, events: Sequence[SoundEvent] | None = None) -> Path:
    """Write the foley track of a scene, 48 kHz stereo, as long as the video, peaks near `level`, ten seconds at a time."""
    events = sorted(collect(scene) if events is None else events, key=lambda e: e.frame)
    return written(out, lambda temp: _write_foley(scene, temp, level, events))


def _write_foley(scene: Any, out: Path, level: float, events: Sequence[SoundEvent]) -> None:
    kit = kit_of(scene)
    total = int(round(scene.frames / scene.fps * SR))
    chunk = CHUNK_SECONDS * SR
    starts = [int(round(e.frame / scene.fps * SR)) for e in events]
    first = 0
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        for c0 in range(0, total, chunk):
            c1 = min(total, c0 + chunk)
            buf = np.zeros((c1 - c0, 2), np.float32)
            while first < len(events) and starts[first] + int(LONGEST * SR) + SR < c0:
                first += 1
            for k in range(first, len(events)):
                s0 = starts[k]
                if s0 >= c1:
                    break
                e = events[k]
                clip = kit.clip(e, scene.fps)
                s1 = s0 + len(clip)
                if s1 <= c0:
                    continue
                a, b = max(c0, s0), min(c1, s1)
                pan = (((e.frame * 2654435761) % 1000) / 1000 - 0.5) * 0.5
                seg = clip[a - s0 : b - s0] * level
                buf[a - c0 : b - c0, 0] += seg * math.sqrt(0.5 - pan / 2) * math.sqrt(2)
                buf[a - c0 : b - c0, 1] += seg * math.sqrt(0.5 + pan / 2) * math.sqrt(2)
            w.writeframes((np.tanh(buf * 1.1) / math.tanh(1.1) * 32767).astype(np.int16).tobytes())


def peak(path: str | Path) -> float:
    """A sound file's peak as a fraction of full scale, by FFmpeg's `volumedetect`."""
    log = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", *media(path), "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True,
        text=True,
        errors="replace",
    ).stderr
    found = re.search(r"max_volume:\s*(-?\d+(?:\.\d+)?) dB", log)
    return 10 ** (float(found.group(1)) / 20) if found else 1.0


def music_of(scene: Any) -> tuple[Path | None, float]:
    """A scene's music file where it names one, and its gain (`MUSIC_GAIN` where it gives none, or one `problems` reports)."""
    music = scene.data.get("music")
    if not isinstance(music, dict):
        return None, MUSIC_GAIN
    try:
        gain = number(music.get("gain", MUSIC_GAIN), 0, 4)
    except ValueError:
        gain = MUSIC_GAIN
    return _inside(scene, music.get("file")), gain


def problems(scene: Any) -> list[str]:
    """What is wrong with a scene's sound, one sentence each: a sound name neither built in nor in the sounds folder, music that is not there, and a file FFmpeg may not read (`not_media`)."""
    out = []
    kit = kit_of(scene)
    for el in scene.elements:
        name = el.data.get("sound")
        if isinstance(name, str) and name != "none" and name not in NAMES and kit.find(name) is None:
            out.append(f"{where(f'elements[{el.index}]', el.data)}.sound: {name!r} is no sound: one of {', '.join(NAMES)}, or a file of that name in the `sounds` folder")
    music, _ = music_of(scene)
    if music is not None and not music.exists():
        out.append(f"music.file: {music.name} is not in {scene.folder}")
    given = scene.data.get("music")
    try:
        number(given.get("gain", MUSIC_GAIN) if isinstance(given, dict) else MUSIC_GAIN, 0, 4)
    except ValueError as e:
        out.append(f"music.gain: {e}")
    own = {name: kit.find(name) for name in {*NAMES, *(e.name for el in scene.elements for e in events_of(el, scene))}}
    files = [("voice", scene.voice), ("music.file", music if music is not None and music.exists() else None)]
    files += [("sounds.folder", path) for _, path in sorted(own.items()) if path is not None]
    for field, path in files:
        refused = not_media(path) if path is not None else None
        if refused:
            out.append(f"{field}: {path.name} {refused}")
    return out


def mix(scene: Any, out: str | Path, log: Any = None) -> Path:
    """The finished sound of a scene as a 48 kHz stereo WAV exactly as long as the video: voice, foley, and music; `RuntimeError` where FFmpeg fails."""
    return written(out, lambda temp: _mix(scene, temp, log))


def encode(mixed: Path, out: Path) -> Path:
    """The mix as AAC at 192k whose true peak is no higher than `SOUND_PEAK`; `RuntimeError` where FFmpeg fails.

    A quieter copy is quantized anew and can peak elsewhere, so it is
    measured again, `ENCODE_TRIES` times at most.
    """
    gain = 0.0
    for _ in range(ENCODE_TRIES):
        _run(["-y", "-i", str(mixed), "-af", f"volume={gain:.2f}dB", "-c:a", "aac", "-b:a", "192k", "-aac_pns", "0", str(out)])
        over = true_peak(out) - SOUND_PEAK
        if over <= 0:
            break
        gain -= over
    return out


def true_peak(path: Path) -> float:
    """A sound file's true peak in dBTP, as FFmpeg's `ebur128` measures it, to a tenth; minus infinity for silence."""
    report = _run(["-nostats", "-i", str(path), "-af", "ebur128=peak=true:framelog=quiet", "-f", "null", "-"], level="info")
    return float(report[report.rindex("Peak:") :].split()[1])


def _run(args: list[str], level: str = "error") -> str:
    """Run FFmpeg and return what it logged; `RuntimeError` with its last words where it fails."""
    done = subprocess.run(["ffmpeg", "-hide_banner", "-v", level, *args], capture_output=True, text=True, errors="replace")
    if done.returncode != 0:
        raise RuntimeError(f"the sound could not be encoded: {done.stderr.strip()[-600:]}")
    return done.stderr


def _mix(scene: Any, out: Path, log: Any) -> None:
    seconds = scene.frames / scene.fps
    voice = scene.voice
    level = (peak(voice) if voice is not None else 0.5) / 3
    foley = out.with_name(out.stem + "-foley.wav")
    events = [] if scene.data.get("sounds", "synth") == "none" else collect(scene)
    write_foley(scene, foley, level, events)
    music_file, gain = music_of(scene)
    has_music = music_file is not None and music_file.exists()
    if music_file is not None and not has_music and log:
        log(f"music: {music_file.name} not found; rendering without it")
    inputs: list[str] = []
    parts: list[str] = []
    labels: list[str] = []
    n = 0
    if voice is not None:
        delay = int(round(scene.voice_start / scene.fps * 1000))
        inputs += media(voice)
        # With music the voice is split, one copy the sidechain that ducks the bed, padded since the compressor ends with it
        parts.append(f"[{n}:a]aresample={SR},aformat=sample_fmts=fltp:channel_layouts=stereo,adelay={delay}|{delay}" + ("[v0];[v0]asplit=2[voice][v1];[v1]apad[key]" if has_music else "[voice]"))
        labels.append("[voice]")
        n += 1
    inputs += ["-i", str(foley)]
    parts.append(f"[{n}:a]aformat=sample_fmts=fltp:channel_layouts=stereo[fx]")
    labels.append("[fx]")
    n += 1
    if has_music:
        inputs += ["-stream_loop", "-1", *media(music_file)]
        fade_out = max(0.0, seconds - 2.0)
        ducked = voice is not None
        parts.append(
            f"[{n}:a]aresample={SR},aformat=sample_fmts=fltp:channel_layouts=stereo,atrim=0:{seconds:.3f},"
            f"volume={gain:.3f},afade=t=in:d=1.5,afade=t=out:st={fade_out:.3f}:d=2" + ("[b0]" if ducked else "[bed]")
        )
        n += 1
        if ducked:
            parts.append("[b0][key]sidechaincompress=threshold=0.03:ratio=8:attack=15:release=350[bed]")
        labels.append("[bed]")
    finish = f"atrim=0:{seconds:.3f},apad=whole_dur={seconds:.3f}"
    if voice is not None:
        finish += ",loudnorm=I=-14:TP=-1.5:LRA=11"
    parts.append(f"{''.join(labels)}amix=inputs={len(labels)}:duration=longest:normalize=0,{finish},aresample={SR}[out]")
    cmd = ["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(parts), "-map", "[out]", "-ac", "2", "-ar", str(SR), "-c:a", "pcm_s16le", str(out)]
    done = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    foley.unlink(missing_ok=True)
    if done.returncode != 0:
        raise RuntimeError(f"the sound mix failed: {done.stderr.strip()[-600:]}")
