# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Tests of `listen`, which proves that a file or a web page is heard.

Each runs the script as `cutroom` does, on sounds made here whose level,
faults, tempo, key, and changes are known, and on small pages opened in a real
Chrome. NumPy and FFmpeg are needed for all of them; the pages also need a
Python with Playwright and a Chrome, and are skipped, saying which, where a
machine has neither. Run with `pytest addons/modal/cutroom`.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any

import pytest

np = pytest.importorskip("numpy", reason="listen measures sounds with NumPy")
pytest.importorskip("PIL", reason="listen draws its picture with Pillow")
pytestmark = pytest.mark.skipif(
    not shutil.which("ffmpeg") or not shutil.which("ffprobe"), reason="needs FFmpeg and FFprobe"
)

SCRIPT = Path(__file__).resolve().parent / "scripts" / "listen.py"
RATE = 48000


def seconds(length: float) -> Any:
    """The times of the samples of a sound this long."""
    return np.arange(int(length * RATE)) / RATE


def tone(length: float, pitch: float = 440, level: float = 0.2) -> Any:
    """A steady sine."""
    return level * np.sin(2 * np.pi * pitch * seconds(length))


def noise(length: float, level: float = 0.1) -> Any:
    """Steady white noise, the same every time."""
    return level * np.random.default_rng(7).standard_normal(int(length * RATE))


def beat(length: float, tempo: float) -> Any:
    """A drum on every beat and a hat between, from 0:00."""
    out = np.zeros(int(length * RATE))
    drum = 0.6 * np.sin(2 * np.pi * 60 * seconds(0.2)) * np.exp(-20 * seconds(0.2))
    hat = noise(0.04) * np.exp(-90 * seconds(0.04))
    for number in range(int(length * tempo / 30)):
        at = int(number * 30 / tempo * RATE)
        hit = hat if number % 2 else drum
        out[at : at + len(hit)] += hit[: len(out) - at]
    return out


def save(path: Path, sound: Any) -> Path:
    """Write samples, one column for each channel, as a 32-bit float WAV, so nothing is rounded or cut."""
    sound = np.asarray(sound, np.float32).reshape(len(sound), -1)
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(RATE), "-ac", str(sound.shape[1]), "-i", "-", "-c:a", "pcm_f32le", str(path)],
        input=sound.tobytes(), check=True,
    )
    return path


def listen(folder: Path, *args: object) -> subprocess.CompletedProcess[str]:
    """Run `cutroom listen` in a folder."""
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], cwd=folder, capture_output=True, text=True, check=False)


def facts(folder: Path, sound: Any, *args: object, code: int = 0) -> dict[str, Any]:
    """What `listen --json` says of a sound made here, asserting how it ended."""
    save(folder / "sound.wav", sound)
    done = listen(folder, "sound.wav", "--json", *args)
    assert done.returncode == code, done.stderr or done.stdout
    return json.loads(done.stdout)


def test_a_silent_file_is_an_error_and_says_so_in_plain_words(tmp_path: Path) -> None:
    save(tmp_path / "score.wav", np.zeros(3 * RATE))
    done = listen(tmp_path, "score.wav")
    assert done.returncode == 1
    assert "ERROR: score.wav: There is no sound in it." in done.stdout


def test_a_nearly_silent_file_is_an_error_too(tmp_path: Path) -> None:
    assert "next to silent" in facts(tmp_path, tone(3, level=0.003), code=1)["error"]
    blip = np.concatenate([np.zeros(5 * RATE), tone(0.1), np.zeros(25 * RATE)])
    assert "silent but for 0.1 s of its 30 s" in facts(tmp_path, blip, code=1)["error"]


def test_silence_that_is_meant_is_allowed(tmp_path: Path) -> None:
    assert facts(tmp_path, np.zeros(RATE), "--allow-silence")["state"] == "silent"


def test_a_video_without_a_sound_track_is_an_error(tmp_path: Path) -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=64x64:d=1", "-c:v", "mpeg4", str(tmp_path / "cut.mp4")], check=True)
    done = listen(tmp_path, "cut.mp4")
    assert done.returncode == 1
    assert "no sound track" in done.stdout


def test_one_silent_file_among_several_fails_them_all_and_each_is_reported(tmp_path: Path) -> None:
    save(tmp_path / "good.wav", noise(3))
    save(tmp_path / "bad.wav", np.zeros(3 * RATE))
    done = listen(tmp_path, "good.wav", "bad.wav")
    assert done.returncode == 1
    assert "good.wav" in done.stdout and "ERROR: bad.wav" in done.stdout


def test_a_quiet_file_passes_with_a_filter_that_makes_it_right(tmp_path: Path) -> None:
    found = facts(tmp_path, noise(5, 0.012))
    assert found["state"] == "quiet"
    advice = next(line for line in found["warnings"] if "quiet" in line)
    subprocess.run(["ffmpeg", "-v", "error", "-i", "sound.wav", "-af", advice.split('"')[1], "-c:a", "pcm_f32le", "loud.wav"], cwd=tmp_path, check=True)
    raised = json.loads(listen(tmp_path, "loud.wav", "--json").stdout)
    assert raised["lufs"] == pytest.approx(-14, abs=1)


def test_the_plain_facts_of_a_file_are_right(tmp_path: Path) -> None:
    found = facts(tmp_path, np.stack([tone(4), tone(4) / 2], axis=1))
    assert (found["seconds"], found["channels"], found["sample_rate"]) == (4.0, 2, RATE)
    assert found["true_peak_db"] == pytest.approx(20 * np.log10(0.2), abs=0.2)
    assert found["stereo"]["left_minus_right_db"] == pytest.approx(6, abs=0.1)
    assert found["stereo"]["correlation"] == 1
    assert found["balance"] == {"low": 0, "mid": 100, "high": 0}


def test_channels_out_of_phase_are_warned_of(tmp_path: Path) -> None:
    found = facts(tmp_path, np.stack([noise(3), -noise(3)], axis=1))
    assert found["stereo"]["correlation"] == -1
    assert any("out of phase" in line for line in found["warnings"])


def test_a_sound_a_phone_cannot_play_is_warned_of(tmp_path: Path) -> None:
    assert any("under 200 Hz" in line for line in facts(tmp_path, tone(4, 45, 0.5))["warnings"])


def test_each_fault_is_found_at_its_time(tmp_path: Path) -> None:
    sound = tone(10)
    sound[int(2.5 * RATE)] = 0.9
    sound[int(4 * RATE) : int(4.05 * RATE)] = 0
    sound[int(6 * RATE) : int(6.5 * RATE)] = np.clip(20 * tone(0.5), -1, 1)
    sound[int(8 * RATE) : int(9 * RATE)] = 0
    found = facts(tmp_path, sound)
    assert 2.5 == pytest.approx(found["clicks"]["at"][0], abs=0.01)
    assert found["dropouts"]["at"] == [{"start": pytest.approx(4, abs=0.01), "ms": pytest.approx(50, abs=3)}]
    assert found["clipped"]["count"] > 100
    assert found["clipped"]["at"][0] == pytest.approx(6, abs=0.02)
    assert [(one["start"], one["end"]) for one in found["silences"]] == [(pytest.approx(8, abs=0.05), pytest.approx(9, abs=0.05))]


def test_an_offset_is_measured_and_warned_of(tmp_path: Path) -> None:
    found = facts(tmp_path, noise(3) + 0.05)
    assert found["dc_offset"][0] == pytest.approx(0.05, abs=0.002)
    assert any("DC offset" in line for line in found["warnings"])


def test_a_hit_out_of_silence_is_no_click_and_a_sound_cut_in_away_from_zero_is_one(tmp_path: Path) -> None:
    after = seconds(1.0)
    body = 0.5 * np.cos(2 * np.pi * 60 * after) * np.exp(-3 * after)
    climbing = body * np.minimum(1, (np.arange(len(after)) + 1) / 4)
    for sound, clicks in ((climbing, 0), (body, 1)):
        found = facts(tmp_path, np.concatenate([np.zeros(RATE), sound]))
        assert found["clicks"]["count"] == clicks


def test_plain_noise_and_a_steady_tone_have_no_faults_no_beat_and_no_key(tmp_path: Path) -> None:
    for sound in (noise(12), tone(12)):
        found = facts(tmp_path, sound)
        assert found["clicks"]["count"] == found["dropouts"]["count"] == found["clipped"]["count"] == 0
        assert found["jumps"] == found["silences"] == []
        assert found["tempo"]["bpm"] is None and found["key"]["name"] is None


@pytest.mark.parametrize("tempo", [84, 112, 126])
def test_the_tempo_of_a_drum_is_found_or_its_half_or_double(tmp_path: Path, tempo: int) -> None:
    ratio = facts(tmp_path, beat(20, tempo))["tempo"]["bpm"] / tempo
    assert min(abs(ratio - one) / one for one in (0.5, 1, 2)) < 0.01


def test_the_key_of_a_cadence_is_found(tmp_path: Path) -> None:
    chords = [(261.6, 329.6, 392.0), (349.2, 440.0, 523.3), (392.0, 493.9, 587.3), (261.6, 329.6, 392.0)]
    found = facts(tmp_path, np.concatenate([sum(tone(2, pitch, 0.08) for pitch in chord) for chord in chords]))
    assert found["key"]["name"] == "C major"


def test_a_build_reads_down_the_sections(tmp_path: Path) -> None:
    found = facts(tmp_path, noise(24) * np.linspace(0.1, 1, 24 * RATE))
    levels = [one["level_db"] for one in found["sections"]]
    assert levels == sorted(levels)
    assert "builds" in found["sounds_like"]


def test_a_cue_says_what_lands_on_it_and_how_far_the_nearest_change_is(tmp_path: Path) -> None:
    sound = np.concatenate([tone(6, level=0.02), noise(6)])
    done = listen(save(tmp_path / "score.wav", sound).parent, "score.wav", "--cues", "0:06 drop, 8.5 whale, 40 end", "--json")
    drop, whale, end = json.loads(done.stdout)["cues"]
    assert drop["lands"] == "change" and drop["change_offset"] == pytest.approx(0, abs=0.06)
    assert drop["after_db"] - drop["before_db"] > 10
    assert whale["lands"] is None and whale["change_offset"] == pytest.approx(-2.5, abs=0.06)
    assert "past the end" in end["problem"]
    said = listen(tmp_path, "score.wav", "--cues", "0:06 drop, 8.5 whale").stdout
    assert "0:06.0 drop" in said and "It lands on the change." in said and "NOTHING LANDS ON IT." in said


def test_the_picture_is_wide_dark_and_marks_the_cues(tmp_path: Path) -> None:
    from PIL import Image

    save(tmp_path / "score.wav", np.concatenate([tone(5, level=0.02), noise(5)]))
    done = listen(tmp_path, "score.wav", "--cues", "5 drop", "--picture", "score.png")
    assert done.returncode == 0 and "picture: score.png" in done.stdout
    with Image.open(tmp_path / "score.png") as picture:
        pixels = np.asarray(picture.convert("RGB")).astype(int)
    assert pixels.shape[1] == 1200
    assert pixels[2, 2].max() < 40
    amber = (pixels[..., 0] > 200) & (pixels[..., 1] > 120) & (pixels[..., 2] < 80)
    assert abs(amber.sum(axis=0).argmax() - pixels.shape[1] / 2) < 30


def test_wrong_arguments_end_with_2(tmp_path: Path) -> None:
    save(tmp_path / "a.wav", noise(1))
    for args in ((), ("a.wav", "--page", "b.html"), ("a.wav", "--click", "#go"), ("a.wav", "--cues", "soon"), ("--page", "b.html", "--media", "Bad Name=a.wav")):
        assert listen(tmp_path, *args).returncode == 2


@lru_cache(maxsize=1)
def chrome_missing() -> str:
    """Why this machine cannot open a page, or nothing where it can."""
    sys.path.insert(0, str(SCRIPT.parent))
    import listen as script

    try:
        python = script.page_python()
    except SystemExit:
        return "no Python here has Playwright"
    ask = "from playwright.sync_api import sync_playwright as s\nwith s() as p: print(p.chromium.executable_path)"
    own = subprocess.run([python, "-c", ask], capture_output=True, text=True, check=False).stdout.strip()
    return "" if Path(os.environ.get("CHROME") or script.CHROME).is_file() or (own and Path(own).is_file()) else "no Chrome here"


@pytest.fixture
def page(tmp_path: Path) -> Any:
    """Opens a page made of this markup, with a five-second tone in its library, presses its button, and gives how the check ended."""
    if why := chrome_missing():
        pytest.skip(why)
    save(tmp_path / "score.wav", tone(5))

    def opened(markup: str, *args: object, media: bool = True, press: bool = True) -> subprocess.CompletedProcess[str]:
        (tmp_path / "page.html").write_text(f"<button id=go>Play</button>{markup}", encoding="utf-8")
        given = ["--media", "score=score.wav"] if media else []
        return listen(tmp_path, "--page", "page.html", *given, *(["--click", "#go"] if press else []), "--seconds", 2, *args)

    return opened


THROUGH_WEB_AUDIO = """<script>go.onclick = () => {
  const context = new AudioContext();
  context.createMediaElementSource(score).connect(context.destination);
  score.play();
};</script>"""
OSCILLATOR = """<script>
  const start = (context, level, after = 0) => {
    const gain = context.createGain(), tone = context.createOscillator();
    gain.gain.value = level;
    tone.connect(gain).connect(context.destination);
    tone.start(context.currentTime + after);
  };
</script>"""


def test_a_library_file_played_through_web_audio_is_heard(page: Any) -> None:
    done = page('<audio id=score crossorigin="anonymous" src="moody-media://score"></audio>' + THROUGH_WEB_AUDIO, "--json")
    assert done.returncode == 0, done.stdout + done.stderr
    found = json.loads(done.stdout)
    assert found["page"]["first_sound"] < 1
    assert found["page"]["played"] == ["moody-media://score"]
    assert found["true_peak_db"] == pytest.approx(20 * np.log10(0.2), abs=1)


def test_the_same_file_without_crossorigin_is_silent_and_the_cause_is_named(page: Any) -> None:
    done = page('<audio id=score src="moody-media://score"></audio>' + THROUGH_WEB_AUDIO)
    assert done.returncode == 1
    assert "ERROR: page.html: The page sends out no sound." in done.stdout
    assert 'without crossorigin="anonymous"' in done.stdout


def test_an_element_played_by_itself_is_heard_at_its_own_volume(page: Any) -> None:
    done = page('<audio id=score src="moody-media://score"></audio><script>go.onclick = () => { score.volume = 0.5; score.play(); };</script>', "--json")
    assert done.returncode == 0, done.stdout + done.stderr
    assert json.loads(done.stdout)["true_peak_db"] == pytest.approx(20 * np.log10(0.1), abs=1)


def test_a_context_that_stays_suspended_is_named(page: Any) -> None:
    markup = OSCILLATOR + "<script>const held = new AudioContext(); start(held, 0.2);</script>"
    done = page(markup, media=False)
    assert done.returncode == 1 and "stayed suspended" in done.stdout and "resume()" in done.stdout
    assert "--click" in page(markup, media=False, press=False).stdout


def test_a_page_that_starts_late_is_warned_of(page: Any) -> None:
    done = page(OSCILLATOR + "<script>go.onclick = () => start(new AudioContext(), 0.2, 2.5);</script>", "--seconds", 4, "--json", media=False)
    found = json.loads(done.stdout)
    assert found["page"]["first_sound"] == pytest.approx(2.5, abs=0.3)
    assert any("Nothing is heard for" in line for line in found["warnings"])


def test_cues_of_a_page_are_counted_from_its_own_sound_and_not_from_the_press(page: Any, tmp_path: Path) -> None:
    save(tmp_path / "hit.wav", np.concatenate([np.zeros(RATE), tone(3)]))
    late = '<audio id=hit src="moody-media://hit"></audio><script>go.onclick = () => setTimeout(() => hit.play(), 700);</script>'
    given = ("--media", "hit=hit.wav", "--cues", "1 hit", "--json")
    found = json.loads(page(late, *given, media=False).stdout)
    assert 0.7 <= found["page"]["zero"] < 1.2 and found["page"]["first_sound"] == pytest.approx(found["page"]["zero"] + 1, abs=0.1)
    assert found["cues"][0]["lands"] == "change" and found["seconds"] == pytest.approx(2, abs=0.05)
    pressed = json.loads(page(late, *given, "--zero", "press", media=False).stdout)
    assert pressed["page"]["zero"] == 0 and pressed["cues"][0]["lands"] is None


def test_a_page_that_plays_no_file_is_counted_from_the_first_sound_it_makes(page: Any) -> None:
    done = page(OSCILLATOR + "<script>go.onclick = () => start(new AudioContext(), 0.2, 0.6);</script>", media=False)
    assert "0:00       is where the page's own sound begins, 0." in done.stdout, done.stdout + done.stderr
    assert "  silent" not in done.stdout


def test_a_gain_of_zero_is_silence(page: Any) -> None:
    done = page(OSCILLATOR + "<script>go.onclick = () => start(new AudioContext(), 0);</script>", media=False)
    assert done.returncode == 1 and "sent out zeros" in done.stdout


def test_a_fetch_the_studio_would_refuse_is_refused_here(page: Any) -> None:
    done = page("<script>go.onclick = () => fetch('moody-media://score');</script>")
    assert done.returncode == 1 and "fetch of moody-media://score was refused" in done.stdout


def test_a_library_file_the_command_was_not_given_is_an_error_that_names_it(page: Any) -> None:
    done = page('<audio src="moody-media://score"></audio><audio src="moody-media://door"></audio>')
    assert done.returncode == 1
    assert "moody-media://door" in done.stderr and "--media door=FILE" in done.stderr and "score" not in done.stderr


def test_a_button_that_is_not_there_is_an_error_that_lists_the_ones_that_are(page: Any) -> None:
    done = page("", "--click", "#start", media=False, press=False)
    assert done.returncode == 1 and 'button#go "Play"' in done.stderr
