# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draft sound of V31, V35, V36, V37, V38, V39, V41, V42, and V54, synthesized here: the voice lines at their times, the effects, and the music.

    /opt/moody-tools/bin/python sound.py <audio folder> [v31|v35|v36|v37|v38|v39|v40|v41|v42|v54|v56|v58|v59]

V38, V56, and V59 have no split-chat ad to mix it, so their soundtracks are also written whole, as `mix.wav`.
"""

import json
import sys
from pathlib import Path

import numpy as np
import soundfile
from kokoro_onnx import Kokoro

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
from say import MODEL, spread  # noqa: E402

RATE = 48_000
LINES = {
    "v31": [
        (0.1, "From one cube to a chair."),
        (2.1, "Cut it."),
        (3.3, "Pull the legs down."),
        (6.1, "Push the back up."),
        (9.6, "I asked for it taller."),
        (11.5, "Walnut. Now spin."),
        (13.0, "Moody runs real Blender."),
        (14.75, "Open moody dot tools."),
    ],
    "v35": [
    (0.1, "A lighthouse waking up a harbor."),
    (3.5, "Paper?"),
    (4.7, "Ink print?"),
    (6.0, "Neon?"),
    (7.45, "Paper. That one."),
    (11.3, "Same shot. My look."),
    (15.0, "It's on Moody."),
    (16.4, "Go make yours."),
    ],
    "v36": [
        (0.1, "I told it once."),
        (2.4, "Next day. New project."),
        (4.1, "A cabin in the mountains."),
        (6.3, "It already knew."),
        (8.9, "No reminding it."),
        (12.4, "It's on Moody."),
        (13.8, "Go make yours."),
    ],
    "v37": [
        (0.1, "I asked for a side table."),
        (1.9, "Blender built it."),
        (3.2, "Make the top round."),
        (5.6, "Now, evening light."),
        (8.4, "And spin it."),
        (10.4, "Blender, in a browser tab."),
        (13.0, "It's on Moody."),
        (14.4, "Go make yours."),
    ],
    "v38": [
        (0.1, "See the price before it's made."),
        (2.5, "It's ten seconds long."),
        (4.6, "I cut it to five."),
        (6.2, "Now it's nine credits."),
        (8.5, "Nothing's made until I press Generate."),
        (11.9, "Open moody dot tools."),
    ],
    "v59": [
        (0.1, "See the price first."),
        (2.1, "Ten seconds, eighteen credits."),
        (4.4, "I cut it to five."),
        (6.0, "Now it's nine."),
        (7.3, "Nothing's made until I press Generate."),
        (15.3, "Open moody dot tools."),
    ],
    "v40": [
        (0.1, "A song, a cover, and a video."),
        (2.8, "All in one project."),
        (5.4, "A cover for it."),
        (9.0, "Then a video that moves to it."),
        (11.3, "Watch it follow the drums."),
        (16.3, "Open moody dot tools."),
    ],
    "v41": [
        (0.1, "I described my flat."),
        (2.3, "It drew the plan."),
        (4.8, "Rooms and sizes, all to scale."),
        (9.0, "Layers switch off."),
        (11.4, "Zoom in. Still sharp."),
        (13.6, "It's a real drawing."),
        (15.5, "It's on Moody."),
        (16.8, "Go make yours."),
    ],
    "v42": [
        (0.1, "That coin? Too high."),
        (2.5, "This game runs in a tab."),
        (4.4, "I asked for coins."),
        (6.5, "Then, a neon night."),
        (8.4, "So I asked to jump higher."),
        (11.2, "Got it."),
        (14.0, "Open moody dot tools."),
    ],
    "v54": [
        (0.1, "I asked for a lamp that bends."),
        (2.4, "Blender built it."),
        (4.5, "Then I made it red."),
        (7.7, "Now turn it around."),
        (9.8, "The Blender file is mine to keep."),
        (13.4, "Open moody dot tools."),
    ],
    "v56": [
        (0.1, "This half blurs."),
        (1.45, "This half never will."),
        (3.2, "A bakery logo, drawn in curves."),
        (5.45, "Zoom in."),
        (6.75, "The edge stays sharp."),
        (8.75, "Keep going."),
        (11.2, "Stamp it on a bag."),
        (14.15, "Hang it over the door."),
        (16.5, "SVG and PDF, sharp at any size."),
        (19.25, "And a PNG."),
        (20.5, "Open moody dot tools."),
    ],
    "v39": [
        (0.6, "I play this one."),
        (3.0, "On my own keyboard."),
        (5.5, "I asked for it warmer."),
        (8.6, "Then, an echo."),
        (11.6, "Made in a chat."),
        (14.7, "It's on Moody."),
        (16.2, "Go make yours."),
    ],
    "v58": [
        (0.6, "I play this one."),
        (3.0, "On my own keyboard."),
        (5.5, "I asked for it warmer."),
        (8.6, "Then, an echo."),
        (11.6, "Made in a chat."),
        (14.7, "It's on Moody."),
        (16.2, "Open moody dot tools."),
    ],
}


def voice(folder: Path, card: str) -> None:
    """Speaks each line and lays it at its time, with the words' times beside it.

    V31's, V38's, V40's, V42's, V54's, and V56's words are timed by the voice model, through the Scout's `read_aloud.py`, which `render.sh`
    puts beside the audio folder; the other cards' times are `say.py`'s guesses.
    """
    scout = folder.parents[1] / "scout"
    timed = None
    if card in ("v31", "v38", "v40", "v42", "v54", "v56", "v58", "v59"):
        sys.path.insert(0, str(scout))
        import read_aloud

        timed = read_aloud.speak
        kokoro = Kokoro(str(read_aloud.timed_model()), str(MODEL / "voices-v1.0.bin"))
    else:
        kokoro = Kokoro(str(MODEL / "kokoro-v1.0.onnx"), str(MODEL / "voices-v1.0.bin"))
    track = np.zeros(24_000 * (23 if card == "v56" else 21), dtype=np.float32)
    words = []
    for at, line in LINES[card]:
        if timed is None:
            audio, rate = kokoro.create(line, voice="af_heart", speed=1.05, lang="en-us")
        else:
            audio, said = timed(kokoro, [line], "af_heart", 1.05, 0.0, "en-us", 1)
            rate = 24_000
        loud = np.nonzero(np.abs(audio) > 0.01)[0]
        audio = audio[loud[0] : loud[-1] + 1]
        start = round(at * rate)
        track[start : start + len(audio)] += audio
        if timed is None:
            placed = spread(line, at, len(audio) / rate)
        else:
            cut = loud[0] / rate
            placed = [(w, max(a - cut, 0) + at, b - cut + at) for w, a, b in said]
        words += [{"text": w, "start": round(a, 3), "end": round(b, 3), "type": "word"} for w, a, b in placed]
        print(f"{at:5.2f} {len(audio) / rate:4.2f} s  {line}")
    # The address is spoken "moody dot tools" and captioned as one word.
    for n in range(len(words) - 2, 0, -1):
        if words[n]["text"] == "dot":
            words[n - 1] |= {"text": f"{words[n - 1]['text']}.{words[n + 1]['text']}", "end": words[n + 1]["end"]}
            del words[n : n + 2]
    soundfile.write(folder / "voice.wav", track, 24_000)
    (folder / "voice.words.json").write_text(json.dumps({"words": words}), encoding="utf-8")


def span(seconds: float) -> np.ndarray:
    """The times of a sound's samples."""
    return np.arange(int(seconds * RATE)) / RATE


def noise(seconds: float, smooth: int, seed: int = 1) -> np.ndarray:
    """Noise, darker the longer `smooth` is."""
    raw = np.random.default_rng(seed).standard_normal(int(seconds * RATE))
    out = np.convolve(raw, np.ones(smooth) / smooth, mode="same")
    return out / np.abs(out).max()


def tone(freq: float, seconds: float, decay: float) -> np.ndarray:
    """A decaying bell of two partials."""
    t = span(seconds)
    return (np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(2 * np.pi * freq * 2.76 * t)) * np.exp(-t * decay) * np.minimum(1, t * 400)


def music(seconds: float) -> np.ndarray:
    """A plucked arpeggio over four chords at 96 beats a minute, with a soft pad and a low pulse."""
    out = np.zeros(int(seconds * RATE))
    beat = 60 / 96
    chords = [(220.0, 261.63, 329.63), (174.61, 220.0, 261.63), (261.63, 329.63, 392.0), (196.0, 246.94, 293.66)]

    def put(sound: np.ndarray, at: float, level: float) -> None:
        a = int(at * RATE)
        b = min(len(out), a + len(sound))
        if a < b:
            out[a:b] += sound[: b - a] * level

    bar = beat * 4
    for n in range(int(seconds / bar) + 1):
        chord = chords[n % 4]
        t = span(bar)
        pad = sum(np.sin(2 * np.pi * f * t) for f in chord) * np.minimum(1, t * 3) * np.minimum(1, (bar - t) * 3)
        put(pad, n * bar, 0.05)
        for step in range(8):
            put(tone(chord[[0, 1, 2, 1][step % 4]] * 2, 0.6, 7), n * bar + step * beat / 2, 0.22)
        for step in range(4):
            t = span(0.3)
            put(np.sin(2 * np.pi * (chord[0] / 4 + 30 * np.exp(-t * 30)) * t) * np.exp(-t * 11), n * bar + step * beat, 0.45)
    return out


def played() -> np.ndarray:
    """V39's notes, `scenes/notes.json`, on its synth: bright at first, warmer from 7 s, echoing from 10 s."""
    notes = json.loads((Path(__file__).parent / "scenes" / "notes.json").read_text(encoding="utf-8"))
    out = np.zeros(20 * RATE)
    for at, note, length in notes:
        freq = 440 * 2 ** ((note - 69) / 12)
        warm = at >= 7
        tail = 0.5 if warm else 0.15
        t = span(length + tail)
        partials = [(1, 1.0), (2, 0.15)] if warm else [(1, 1.0), (2, 0.5), (3, 0.33), (4, 0.25)]
        wave = sum(level * np.sin(2 * np.pi * freq * n * t) for n, level in partials)
        attack = np.minimum(1, t * (40 if warm else 300))
        wave *= attack * np.exp(-t * 2) * np.minimum(1, (length + tail - t) / tail)
        for echo in range(3 if at >= 9 else 1):
            start = at + echo * 0.45
            if start < 0 or (echo and start < 10):
                continue
            a = int(start * RATE)
            b = min(len(out), a + len(wave))
            out[a:b] += wave[: b - a] * 0.4**echo * (0.6 if note < 53 else 1)
    return out


def effects() -> dict[str, np.ndarray]:
    """Every effect the ad names."""
    typing = np.zeros(int(2.2 * RATE))
    rng = np.random.default_rng(7)
    at = 0.0
    while at < 2.1:
        click = noise(0.02, 6, int(at * 1000) + 2) * np.exp(-span(0.02) * 260)
        a = int(at * RATE)
        typing[a : a + len(click)] += click * rng.uniform(0.5, 1)
        at += rng.uniform(0.06, 0.13)
    t = span(0.5)
    t2 = span(1.3)
    crackle = noise(1.3, 3, 5) * (np.random.default_rng(9).random(len(t2)) > 0.993)
    crackle = np.convolve(crackle, np.exp(-span(0.006) * 700), mode="same")
    boom = np.sin(2 * np.pi * (48 + 60 * np.exp(-span(1.5) * 9)) * span(1.5)) * np.exp(-span(1.5) * 2.6)
    return {
        "typing": typing,
        "send": tone(660, 0.18, 22) + np.pad(tone(990, 0.12, 25), (int(0.06 * RATE), 0)),
        "card_up": noise(0.5, 40) * np.sin(np.pi * t / 0.5) ** 2 * 0.8,
        "hover_tick": tone(1500, 0.09, 55),
        "knock": (np.sin(2 * np.pi * 150 * span(0.22)) + 1.4 * noise(0.22, 24, 6)) * np.exp(-span(0.22) * 28),
        "click": noise(0.05, 4) * np.exp(-span(0.05) * 120) + tone(420, 0.05, 80),
        "flip": noise(0.3, 14, 3) * np.sin(np.pi * span(0.3) / 0.3) ** 3,
        "burn": noise(1.3, 60, 4) * np.sin(np.pi * t2 / 1.3) + crackle / max(np.abs(crackle).max(), 1e-9),
        "boom_logo": boom + np.pad(tone(523.25, 1.0, 3.5) * 0.3, (0, len(boom) - RATE)),
    }


def shore(seconds: float) -> np.ndarray:
    """V59's sea and wind, swelling and falling."""
    t = span(seconds)
    swell = 0.55 + 0.45 * np.sin(2 * np.pi * t / 3.4) ** 2
    out = (noise(seconds, 90, 11) * swell + 0.35 * noise(seconds, 14, 12) * swell**3) * np.minimum(1, t * 2)
    return out / np.abs(out).max()


def mix(folder: Path, seconds: float, card: str) -> None:
    """V38's, V56's, or V59's soundtrack: the voice, the music under it, and an effect at each press and arrival."""
    out = np.zeros(int(seconds * RATE))

    def put(path: Path, at: float, gain: float) -> None:
        sound, rate = soundfile.read(path)
        sound = np.interp(np.arange(int(len(sound) * RATE / rate)) * rate / RATE, np.arange(len(sound)), sound)
        a = int(at * RATE)
        b = min(len(out), a + len(sound))
        out[a:b] += sound[: b - a] * 10 ** (gain / 20)

    put(folder / "music" / "bed.wav", 0, -17)
    if card == "v59":
        # The music steps back while the five seconds play, under the sea and the knocks.
        t = span(seconds)
        out *= 1 - 0.6 * np.clip((t - 9.8) * 3, 0, 1) * np.clip((15.2 - t) * 3, 0, 1)
        sea = shore(seconds - 9.6)
        out[len(out) - len(sea) :] += sea * 10 ** (-19 / 20)
    put(folder / "voice" / "voice.wav", 0, 0)
    cues = {
        "v38": (("click", 4.9, -9), ("click", 5.6, -9), ("boom_logo", 0.0, -15), ("send", 5.6, -7), ("flip", 5.6, -9), ("boom_logo", 11.7, -11)),
        "v59": (
            ("boom_logo", 0.0, -15), ("click", 4.8, -9), ("click", 5.5, -9), ("flip", 5.5, -11), ("send", 9.6, -7),
            ("card_up", 9.65, -9), ("boom_logo", 10.0, -11), ("knock", 11.85, -4), ("knock", 12.3, -4),
            ("knock", 12.75, -4), ("click", 13.75, -10), ("boom_logo", 13.8, -13), ("boom_logo", 15.0, -12),
        ),
        "v56": (
            ("boom_logo", 0.0, -15), ("flip", 2.95, -12), ("click", 3.6, -12), ("click", 4.2, -12), ("send", 4.7, -12),
            ("burn", 5.45, -18), ("flip", 6.4, -12), ("burn", 8.7, -16), ("flip", 9.7, -10), ("boom_logo", 11.45, -9),
            ("card_up", 14.0, -10), ("click", 14.5, -10), ("boom_logo", 16.4, -11),
        ),
    }
    for name, at, gain in cues[card]:
        put(folder / "sfx" / f"{name}.wav", at, gain)
    out *= np.minimum(1, (seconds - span(seconds)) / 1.0)
    soundfile.write(folder / "mix.wav", (out / max(1.0, np.abs(out).max())).astype(np.float32), RATE)


def main() -> None:
    """Writes voice, effects, and music under the audio folder."""
    folder = Path(sys.argv[1])
    for sub in ("voice", "sfx", "music"):
        (folder / sub).mkdir(parents=True, exist_ok=True)
    card = sys.argv[2] if len(sys.argv) > 2 else "v35"
    voice(folder / "voice", card)
    for name, sound in effects().items():
        soundfile.write(folder / "sfx" / f"{name}.wav", (sound / np.abs(sound).max() * 0.9).astype(np.float32), RATE)
    bed = played() if card in ("v39", "v58") else music(23 if card == "v56" else 21)
    soundfile.write(folder / "music" / "bed.wav", (bed / np.abs(bed).max() * 0.9).astype(np.float32), RATE)
    if card in ("v38", "v56", "v59"):
        mix(folder, {"v38": 15.0, "v56": 22.0, "v59": 18.0}[card], card)


if __name__ == "__main__":
    main()
