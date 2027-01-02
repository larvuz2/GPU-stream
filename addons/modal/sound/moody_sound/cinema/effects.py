# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What is done to a layer: to the clip it is made of, and then to the layer in its place.

`MAKES` bend a clip before it is laid down, and may change its length:
`reverse`, `stretch`, `grain`, `speed`, `bend`, `cut`, `fade`, and `loop`.
Their seconds count from the clip's start; those of a length that is made and
of a path are drawn out with the sound, those of `cut` and `fade` are not.

`EFFECTS` work on the layer where it lies, so their seconds are those of the
sound: filters that move, drive, level, width, a pass from one side to the
other, and the rest. All of them keep its length.

**Filters that move** are crossed between a ladder of exact ones, a third of
an octave apart (`scorekit.mixing.swept`), so that none zips or clicks; with a
resonance they are Pedalboard's ladder, whose cutoff is moved every 128
samples. **Drive** is at four times the rate, so that it does not alias.

**A pass** (`pass`) is a thing that flies by: for each moment its distance
gives its level, how much of the top the air takes, its side, and the delay
that bends its pitch down as it goes.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from moody_sound.cinema import signal
from moody_sound.cinema.signal import RATE, dsp, mixing
from moody_sound.cinema.words import Call, Clock, Path, Value
from moody_sound.libraries import grain as grains
from moody_sound.libraries import render
from moody_sound.libraries import stretch as stretching
from moody_sound.libraries.moves import Move

SOUND_SPEED = 343.0


@dataclass
class Bench:
    """What an effect works with beside the sound."""

    clock: Clock
    random: np.random.Generator
    half_steps: int = 0
    """How far the sound is from the key it is written in, for effects that are tuned."""
    cut: float = 0.0
    """Octaves every low pass is moved by."""
    drive: float = 0.0
    """Decibels every drive is turned up by."""

    def read(self, value: Value, length: int, step: int = 1) -> np.ndarray:
        """A value at every `step`th sample."""
        times = np.arange(0, length, step) / RATE
        return value.read(self.clock, times) if isinstance(value, Path) else np.full(len(times), float(value))

    def seed(self) -> int:
        """A number for what draws by lot itself."""
        return int(self.random.integers(1 << 31))


Effect = Callable[[np.ndarray, Call, Bench], np.ndarray]


def _move(name: str, value: Value, clock: Clock) -> float | Move:
    """A value of a clip as the granulator and the stretcher read it."""
    return Move(name, [clock.at(at) for at, _ in value.points], [to for _, to in value.points]) if isinstance(value, Path) else value


def reverse(sound: np.ndarray, call: Call, bench: Bench) -> np.ndarray:
    """Backward."""
    return sound[:, ::-1].copy()


def stretch(sound: np.ndarray, call: Call, bench: Bench) -> np.ndarray:
    """`stretch TIMES window= seconds= freeze= pitch=`: PaulStretch; `seconds` in place of times makes it that long."""
    seconds = bench.clock.at(call.number(-1, "seconds", 0.0))
    freeze = call.named.get("freeze")
    times = call.value(0, "times", 8.0)
    if seconds and freeze is None:
        times = seconds * RATE / sound.shape[1]
    return stretching.stretch(
        sound, _move("times", times, bench.clock), call.number(-1, "window", 0.35), None if freeze is None else _move("freeze", call.value(-1, "freeze", 0.0), bench.clock),
        seconds or None, _move("pitch", call.value(-1, "pitch", 0.0), bench.clock), seed=bench.seed(),
    )  # fmt: skip


def grain(sound: np.ndarray, call: Call, bench: Bench) -> np.ndarray:
    """`grain SECONDS size= density= spray= pitch= scatter= at= speed= spread= reverse=`: a cloud of the clip's grains."""
    place = call.named.get("at")
    named = {name: _move(name, call.value(-1, name, otherwise), bench.clock) for name, otherwise in (("density", 40.0), ("spray", 0.05), ("pitch", 0.0), ("scatter", 0.0), ("spread", 0.7), ("reverse", 0.0))}
    return grains.grain(
        sound, _move("size", call.value(-1, "size", 0.09), bench.clock), position=None if place is None else _move("at", call.value(-1, "at", 0.0), bench.clock),
        speed=call.number(-1, "speed", 1.0), seconds=bench.clock.at(call.number(0, "seconds", 0.0)) or None, seed=bench.seed(), **named,
    )  # fmt: skip


def speed(sound: np.ndarray, call: Call, bench: Bench) -> np.ndarray:
    """`speed HALF_STEPS`: played higher and shorter, or lower and longer, as a tape is."""
    moved = call.number(0, "by", 0.0)
    return dsp.resampled(sound, 2 ** (-moved / 12)) if moved else sound


def bend(sound: np.ndarray, call: Call, bench: Bench) -> np.ndarray:
    """`bend PATH`: the clip's pitch and speed moved over time, in half steps."""
    value = call.value(0, "by", 0.0)
    if not isinstance(value, Path):
        return speed(sound, call, bench)
    times = np.array([bench.clock.at(at) for at, _ in value.points])
    return mixing.varispeed(sound, signal.line(times, np.array([to for _, to in value.points])), 0.0, None)


def cut(sound: np.ndarray, call: Call, bench: Bench) -> np.ndarray:
    """`cut START END`: only that part of the clip."""
    return sound[:, round(call.number(0, "from", 0.0) * RATE) : round(call.number(1, "to", 1e4) * RATE)].copy()


def fade(sound: np.ndarray, call: Call, bench: Bench) -> np.ndarray:
    """`fade IN OUT`: seconds over which the clip comes and goes."""
    out = sound.copy()
    for side, seconds in enumerate((call.number(0, "in", 0.0), call.number(1, "out", 0.0))):
        span = min(out.shape[1], round(seconds * RATE))
        if span:
            curve = dsp.fade(span)
            if side:
                out[:, -span:] *= curve[::-1]
            else:
                out[:, :span] *= curve
    return out


def loop(sound: np.ndarray, call: Call, bench: Bench) -> np.ndarray:
    """`loop SECONDS over=`: the clip again and again, each turn crossed into the next."""
    wanted = round(bench.clock.at(call.number(0, "seconds", 10.0)) * RATE)
    over = min(sound.shape[1] // 2, round(call.number(-1, "over", 0.5) * RATE))
    step = sound.shape[1] - over
    turn = sound.copy()
    turn[:, :over] *= np.sqrt(dsp.fade(over))
    turn[:, -over:] *= np.sqrt(dsp.fade(over)[::-1])
    out = np.zeros((2, wanted + sound.shape[1]), np.float32)
    for start in range(0, wanted, step):
        out[:, start : start + turn.shape[1]] += turn
    return out[:, :wanted]


def _swept(sound: np.ndarray, call: Call, bench: Bench, low: bool) -> np.ndarray:
    cutoff, resonance = call.value(0, "at", 20000.0 if low else 20.0), call.number(-1, "q", 0.0)
    moved = 2.0**bench.cut if low else 1.0
    times = np.arange(0, sound.shape[1] / RATE + 0.05, 0.05)
    values = cutoff.read(bench.clock, times) if isinstance(cutoff, Path) else np.full(len(times), cutoff)
    values = np.clip(values * moved, 20.0, 20000.0)
    if resonance:
        return _ladder(sound, np.interp(np.arange(0, sound.shape[1], 128) / RATE, times, values), resonance, low)
    if not isinstance(cutoff, Path):
        return dsp.filtered(sound, (dsp.low_pass if low else dsp.high_pass)(float(values[0]), int(call.number(-1, "order", 4.0))))
    return mixing.swept(sound, signal.line(times, values), low)


def _ladder(sound: np.ndarray, cutoffs: np.ndarray, resonance: float, low: bool) -> np.ndarray:
    import pedalboard

    mode = pedalboard.LadderFilter.Mode
    made = pedalboard.LadderFilter(mode.LPF24 if low else mode.HPF24, cutoff_hz=float(cutoffs[0]), resonance=min(resonance, 0.95), drive=1.0)
    out = []
    for index, start in enumerate(range(0, sound.shape[1], 128)):
        made.cutoff_hz = float(cutoffs[min(index, len(cutoffs) - 1)])
        out.append(made.process(sound[:, start : start + 128].astype(np.float32), RATE, buffer_size=128, reset=index == 0))
    return np.concatenate(out, axis=1)


def low(sound: np.ndarray, call: Call, bench: Bench) -> np.ndarray:
    """`low HERTZ q=`: a low pass, still or moving."""
    return _swept(sound, call, bench, True)


def high(sound: np.ndarray, call: Call, bench: Bench) -> np.ndarray:
    """`high HERTZ q=`: a high pass, still or moving."""
    return _swept(sound, call, bench, False)


def bell(sound: np.ndarray, call: Call, bench: Bench) -> np.ndarray:
    """`bell HERTZ DECIBELS q=`: one band up or down."""
    center, amount, sharp = call.number(0, "at", 1000.0), call.number(1, "by", 0.0), call.number(-1, "q", 1.0)
    root = float(10 ** (amount / 40))

    def response(f: np.ndarray) -> np.ndarray:
        s = 1j * np.maximum(f, 1e-6) / center
        return (s * s + s * root / sharp + 1) / (s * s + s / (root * sharp) + 1)

    return dsp.filtered(sound, response)


def shelf(sound: np.ndarray, call: Call, bench: Bench) -> np.ndarray:
    """`shelf HERTZ DECIBELS side=low|high`: everything under or over a frequency up or down."""
    corner, amount = call.number(0, "at", 1000.0), call.number(1, "by", 0.0)
    under = call.word(-1, "side", "high") == "low"
    root = float(10 ** (amount / 40))

    def response(f: np.ndarray) -> np.ndarray:
        s = 1j * np.maximum(f, 1e-6) / corner
        wide = np.sqrt(root) * 1.414 * s
        if under:
            return root * (s * s + wide + root) / (root * s * s + wide + 1)
        return root * (root * s * s + wide + 1) / (s * s + wide + root)

    return dsp.filtered(sound, response)


def tuned(sound: np.ndarray, call: Call, bench: Bench) -> np.ndarray:
    """`tuned D2,A2,F3 sharp= over= mix=`: rings on those notes and their overtones, as strings do that are played at."""
    from moody_sound.cinema.words import key

    keys = [key(name) + bench.half_steps for name in call.word(0, "notes", "D2").split(",")]
    sharp, over, mix = call.number(-1, "sharp", 60.0), int(call.number(-1, "over", 5.0)), call.number(-1, "mix", 1.0)
    centers = [(440 * 2 ** ((k - 69) / 12) * n * (1 + 0.0004 * n * n), n**-0.7) for k in keys for n in range(1, over + 1)]
    signs = bench.random.choice((-1.0, 1.0), len(centers))

    def response(f: np.ndarray) -> np.ndarray:
        out = np.zeros(len(f), np.complex128)
        for (center, strength), sign in zip(centers, signs, strict=True):
            s = 1j * np.maximum(f, 1e-6) / center
            out += sign * strength * (s / sharp) / (s * s + s / sharp + 1)
        return out

    wet = dsp.filtered(sound, response)
    level, dry = signal.loudest(wet)[0], signal.loudest(sound)[0]
    return wet * np.float32(signal.gain(dry - level) * mix) + sound * np.float32(1 - mix)


def drive(sound: np.ndarray, call: Call, bench: Bench) -> np.ndarray:
    """`drive DECIBELS`: saturation, its peaks kept where they were."""
    amount = call.value(0, "by", 6.0)
    times = np.arange(0, sound.shape[1] / RATE + 0.05, 0.05)
    values = amount.read(bench.clock, times) if isinstance(amount, Path) else np.full(len(times), amount)
    return mixing.driven(sound, signal.line(times, np.maximum(values + bench.drive, 0.0)))


def tape(sound: np.ndarray, call: Call, bench: Bench) -> np.ndarray:
    """`tape DRIVE wow= flutter= loss=`: CHOW's tape machine, each from 0 to 1; `loss` puts the head further off."""
    settings: dict[str, str | float] = {
        "Tape Drive": call.number(0, "drive", 0.5), "Wow Depth": call.number(-1, "wow", 0.0), "Flutter Depth": call.number(-1, "flutter", 0.0),
        "Wow Variance": 0.4 if call.named.get("wow") else 0.0, "Tape Spacing": 0.1 + 12 * call.number(-1, "loss", 0.0),
    }  # fmt: skip
    return render.effect("CHOW Tape Model", sound, settings, seed=bench.seed()).sound


def crush(sound: np.ndarray, call: Call, bench: Bench) -> np.ndarray:
    """`crush BITS every=`: few bits, and each sample held for some others."""
    bits, every = call.number(0, "bits", 8.0), max(1, int(call.number(-1, "every", 1.0)))
    top = float(np.abs(sound).max()) or 1.0
    held = np.repeat(sound[:, ::every], every, axis=1)[:, : sound.shape[1]]
    return np.round(held / top * 2 ** (bits - 1)) / np.float32(2 ** (bits - 1)) * np.float32(top)


def shift(sound: np.ndarray, call: Call, bench: Bench) -> np.ndarray:
    """`shift HERTZ`: every frequency moved by the same amount, which takes the harmony out of a tone; a path glides."""
    amount = call.value(0, "by", 30.0)
    size = dsp.fft_size(sound.shape[1])
    spectrum = np.fft.fft(sound, size)
    spectrum[:, size // 2 + 1 :] = 0
    spectrum[:, 1 : size // 2] *= 2
    whole = np.fft.ifft(spectrum)[:, : sound.shape[1]]
    turning = np.exp(2j * np.pi * np.cumsum(bench.read(amount, sound.shape[1])) / RATE)
    return (whole * turning).real.astype(np.float32)


def snap(sound: np.ndarray, call: Call, bench: Bench) -> np.ndarray:
    """`snap DECIBELS hold=`: the front of every stroke up, or what follows it down where it is negative."""
    amount, hold = call.number(0, "by", 6.0), call.number(-1, "hold", 0.03)
    power = np.square(sound).mean(axis=0)
    quick, slow = (_smooth(power, seconds) for seconds in (0.0015, hold))
    rise = np.clip(10 * np.log10((quick + 1e-10) / (slow + 1e-10)) / 6, 0, 1)
    return sound * signal.gain(amount * (rise if amount > 0 else rise - 1) * (1 if amount > 0 else -1)).astype(np.float32)


def _smooth(power: np.ndarray, seconds: float) -> np.ndarray:
    """A one-sided average over `seconds`, which never knows what comes."""
    span = max(1, round(seconds * RATE))
    running = np.concatenate([np.zeros(span), np.cumsum(power, dtype=np.float64)])
    return np.maximum(running[span:] - running[:-span], 0)[: len(power)] / span


def squeeze(sound: np.ndarray, call: Call, bench: Bench) -> np.ndarray:
    """`squeeze THRESHOLD RATIO attack= release=`: a compressor; the threshold is under the loudest stretch, in decibels."""
    import pedalboard

    under = signal.loudest(sound)[0] + call.number(0, "under", -12.0)
    made = pedalboard.Compressor(under, call.number(1, "ratio", 3.0), call.number(-1, "attack", 15.0), call.number(-1, "release", 180.0))
    return made.process(sound.astype(np.float32), RATE, reset=True)


def level(sound: np.ndarray, call: Call, bench: Bench) -> np.ndarray:
    """`level PATH`: decibels over time; what is at -60 is silent."""
    along = bench.read(call.value(0, "by", 0.0), sound.shape[1])
    made = signal.gain(along)
    return sound * np.where(along < 0, np.maximum(made - 0.001, 0) / 0.999, made).astype(np.float32)


def sway(sound: np.ndarray, call: Call, bench: Bench) -> np.ndarray:
    """`sway DECIBELS HERTZ`: each side louder and softer by lot, slowly, so that a held sound is alive."""
    depth, rate = call.number(0, "by", 3.0), call.number(1, "rate", 0.25)
    return sound * signal.gain(np.stack([_wander(sound.shape[1], rate, bench) for _ in range(2)]) * depth).astype(np.float32)


def _wander(length: int, rate: float, bench: Bench) -> np.ndarray:
    """A smooth way by lot between -1 and 1, turning about `rate` times a second."""
    count = int(length / RATE * rate * 2) + 4
    points = bench.random.uniform(-1, 1, count)
    along = np.arange(length) / RATE * rate * 2
    place = along.astype(int)
    part = along - place
    part = part * part * (3 - 2 * part)
    return points[place] * (1 - part) + points[place + 1] * part


def throb(sound: np.ndarray, call: Call, bench: Bench) -> np.ndarray:
    """`throb DECIBELS HERTZ shape= phase=`: louder and softer in time, its rate a number or a path; a higher shape makes short pulses."""
    depth, shape = call.value(0, "by", 12.0), call.number(-1, "shape", 1.0)
    rate = bench.read(call.value(1, "rate", 4.0), sound.shape[1])
    turned = np.cumsum(rate) / RATE + call.number(-1, "phase", 0.0)
    wave = (0.5 + 0.5 * np.cos(2 * np.pi * turned)) ** shape
    return sound * signal.gain((wave - 1) * bench.read(depth, sound.shape[1])).astype(np.float32)


def pan(sound: np.ndarray, call: Call, bench: Bench) -> np.ndarray:
    """`pan PATH`: from -1, left, to 1, right; the side it leaves is folded into the other."""
    place = np.clip(bench.read(call.value(0, "to", 0.0), sound.shape[1]), -1, 1).astype(np.float32)
    left, right = np.clip(-place, 0, 1) * np.pi / 2, np.clip(place, 0, 1) * np.pi / 2
    return np.stack([sound[0] * np.cos(right) + sound[1] * np.sin(left), sound[1] * np.cos(left) + sound[0] * np.sin(right)]).astype(np.float32)


def width(sound: np.ndarray, call: Call, bench: Bench) -> np.ndarray:
    """`width TIMES over=`: the difference of the sides, more or less of it, over a frequency; 0 is mono."""
    times, over = bench.read(call.value(0, "times", 1.0), sound.shape[1]).astype(np.float32), call.number(-1, "over", 0.0)
    middle, side = (sound[0] + sound[1]) / 2, (sound[0] - sound[1]) / 2
    upper = dsp.filtered(side[None], dsp.high_pass(over, 2))[0] if over else side
    side = side + upper * (times - 1)
    return np.stack([middle + side, middle - side]).astype(np.float32)


def double(sound: np.ndarray, call: Call, bench: Bench) -> np.ndarray:
    """`double CENTS mix= delay=`: copies a little late and out of tune, one for each side: one player becomes several.

    The copies of the two sides move apart and not together, so the sound is
    as loud in mono.
    """
    cents, mix, late = call.number(0, "by", 10.0), call.number(-1, "mix", 0.6), call.number(-1, "delay", 0.019)
    length = sound.shape[1]
    along = np.arange(length, dtype=np.float64)
    out = sound * np.float32(1 - 0.35 * mix)
    middle = sound.mean(axis=0)
    for side in range(2):
        for copy in range(2):
            rate = 0.35 + 0.5 * bench.random.random()
            swing = (2 ** (cents / 1200) - 1) / (2 * np.pi * rate) * RATE
            delay = (late * (1 + 0.45 * copy + 0.2 * side)) * RATE + swing * np.sin(2 * np.pi * (rate * along / RATE + bench.random.random()))
            source = 0.6 * sound[side if copy == 0 else 1 - side] + 0.4 * middle
            out[side] += np.interp(along - np.maximum(delay, 1), along, source, left=0).astype(np.float32) * np.float32(mix * 0.6)
    return out.astype(np.float32)


def passes(sound: np.ndarray, call: Call, bench: Bench) -> np.ndarray:
    """`pass SECOND speed= near= side=`: the sound flies by, nearest at that second of the recipe.

    `speed` is in meters a second, `near` how many meters off it goes by, and
    `side` 1 from left to right or -1 back.
    """
    when = bench.clock.at(call.number(0, "at", 1.0))
    fast, near, side = call.number(-1, "speed", 40.0), call.number(-1, "near", 6.0), call.number(-1, "side", 1.0)
    length = sound.shape[1]
    times = np.arange(length) / RATE
    along = fast * (times - when)
    far = np.sqrt(along**2 + near**2)
    source = np.interp(times - (far - near) / SOUND_SPEED, times, sound[0], 0, 0), np.interp(times - (far - near) / SOUND_SPEED, times, sound[1], 0, 0)
    moved = np.stack(source).astype(np.float32) * (near / far).astype(np.float32)
    points = np.arange(0, length, RATE // 50)
    air = np.clip(16000 * (near / far[points]) ** 0.8, 250, 18000)
    moved = mixing.swept(moved, signal.line(times[points], air), True)
    bent = Bench(Clock(), bench.random)
    place = Path(tuple((float(times[point]), float(0.85 * side * along[point] / far[point])) for point in points))
    return pan(moved, Call("pan", (place,)), bent)


def echo(sound: np.ndarray, call: Call, bench: Bench) -> np.ndarray:
    """`echo SECONDS again= dark= level=`: repeats from side to side, each duller than the last."""
    gap, again, dark, loud = bench.clock.unit * call.number(0, "every", 0.375), call.number(-1, "again", 0.5), call.number(-1, "dark", 3000.0), call.number(-1, "level", -8.0)
    out, turn = sound.copy(), sound * np.float32(signal.gain(loud))
    step, count = round(gap * RATE), 0
    while (count + 1) * step < sound.shape[1] and again**count > 0.002:
        count += 1
        turn = dsp.filtered(turn, dsp.low_pass(dark, 2))[::-1]
        out[:, count * step :] += turn[:, : sound.shape[1] - count * step] * np.float32(again ** (count - 1))
    return out


MAKES: dict[str, Effect] = {"reverse": reverse, "stretch": stretch, "grain": grain, "speed": speed, "bend": bend, "cut": cut, "fade": fade, "loop": loop}
EFFECTS: dict[str, Effect] = {
    "low": low, "high": high, "bell": bell, "shelf": shelf, "tuned": tuned, "drive": drive, "tape": tape, "crush": crush, "shift": shift, "snap": snap,
    "squeeze": squeeze, "level": level, "sway": sway, "throb": throb, "pan": pan, "width": width, "double": double, "pass": passes, "echo": echo,
}  # fmt: skip
