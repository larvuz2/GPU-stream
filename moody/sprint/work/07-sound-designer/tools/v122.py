# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V122's sound: the maker's own mix, with the knocks brought forward wherever nobody is speaking.

    /opt/moody-tools/bin/python v122.py <empty work folder>

The film claims that the knock, copied in SoundCraft, is the only sound beside the voice until the door opens, so
nothing is added and SoundCraft's bounce is not rebuilt: the passed video's own sound is taken and turned up by
`LIFT` dB between the lines, where its knocks peak some 11 dB under the voice. The lines are spoken again only to
find their seconds. One gain per gap keeps the climb from 2 to 440 knocks a second as SoundCraft bounced it.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile
from scipy.ndimage import uniform_filter1d

import makeroom
from finalmix import RATE, open_film, speak
from scorecheck import ebu

COMMIT = "7a0b763c"
LIFT = 8.0
OPEN = 22.9
SAID = [(0.55, "Three knocks. Nobody opens."), (3.95, "What does he want?"),
        (9.30, "Somewhere past twenty a second, the knocks run together and begin to hum."),
        (16.20, "Four hundred and forty a second is the A that many orchestras tune to."),
        (21.10, "One knock, copied in SoundCraft."),
        (25.20, "Who is loudest near you? In a chat, describe that din, then play your video.")]


def main(work: Path) -> None:
    """Write `V122.mp4`."""
    work = work.resolve()
    open_film(work, "06-demo-maker", "V122", COMMIT, ["src/knock"])
    film, draft = work / "film.mp4", work / "draft.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", film, "-ar", str(RATE), "-ac", "2", "-c:a", "pcm_f32le", draft], check=True)
    sound = soundfile.read(draft, always_2d=True)[0]
    voice = speak(work, SAID, "am_michael", 1.05)[: len(sound)]
    said = np.zeros(len(sound))
    said[: len(voice)] = uniform_filter1d(np.abs(voice).max(1), RATE // 20) > 0.004
    # 0.12 s of lead and tail around the words, and a ramp of 0.1 s out of them
    held = uniform_filter1d((uniform_filter1d(said, RATE // 4) > 0).astype(float), RATE // 10)
    clock = np.arange(len(sound)) / RATE
    gain = LIFT * (1.0 - held) * np.clip((OPEN - clock) / 0.05, 0.0, 1.0)
    mix = sound * 10 ** (gain / 20)[:, None]
    raw, wav, out = work / "raw.wav", work / "mix.wav", work / "V122.mp4"
    soundfile.write(raw, mix, RATE, subtype="FLOAT")
    level = makeroom.TARGET - ebu(str(raw))[0]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af",
                    f"volume={level:.2f}dB,alimiter=limit=0.76:attack=3:release=60:level=false", "-ar", str(RATE), wav], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", film, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], check=True)
    pictures = [subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-map", "0:v", "-c", "copy", "-f", "md5", "-"],
                               capture_output=True, check=True).stdout for p in (film, out)]
    print("picture unchanged" if pictures[0] == pictures[1] else "PICTURE DIFFERS")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
