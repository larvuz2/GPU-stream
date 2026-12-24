# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Play a written score with recorded instruments: stems, a mastered mix, MIDI, and a SoundCraft session.

    cutroom score SCORE.json [FOLDER] [--loudness -16] [--from S] [--to S] [--only PART]
    cutroom score SCORE.json --check
    cutroom score --instruments [WORD]

A score is one JSON file. `--check` reads it and says everything that is wrong
with it at once; `--instruments` lists what can play, all of it or what a word
finds. This one is complete:

    {
      "title": "Night Window", "tempo": 66, "meter": "4/4", "bars": 8, "seed": 7,
      "spaces": {"hall": {"decay": 4.5, "predelay": 35, "low_cut": 200, "high_cut": 6000},
                 "delay": {"time": "3/4", "feedback": 0.35, "low_cut": 400, "high_cut": 2500}},
      "patterns": {"rock": {"notes": [["1.1", "D3", 1, 46], ["1.2", "A3", 1, 40], ["1.3", "F4", 1, 50], ["1.4", "A3", 1, 40]]}},
      "tracks": [
        {"name": "Felt", "instrument": "felt piano", "level": 0, "pan": -0.1, "sends": {"hall": -14, "delay": -22}, "pedal": "bar",
         "notes": [{"pattern": "rock", "at": "1", "times": 4, "transpose": [0, -4, -7, -2]},
                   ["5.1", "D3 A3 F4", 4, "p"], ["6.1", "Bb2 F3 D4", 4, "p"], ["7.1", "D3 A3 D4", 8, "pp"]]},
        {"name": "Strings", "instrument": "strings", "level": -12, "sends": {"hall": -8}, "feel": "loose",
         "volume": [["3.1", -30], ["6.1", 0], ["8.1", -6]],
         "notes": [["3.1", "D2 A3 F4", "2 bars", 60], ["5.1", "D2 A3 F4", 4, 64], ["6.1", "Bb2 F3 D4", 4, 66], ["7.1", "D2 A3 D4", 8, 58]]}
      ],
      "cues": [["3.1", "strings enter"], ["7.1", "home"]]
    }

THE SCORE
- `title`; `tempo` in quarter notes a minute (90), or changes as [[1, 66], [9, 80], [13, 60, "ramp"]], a ramp being
  reached gradually from the tempo before it; `meter` ("4/4"), or changes as [[1, "4/4"], [9, "3/4"]].
- `bars`, after which `tail` seconds (4) are left to ring; or `seconds`, the exact length of the mix. With neither, it
  ends with the bar of the last note.
- `seed` (1): the same score and seed are the same performance, to the sample.
- `loudness` in LUFS (-16) and `peak`, the most true peak in dBTP (-1).
- `volume`: the whole mix over time, reverbs included. [["1", -60], ["3", 0], ["12.3", -60, "step"]] fades in over two
  bars and stops dead at bar 12, beat 3. -60 and under is silence.
- `cues`: [[place, name], ...], markers in the MIDI file and the session.

A PLACE is a bar and a beat from 1: "3" is bar 3, "3.2" its second beat, "3.2.5" half a beat later, "3.2+1/3" a third,
and "12.5s" a time. A LENGTH is in beats: 2, 0.5, "1/3", or "2 bars". A beat is the meter's lower number.

A TRACK
- `name`, `instrument`, `level` in dB (0; an instrument is as loud as another at the same velocity), `pan` (-1 to 1),
  `sends` {space: dB}, `low_cut` and `high_cut` in Hz, `volume` over time like the score's, which leaves reverb ringing.
- `notes`: [place, pitches, length, velocity]. Pitches are "D4", or a chord as "D3 A3 F4" (middle C is C4); a kit takes
  names such as "kick" and "snare" (`--instruments drum` lists them). Velocity is 1 to 127, or ppp pp p mp mf f ff fff;
  left out it is the track's `velocity` (mf).
- a pattern among the notes: {"pattern": name, "at": place, "times": 4, "transpose": 0 or one for each time,
  "velocity": +10}. The score's `patterns` give each its `notes`, placed from its own bar 1, and its length as `bars`
  or `beats` if it is not the bars its notes reach.
- `pedal`: "bar" lifts and presses it again every bar, a number does so every that many beats, and
  [["1.1", "3.1"], ...] says when it is down.
- `feel`: "human" (the default), "tight" (exact), "loose", or {"timing": ms, "velocity": n, "swing": 50 to 80,
  "late": ms}. `transpose` in semitones.
- in place of an instrument, `audio`: a sound file, laid `at` a place, which is a string ("9.1", or "17.2s" for a
  time). In seconds, `from` is where in the file it is taken from, and `length`, `fade_in`, and `fade_out` are as they
  are heard; `loop`: true repeats it.
- in place of an instrument, `pads`: the `pads.json` of `cutroom chop slice` or `chop hits`. Its notes are
  [place, pad, length, velocity], a pad by its number or its name, several at once as "1 5"; patterns work as
  for notes. A velocity of 100 (the default here) plays a pad as recorded. A pad sounds until its note or its
  own recording ends, and, unless `choke` is false (hits have it false), the next hit on the track cuts it off, as
  on a sampler. Pads are played exactly on their places unless a `feel` says otherwise. `semitones` plays them
  higher and faster together: chops of an 86 BPM record pitched +3 play at 102, so set the score's tempo to it.
- `semitones` (pads and `audio`), `lowpass` and `highpass` in Hz (four-pole; 20000 and 20 are open), and
  `drive` in dB of saturation that keeps the peaks (0 to 36): each a number held all through, or a change
  over the piece written as `volume` is. A bass out of the record itself is `"lowpass": 140, "drive": 14`;
  an intro from the next room `"lowpass": [["1", 700], ["5", 700, "step"], ["5", 20000]], "highpass": 250`.
- `group`: tracks of one group are one file in `stems/`, named for it, so a big arrangement is still a short list; each
  is also kept by itself, in `stems/parts/`, and has a track of its own in SoundCraft.

SPACES are named by the score, each a `type` of hall, room, plate, or delay, and sent to by its name; those four are
there without being described. `predelay` in ms, `decay` in seconds, `low_cut` and `high_cut` in Hz, `level` in dB; a
delay has `time` in beats or "375ms", and `feedback` from 0 to 0.9.

A MIDI FILE is played by naming it: `"midi": "piece.mid"` in the score, and in each track `"midi"`: the name or the
number of its part in the file, beside an instrument and all the rest. `cutroom score piece.mid` alone plays every part
with the instrument nearest to its own.

FILES, in FOLDER (`music/<title>`):
- `mix.wav` (48 kHz, 24-bit) and `mix.mp3`, at the loudness asked for;
- `stems/<part>.wav`, and `stems/<space>-return.wav`: all as long as the mix and starting with it, and together the
  mix but for what its limiter took;
- `<title>.mid`, the notes as played; `score.json`, the score with every note as played, which plays again as it is (a
  score of your own by that name is left alone, and this is then `score-played.json`); `credits.md`, whose recordings
  these are, on what terms, those of sounds `cutroom sounds` brought in with them;
- `soundcraft.jsonl`, which builds the same as a SoundCraft session: `selkies-modal-soundcraft < soundcraft.jsonl`.

`--from` and `--to`, in seconds, and `--only` leave all of those alone and write `preview.wav` and `preview.mp3`: a
passage as loud as it is in the whole, or one part with its reverb.

It prints each part's loudness and, as `--check` does, where held notes rub: a semitone or a minor ninth sounding for a
second or more, with the place, the parts, and the notes. A part that comes out silent is an ERROR: nothing is written,
and the status is 1. What the numbers cannot say, whether it is moving, is the person's to hear.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
from common import load_json, run, tool
from levels import measure
from pedalboard.io import AudioFile
from scorekit import dsp, harmony, midi, mixing, session
from scorekit.library import Library, Recorded, note_name
from scorekit.notation import Clip, Score, Track, Wrong, program, read, slug
from sounds import READING, credit_line

UNHEARD = 30.0
"""How far under the mix a part is when it is probably not heard, in LU."""


def stop(problems: list[str]) -> None:
    """Ends the command with each problem on a line of its own."""
    sys.exit("\n".join(f"ERROR: {problem}" for problem in problems))


def clock(seconds: float) -> str:
    """A time as minutes and seconds."""
    return f"{int(seconds // 60)}:{seconds % 60:04.1f}"


def instruments(library: Library, word: str) -> str:
    """Every instrument, or those a word finds in a name, a family, or a description, with its range, its license, and what it is."""
    families: dict[str, list[str]] = {}
    fonts = []
    for made in library:
        names = " ".join((made.name, made.family, made.about, *made.aliases))
        if word.lower() not in names.lower():
            continue
        if isinstance(made, Recorded) and made.program is not None and not word:
            fonts.append(made.name)
            continue
        terms = made.source.license if isinstance(made, Recorded) else "none needed"
        also = f" Also: {', '.join(made.aliases)}." if made.aliases else ""
        plays = f"plays {', '.join(made.hits)}" if made.hits else f"{note_name(made.low)} to {note_name(made.high)}"
        families.setdefault(made.family, []).append(f"  {made.name:20s} {plays:14s} [{terms}] {made.about}.{also}")
    out = [line for family, lines in families.items() for line in (f"\n{family.upper()}", *lines)]
    if fonts:
        out.append("\nGENERAL MIDI, from a sound font of short looped recordings, for what is not above")
        out.append("  " + ", ".join(fonts))
    if not out:
        near = library.like(word)
        return f'nothing here is called "{word}"' + (f"; close to it are {', '.join(near)}" if near else "")
    return "\n".join(out).lstrip("\n")


def opened(clip: Clip) -> tuple[np.ndarray, str]:
    """A clip's file as 48 kHz stereo, and why it could not be read, or nothing.

    It is opened only as a plain sound or video file: a playlist, which names
    other files to read, is refused.
    """
    how = ["-vn", "-ac", "2", "-ar", str(dsp.RATE), "-f", "f32le", "-"]
    done = subprocess.run([tool("ffmpeg"), "-v", "error", *READING, "-i", str(clip.path), *how], capture_output=True, check=False)
    said = " ".join(done.stderr.decode(errors="replace").split())[-300:]
    problem = f"{clip.path} has no sound FFmpeg can read: {said}" if done.returncode else ""
    whole = len(done.stdout) // 8 * 8
    return np.frombuffer(done.stdout[:whole], np.float32).reshape(-1, 2).T.copy(), problem


def decode(clip: Clip) -> np.ndarray:
    """A clip's sound; one that cannot be read ends the command."""
    sound, problem = opened(clip)
    if problem:
        stop([problem])
    return sound


def save(path: Path, sound: np.ndarray) -> None:
    """Writes a sound as a 24-bit WAV."""
    with AudioFile(str(path), "w", dsp.RATE, sound.shape[0], bit_depth=24) as file:
        file.write(sound)


def save_mp3(source: Path, title: str) -> None:
    """Writes a WAV's MP3 beside it."""
    made = ["-c:a", "libmp3lame", "-b:a", "256k", "-metadata", f"title={title}", source.with_suffix(".mp3")]
    run([tool("ffmpeg"), "-v", "error", "-y", "-i", source, *made], capture=True)


def as_midi(score: Score) -> list[midi.Part]:
    """The tracks that play notes as the parts of a MIDI file, drums on the channel MIDI keeps for them."""
    parts, line = [], score.timeline
    free = [channel for channel in range(16) if channel != midi.DRUM_CHANNEL]
    for number, track in enumerate(track for track in score.tracks if track.instrument or track.pads):
        # Pads are on the drum channel from key 36 on, pad 1 first, as a sampler's are
        drums = bool(track.pads) or bool(track.instrument.hits) and isinstance(track.instrument, Recorded)
        channel = midi.DRUM_CHANNEL if drums else free[number % len(free)]
        made = midi.Part(track.name, number + 1, channel, 0 if track.pads else program(track.instrument))
        for note in track.hits if track.pads else track.notes:
            start = line.quarters(note.start)
            key = 35 + note.key if track.pads else note.key
            made.notes.append((start, key, line.quarters(note.start + note.length) - start, note.velocity))
        made.pedals = [(line.quarters(down), line.quarters(up)) for down, up in track.pedals]
        parts.append(made)
    return parts


def as_played(score: Score, mix: mixing.Mix, written_in: Path, folder: Path, stems: list[str]) -> dict[str, Any]:
    """The score with, under `played`, what came of it: every note's time, the stems, and what the mastering did.

    A file it names is named from the folder it is written to, since that is
    where it is looked for when this is played again.
    """

    def moved(name: str) -> str:
        beside = written_in.parent / name
        return Path(os.path.relpath(beside if beside.is_file() else name, folder)).as_posix()

    spelled = harmony.spelling(score)
    tracks = []
    for track in score.tracks:
        made: dict[str, Any] = {"name": track.name}
        if track.instrument:
            made["instrument"] = track.instrument.name
            made["notes"] = [[round(note.start, 4), spelled(note.key), round(note.length, 4), note.velocity] for note in track.notes]
        if track.pads:
            made["pads"] = moved(str(track.pads.path))
            made["from"] = origin(track)
            made["notes"] = [[round(hit.start, 4), hit.key, round(hit.length, 4), hit.velocity] for hit in track.hits]
        tracks.append(made)
    played = {
        "seconds": score.seconds,
        "gain_db": round(mix.gain, 2),
        "limited_db": round(mix.limited, 2),
        "cues": [[round(at, 3), name] for at, name in score.cues],
        "notes_are": ["start in seconds", "pitch", "seconds held", "velocity"],
        "stems": stems,
        "tracks": tracks,
    }
    # A MIDI file played alone has its title from its own name, which this file does not share
    source = {"title": score.title, **score.source}
    if "midi" in source:
        source["midi"] = moved(source["midi"])
    if "tracks" in source:
        source["tracks"] = [{**track, **{kind: moved(track[kind]) for kind in ("audio", "pads") if kind in track}} for track in source["tracks"]]
    return {**source, "played": played}


def written(value: Any, depth: int = 0) -> str:
    """JSON a person can read: objects opened up, and a list of plain rows with a row to a line."""
    pad = " " * (depth + 1)
    if isinstance(value, dict) and value:
        rows = [f"{pad}{json.dumps(key)}: {written(kept, depth + 1)}" for key, kept in value.items()]
        return "{\n" + ",\n".join(rows) + f"\n{' ' * depth}}}"
    if isinstance(value, list) and any(isinstance(kept, (dict, list)) for kept in value):
        return "[\n" + ",\n".join(pad + written(kept, depth + 1) for kept in value) + f"\n{' ' * depth}]"
    return json.dumps(value, ensure_ascii=False)


def origin(track: Track) -> str:
    """Where a pads track's sound came from, in words."""
    assert track.pads
    recordings = ", ".join(f"`{source}`" for source in track.pads.source) or f"`{track.pads.path}`"
    return f"{track.pads.taken} of {recordings}"


def cut_from(path: Path) -> str | None:
    """Where a loop or a voice track `cutroom chop` wrote came from, in words; nothing for any other file."""
    try:
        note = load_json(path.with_name(path.name + ".json"))
        return f"{note['taken']} of `{note['source']}`"
    except (OSError, ValueError, TypeError, KeyError):
        return None


def found_sound(path: Path) -> dict[str, Any] | None:
    """What `cutroom sounds` wrote of a file it brought in, or of the original beside it; nothing for any other file."""
    for folder, field, name in ((path.parent, "file", path.name), (path.parent.parent, "original", f"{path.parent.name}/{path.name}")):
        try:
            entries = load_json(folder / "credits.json")
            return next(entry for entry in entries if entry[field] == name)
        except (OSError, ValueError, TypeError, KeyError, StopIteration):
            continue
    return None


def credits(score: Score) -> str:
    """Whose recordings a score is played on: what has to be said with the music first, then all of it."""
    sources: dict[str, tuple[Any, list[str]]] = {}
    made_here, found, files, needed = [], [], [], []
    chopped = []
    for track in score.tracks:
        if track.pads:
            chopped.append(f"- {track.name}: {origin(track)}")
            for source in track.pads.source:
                if (entry := found_sound(Path(source))) and entry.get("credit_needed", True):
                    line = " ".join(credit_line(entry).split())
                    if line not in needed:
                        needed.append(line)
        elif track.clip:
            entry = found_sound(track.clip.path)
            if entry is None and (taken := cut_from(track.clip.path)):
                chopped.append(f"- {track.name}: {taken}")
                continue
            if entry is None:
                files.append(f"- {track.name}: `{track.clip.path}`")
                continue
            line = " ".join(credit_line(entry).split())
            found.append(f"- {track.name}: {line}")
            if entry.get("credit_needed", True) and line not in needed:
                needed.append(line)
        elif isinstance(track.instrument, Recorded):
            source = track.instrument.source
            names = sources.setdefault(source.title, (source, []))[1]
            if track.instrument.name not in names:
                names.append(track.instrument.name)
        elif track.instrument.name not in made_here:
            made_here.append(track.instrument.name)
    needed = [source.credit for source, _ in sources.values() if source.required] + needed
    out = [f"# Credits for {score.title}", ""]
    if needed:
        out += ["Their licenses ask for these lines wherever the music is published:", "", *(f"- {line}" for line in needed), ""]
    elif sources or found:
        out += ["No recording named here has to be credited in the music; naming them is a courtesy.", ""]
    for source, names in sources.values():
        out += [f"## {source.title}", "", f"- Plays: {', '.join(names)}", f"- By: {source.author}"]
        out += [f"- License: {source.license} {source.music}".rstrip(), f"- Source: {source.page}"]
        out += [f"- Credit: {source.credit}", ""] if source.credit else [""]
    if made_here:
        out += ["## Made in code", "", f"- Plays: {', '.join(made_here)}", "- Synthesized for this score; there is nobody to credit.", ""]
    if found:
        out += ["## Sounds from public libraries", "", *found, ""]
    if chopped:
        out += ["## Cut from the project's recordings", "", "Check whose these recordings are before the music is published.", "", *chopped, ""]
    if files:
        out += ["## The project's own files", "", "Nothing here says whose these are; check it before the music is published.", "", *files]
    return "\n".join(out).rstrip() + "\n"


def silences(score: Score, only: str | None, loudness: dict[str, float | None]) -> list[str]:
    """What to say of each part that came out silent, with the likeliest reason."""
    out = []
    for track in score.tracks:
        if (only is None or track.name == only) and loudness[track.name] is None:
            why = "its notes or its place may lie past the end"
            if track.pads:
                why = "its pads are silent, or its notes lie past the end"
            if track.clip:
                why = f"{track.clip.path} has nothing to hear from {track.clip.start:g} s on, or its `at` is past the end"
            if track.volume and max(point.level for point in track.volume) < -40:
                why = "its `volume` never comes above -40 dB"
            elif track.level < -40:
                why = f"its `level` is {track.level:g} dB"
            elif score.volume and max(point.level for point in score.volume) < -40:
                why = "the score's `volume` never comes above -40 dB"
            out.append(f'part "{track.name}" is silent: {why}. Nothing was written.')
    return out


def free_session(name: str) -> Path:
    """A SoundCraft session's file that is not there yet, in the folder SoundCraft opens sessions from."""
    number = 1
    while (path := Path(f"{name}.scraft" if number == 1 else f"{name}-{number}.scraft")).exists():
        number += 1
    return path


def clashes(score: Score, tracks: Iterable[Track], start: float, end: float) -> list[str]:
    """The notes that rub in a stretch of a score, as one remark of several lines, or none."""
    said = harmony.remarks(score, tracks, start, end)
    return ["\n".join(said)] if said else []


def report(score: Score, mix: mixing.Mix, path: Path, loudness: dict[str, float | None], start: float, end: float) -> list[str]:
    """The summary: the written mix as FFmpeg measures it, each part, the cues, and what may not be meant."""
    heard = measure(str(path), [])
    if heard["lufs"] is None or heard["lufs"] < -60:
        stop([f"{path} is silent ({heard['lufs']} LUFS)"])
    out = [f"{path}  {clock(mix.master.shape[1] / dsp.RATE)}  {heard['lufs']:.1f} LUFS  true peak {heard['true_peak_db']:.1f} dBTP"]
    if mix.limited > 0.05:
        out[0] += f"  (limited by {mix.limited:.1f} dB at most)"
    whole = dsp.loudness(mix.master)
    for track in score.tracks:
        if track.name in mix.parts:
            if track.pads:
                plays = f"{len(track.hits)} hits, {origin(track).replace('`', '')}"
            else:
                plays = f"{track.instrument.name}, {len(track.notes)} notes" if track.instrument else f"{track.clip.path} from {clock(track.clip.at)}"
            plays += f" (in {track.group})" if track.group else ""
            out.append(f"  {track.name:16s} {loudness[track.name]:6.1f} LUFS  {plays}")
    for name in mix.returns:
        level = loudness[f"{name} return"]
        out.append(f"  {name + ' return':16s} {'silent' if level is None else f'{level:6.1f} LUFS'}")
    if score.cues:
        out.append("cues: " + ", ".join(f"{clock(at)} {name}" for at, name in score.cues))
    notes = list(score.remarks)
    if mix.short > 0.3:
        notes.append(f"the mix is {mix.short:.1f} LU under the {score.loudness:g} LUFS asked for: its peaks stand too far over the rest to be raised further")
    if mix.cut_off:
        notes.append(f"it is still sounding at the end, and fades out there in {mixing.END_FADE} s; end the notes earlier, or give it more `tail` or `seconds`")
    for track in score.tracks:
        level = loudness.get(track.name)
        if level is not None and level < whole - UNHEARD:
            notes.append(f'part "{track.name}" is {whole - level:.0f} LU under the mix and probably not heard; raise its `level`')
    notes += clashes(score, [track for track in score.tracks if track.name in mix.parts], start, end)
    return out + [f"NOTE: {note}" for note in notes]


def shared(score: Score, mix: mixing.Mix) -> dict[str, np.ndarray]:
    """The stems by their files' names: one for each track and each group of tracks, one for each space's return, and a grouped track's own."""
    out: dict[str, np.ndarray] = {}
    for track in score.tracks:
        name = f"{slug(track.group or track.name)}.wav"
        out[name] = out[name] + mix.parts[track.name] if name in out else mix.parts[track.name]
    out |= {f"{slug(space)}-return.wav": sound for space, sound in mix.returns.items()}
    return out | {own_file(track): mix.parts[track.name] for track in score.tracks if track.group}


def own_file(track: Track) -> str:
    """The file in `stems` that holds a track by itself."""
    return f"parts/{slug(track.name)}.wav" if track.group else f"{slug(track.name)}.wav"


def write_all(score: Score, mix: mixing.Mix, folder: Path, written_in: Path) -> int:
    """Writes the mix, the stems, and everything beside them; answers with how many stems there are."""
    kept, before = folder / "score.json", []
    if kept.is_file() and kept.samefile(written_in) and "played" not in score.source:
        kept = folder / "score-played.json"
    if kept.is_file():
        try:
            before = load_json(kept)["played"]["stems"]
        except (ValueError, KeyError, TypeError):
            before = []
    stems = folder / "stems"
    for name in before:
        # Stems of parts the score no longer has would be taken for parts of this mix
        place = stems / "parts" if str(name).startswith("parts/") else stems
        (place / Path(str(name)).name).with_suffix(".wav").unlink(missing_ok=True)
    sounds = {stems / name: sound for name, sound in shared(score, mix).items()}
    for path in sounds:
        path.parent.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(len(os.sched_getaffinity(0))) as pool:
        list(pool.map(lambda made: save(*made), [(folder / "mix.wav", mix.master), *sounds.items()]))
    save_mp3(folder / "mix.wav", score.title)
    cues = [(score.timeline.quarters(at), name) for at, name in score.cues]
    midi.write(folder / f"{slug(score.title)}.mid", score.title, score.timeline, as_midi(score), cues)
    names = [path.relative_to(stems).as_posix() for path in sounds]
    kept.write_text(written(as_played(score, mix, written_in, folder, names)) + "\n", encoding="utf-8")
    (folder / "credits.md").write_text(credits(score), encoding="utf-8")
    parts = {track.name: stems / own_file(track) for track in score.tracks}
    (folder / "soundcraft.jsonl").write_text(session.lines(score, parts, free_session(slug(score.title))), encoding="utf-8")
    return len([name for name in names if not name.startswith("parts/")])


def seconds(text: str) -> float:
    """A time on the command line: `38`, or `38s`."""
    return float(text.strip().removesuffix("s"))


def main(argv: list[str] | None = None) -> None:
    """The command."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("score", nargs="?", type=Path, help="the score, a JSON file, or a MIDI file")
    ap.add_argument("folder", nargs="?", type=Path, help="where to write (music/<title>)")
    ap.add_argument("--instruments", nargs="?", const="", metavar="WORD", help="list the instruments, or those a word finds")
    ap.add_argument("--check", action="store_true", help="only read the score and open its sound files, and say what is wrong")
    ap.add_argument("--loudness", type=float, help="the mix's loudness in LUFS, in place of the score's")
    ap.add_argument("--from", dest="start", type=seconds, metavar="S", help="write a preview of a passage: where it starts, in seconds")
    ap.add_argument("--to", dest="end", type=seconds, metavar="S", help="and where it ends")
    ap.add_argument("--only", metavar="PART", help="write a preview of one part, with its reverb")
    a = ap.parse_args(argv)
    library = Library()
    if a.instruments is not None:
        print(instruments(library, a.instruments))
        return
    if a.score is None:
        ap.error("name a score, or ask for --instruments")
    try:
        score = read(a.score, library, {} if a.loudness is None else {"loudness": a.loudness})
    except Wrong as wrong:
        stop(wrong.problems)
    if a.only is not None and a.only not in [track.name for track in score.tracks]:
        stop([f'there is no part "{a.only}"; the score has {", ".join(track.name for track in score.tracks)}'])
    start, end = a.start or 0.0, score.seconds if a.end is None else a.end
    if not 0 <= start < min(end, score.seconds):
        stop([f"--from {start:g} --to {end:g} is no passage of a score of {score.seconds:.1f} s"])
    if a.check:
        clips = [track.clip for track in score.tracks if track.clip]
        clips += [Clip(pad.path, 0.0, 0.0, None, 0.0, 0.0, False) for track in score.tracks if track.pads for pad in track.pads.pads]
        if unread := [problem for clip in clips if (problem := opened(clip)[1])]:
            stop(unread)
        count = sum(len(track.notes) + len(track.hits) for track in score.tracks)
        print(f"{a.score} is ready to play: {score.title}, {clock(score.seconds)}, {len(score.tracks)} tracks, {count} notes")
        for note in [*score.remarks, *clashes(score, score.tracks, 0, score.seconds)]:
            print(f"NOTE: {note}")
        return
    mix = mixing.render(score, decode, a.only)
    if mix is None:
        stop(["all of it is silent: no part comes above -70 LUFS. Nothing was written."])
    sounds = {**mix.parts, **{f"{name} return": sound for name, sound in mix.returns.items()}}
    with ThreadPoolExecutor(len(os.sched_getaffinity(0))) as pool:
        loudness = dict(zip(sounds, pool.map(dsp.loudness, sounds.values())))
    if problems := silences(score, a.only, loudness):
        stop(problems)
    folder = a.folder or Path("music") / slug(score.title)
    folder.mkdir(parents=True, exist_ok=True)
    if a.start is None and a.end is None and a.only is None:
        count = write_all(score, mix, folder, a.score)
        path = folder / "mix.wav"
        beside = f"beside it: mix.mp3, stems/ ({count}), {slug(score.title)}.mid, the score as played, credits.md, soundcraft.jsonl"
    else:
        path = folder / "preview.wav"
        mix.master = passage(mix.master, start, end)
        save(path, mix.master)
        save_mp3(path, score.title)
        beside = "beside it: preview.mp3; the full mix and its files are as they were"
    print("\n".join([*report(score, mix, path, loudness, start, end), beside]))


def passage(sound: np.ndarray, start: float, end: float) -> np.ndarray:
    """A stretch of a sound, faded over 5 ms where it is cut."""
    piece = sound[:, round(start * dsp.RATE) : round(end * dsp.RATE)].copy()
    edge = min(piece.shape[1], dsp.RATE // 200)
    piece[:, :edge] *= dsp.fade(edge)
    piece[:, piece.shape[1] - edge :] *= dsp.fade(edge)[::-1]
    return piece


if __name__ == "__main__":
    main()
