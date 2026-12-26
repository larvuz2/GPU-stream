# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Rebuild a maker's voice and music apart, on one scale, into `<work>/stems/<card>/`.

    python stems.py <work> <card>

Each maker's own sound step is run again from its branch, extracted under `<work>/br`, so the two tracks are
the ones in the delivered film. V75 is the one change: its sea of shaped noise gives way to the soundfont's surf.
"""

import importlib
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile

S, card = Path(sys.argv[1]), sys.argv[2]
out = S / "stems" / card
TOOLS = S / "fac/moody/sprint/factory/tools"; PY = sys.executable
READER = "origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py"
BR = S / "br"

def load(path):
    """Import a maker's script from where it was extracted."""
    sys.path.insert(0, str(path.parent))
    return importlib.import_module(path.stem)

def keep(bed, voice):
    """Write the two tracks at 48 kHz."""
    soundfile.write(out / "bed.wav", bed, 48000, subtype="FLOAT")
    soundfile.write(out / "voice.wav", voice, 48000, subtype="FLOAT")

if card == "V75":
    work = BR / "05-film-maker/moody/sprint/work/05-film-maker"
    make = load(work / "v75/make.py")
    (out / "lines.txt").write_text("\n".join(make.SPOKEN) + "\n")
    subprocess.run([PY, str(make.SAY), "lines.txt", "--out", "say", "--speed", "1.08"], cwd=out, check=True, capture_output=True)
    sys.path.insert(0, str(TOOLS)); import band
    read, place, got = band.read, band.place, {}
    def reading(p):
        """Remember the voice the score reads."""
        got["speech"] = read(p); return got["speech"]
    def placing(base, sound, at, *a):
        """Keep the music as it stands before the voice goes on it, and the voice alone."""
        if sound is got.get("speech"):
            got["bed"] = base.copy(); v = np.zeros_like(base); place(v, sound, at, *a); got["voice"] = v
        return place(base, sound, at, *a)
    band.read, band.place = reading, placing
    # the maker's sea is shaped noise; the soundfont's recorded surf takes its place, at the level the noise had
    band.INSTRUMENTS["seashore"] = 122
    shore = band.Band(bpm=60, seed=751, loose=0.0)
    shore.play("seashore", [(at, 4.6, "C4", 0.5) for at in np.arange(0.0, make.SECONDS - 1.0, 4.3)])
    surf = shore.render(make.SECONDS)
    surf *= 0.011 / np.sqrt(np.mean(surf ** 2))
    source = (work / "v75/make.py").read_text()
    assert "music += sea * 0.05" in source
    make.surf = surf
    exec(compile(source.replace("music += sea * 0.05", "music += surf"), str(work / "v75/make.py"), "exec"), make.__dict__)
    make.surf = surf
    make.score(out / "track.wav", out / "say.wav", TOOLS)
    keep(got["bed"], got["voice"])
elif card == "V85":
    import os
    os.environ.setdefault("SPRINT_CLONE", "/tmp/sprint")
    make = load(BR / "03-shader-artist/moody/sprint/work/03-shader-artist/v85/make.py")
    voice, _ = make.speak(out)
    bed = make.music(out)[: len(voice)]
    bed = np.pad(bed, ((0, len(voice) - len(bed)), (0, 0)))
    bed *= 0.22 / np.abs(bed).max()
    loud = np.convolve(np.abs(voice), np.ones(4800) / 4800, mode="same")
    bed *= (1 - 0.5 * np.clip(loud / 0.04, 0, 1))[:, None]
    keep(bed, np.repeat((0.75 * voice / np.abs(voice).max())[:, None], 2, 1))
elif card == "V88":
    film = load(BR / "06-demo-maker/moody/sprint/work/06-demo-maker/src/foxhill/film.py")
    for name, ref in (("read_aloud.py", READER), ("band.py", "origin/claude/epic-wozniak-o4tvfa:moody/sprint/factory/tools/band.py")):
        (out / name).write_bytes(subprocess.run(["git", "-C", "/tmp/sprint", "show", ref], capture_output=True, check=True).stdout)
    film.DIR = out
    film.speak()
    voice, rate = soundfile.read(out / "voice.wav")
    film.sound()
    mix = soundfile.read(out / "mix.wav")[0]
    assert rate == 48000
    v = np.repeat(voice[:, None], 2, 1)[: len(mix)]
    # the mix is k * (bed + voice): k is fitted where the voice is loud
    loud = np.abs(voice[: len(mix)]) > 0.1
    k = float(np.sum(mix[loud] * v[loud]) / np.sum(v[loud] ** 2))
    keep(mix - k * v, k * v)
elif card == "V87":
    work = BR / "04-motion-designer/moody/sprint/work/04-motion-designer"
    d = work / "motion/V87"
    speak = BR / "04-motion-designer/moody/sprint/tools/say.py"
    if (d / "read-aloud").exists(): speak = work / "read_aloud.py"
    subprocess.run([PY, str(speak), str(d / "script.txt"), "--out", str(d / "voice"), "--voice", (d / "voice-name").read_text().strip(),
                    "--speed", (d / "speed").read_text().strip(), "--gap", "0.14"], cwd=work, check=True)
    if (d / "pause").exists(): subprocess.run([PY, "pause.py", "motion/V87"], cwd=work, check=True)
    subprocess.run(["cutroom", "motion", "time", "motion/V87", "--voice", "motion/V87/voice.wav", "--script", "motion/V87/script.txt",
                    "--words", "motion/V87/voice.motion.json"], cwd=work, check=True)
    for art in sorted(d.glob("*.py")): subprocess.run([PY, str(art)], cwd=work, check=True)
    bed, r = soundfile.read(d / "bed.wav", always_2d=True)
    voice, vr = soundfile.read(d / "voice.wav", always_2d=True)
    from scipy.signal import resample_poly
    voice = resample_poly(voice, 48000, vr, axis=0)
    voice = np.repeat(voice[:, :1], 2, 1)
    v = np.zeros_like(bed); v[: min(len(v), len(voice))] = voice[: len(v)]
    keep(bed, v)
