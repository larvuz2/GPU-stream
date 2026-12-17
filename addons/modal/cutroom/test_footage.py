# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Tests of the frame-exact footage commands: `offsets`, `splice`, `composite`, `same`, and `lag`.

Each runs the script as `cutroom` does, as a file of its own folder with the
temporary project folder as its working directory, on footage made here: a
clip of three shots of panned noise, its frame number burned into every frame
as bits a test reads back, tagged BT.709 limited range as delivery footage
is, and a sound of low-passed noise. What they hold is what the studio
skill's footage reference says of each command, measured there on a longer
clip. FFmpeg and NumPy are needed for all of them and OpenCV for
`composite`; a machine without one skips, saying which. Run with
`pytest addons/modal/cutroom`.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy", reason="the footage commands read frames with NumPy")
pytestmark = pytest.mark.skipif(
    not shutil.which("ffmpeg") or not shutil.which("ffprobe"), reason="needs FFmpeg and FFprobe"
)

SCRIPTS = Path(__file__).resolve().parent / "scripts"
W, H = 320, 180
RATE = "24000/1001"
CUTS = (24, 48)
FRAMES = 72
TAGS = "color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv"
TO_YUV = f"scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams={TAGS}"
BITS, BLOCK = 8, 16
SOUND_RATE = 48000


def run(name: str, *args: object, folder: Path, ok: bool = True) -> subprocess.CompletedProcess[str]:
    """Run one footage command in `folder`, as `cutroom NAME ARGS` would there, asserting its success where `ok`."""
    done = subprocess.run(
        [sys.executable, str(SCRIPTS / f"{name}.py"), *map(str, args)],
        cwd=folder, capture_output=True, text=True, check=False,
    )
    if ok:
        assert done.returncode == 0, done.stderr
    return done


def ffmpeg(*args: object, folder: Path, stdin: bytes | None = None) -> bytes:
    """Run FFmpeg quietly in `folder` and return what it wrote to its standard output."""
    return subprocess.run(
        ["ffmpeg", "-v", "error", "-y", *map(str, args)], cwd=folder, input=stdin, capture_output=True, check=True
    ).stdout


def picture(n: int) -> np.ndarray:
    """Frame `n` of the clip as RGB: its shot's noise panned two pixels a frame, its number burned in as bits."""
    shot = sum(n >= cut for cut in CUTS)
    start = (0, *CUTS)[shot]
    rng = np.random.default_rng(shot + 1)
    cells = rng.integers(30, 220, (H // 10 + 8, W // 10 + 8, 3)).astype(np.uint8)
    noise = cells.repeat(10, axis=0).repeat(10, axis=1)
    t = n - start
    frame = np.ascontiguousarray(noise[t % 40 : t % 40 + H, 2 * t : 2 * t + W])
    for bit in range(BITS):
        on = (n >> (BITS - 1 - bit)) & 1
        frame[4 : 4 + BLOCK, 4 + bit * BLOCK : 4 + (bit + 1) * BLOCK] = 235 if on else 16
    return frame


def write(path: str, order: list[int], folder: Path, codec: tuple[str, ...] = ("-c:v", "ffv1", "-level", "3")) -> None:
    """Write the clip's frames in the given order to `path`, tagged as the source is."""
    raw = b"".join(picture(n).tobytes() for n in order)
    ffmpeg("-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", RATE, "-i", "-", "-vf", TO_YUV, *codec,
           path, folder=folder, stdin=raw)


def planes(path: str, folder: Path) -> np.ndarray:
    """Every frame of a file as its 8-bit 4:2:0 planes, one row a frame."""
    raw = ffmpeg("-i", path, "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-", folder=folder)
    return np.frombuffer(raw, np.uint8).reshape(-1, W * H * 3 // 2)


def numbers(path: str, folder: Path) -> list[int]:
    """The frame number burned into each frame of a file."""
    found = []
    for frame in planes(path, folder):
        y = frame[: W * H].reshape(H, W)
        bits = [y[8 : BLOCK, 8 + b * BLOCK : (b + 1) * BLOCK].mean() > 125 for b in range(BITS)]
        found.append(int("".join("1" if bit else "0" for bit in bits), 2))
    return found


def png(path: str, rgba: np.ndarray, folder: Path) -> None:
    """Write an RGBA or gray array as a PNG of its own size."""
    pix = "rgba" if rgba.ndim == 3 else "gray"
    ffmpeg("-f", "rawvideo", "-pix_fmt", pix, "-s", f"{rgba.shape[1]}x{rgba.shape[0]}", "-i", "-", "-frames:v", "1",
           path, folder=folder, stdin=rgba.tobytes())


@pytest.fixture
def clip(tmp_path: Path) -> Path:
    """A project folder holding `src.mkv`, the clip in lossless FFV1."""
    write("src.mkv", list(range(FRAMES)), tmp_path)
    return tmp_path


def shots(said: str) -> list[dict[str, int]]:
    """Each shot's `late by` counts from what `offsets` printed."""
    found = re.findall(r"late by (\{[^}]*\})", said)
    return [{k.strip("' "): int(v) for k, v in (item.split(":") for item in one.strip("{}").split(","))} for one in found]


def test_offsets_reads_no_shift_on_a_re_encode_and_the_same_cuts(clip: Path) -> None:
    write("again.mp4", list(range(FRAMES)), clip, ("-c:v", "libx264", "-crf", "18", "-threads", "1"))
    said = run("offsets", "src.mkv", "again.mp4", folder=clip).stdout
    assert said.splitlines()[0] == f"source {FRAMES} frames, cuts [24, 48]; run {FRAMES} frames, cuts [24, 48]"
    assert shots(said) == [{"0": 24}, {"0": 24}, {"0": 24}]
    assert "from frame" not in said


def test_offsets_reads_a_run_one_frame_late_and_says_from_which_frame_the_shift_changes(clip: Path) -> None:
    repeated = 30
    write("late.mkv", [*range(repeated + 1), *range(repeated, FRAMES)], clip)
    said = run("offsets", "src.mkv", "late.mkv", folder=clip).stdout
    assert shots(said) == [{"0": 24}, {"0": 7, "1": 17}, {"1": 25}]
    assert f"  from frame 24: 0, from frame {repeated + 1}: 1" in said.splitlines()


def test_splice_assembles_shots_of_several_inputs_frame_exact_with_an_offset_and_a_held_frame(clip: Path) -> None:
    write("late.mkv", [0, *range(FRAMES)], clip)
    write("again.mp4", list(range(FRAMES)), clip, ("-c:v", "libx264", "-crf", "18", "-threads", "1"))
    write("short.mkv", list(range(FRAMES - 1)), clip)
    spec = {"width": W, "height": H, "rate": RATE, "tags": TAGS, "shots": [
        {"input": "again.mp4", "first": 0, "last": 23},
        {"input": "src.mkv", "first": 24, "last": 47},
        {"input": "late.mkv", "first": 48, "last": FRAMES - 1, "offset": 1}]}
    (clip / "spec.json").write_text(json.dumps(spec))
    run("splice", "spec.json", "spliced.mkv", folder=clip)
    assert numbers("spliced.mkv", clip) == list(range(FRAMES))
    assert np.array_equal(planes("spliced.mkv", clip)[24:48], planes("src.mkv", clip)[24:48]), "the source's shot is bit-identical"
    held = {**spec, "shots": [{"input": "short.mkv", "first": 0, "last": FRAMES - 1, "hold": True}]}
    (clip / "held.json").write_text(json.dumps(held))
    run("splice", "held.json", "held.mkv", folder=clip)
    assert numbers("held.mkv", clip) == [*range(FRAMES - 1), FRAMES - 2]


def test_splice_refuses_an_input_too_short_without_hold_an_odd_size_and_a_full_range(clip: Path) -> None:
    write("short.mkv", list(range(FRAMES - 1)), clip)
    spec = {"width": W, "height": H, "rate": RATE, "tags": TAGS,
            "shots": [{"input": "short.mkv", "first": 0, "last": FRAMES - 1}]}
    for name, change in (("short", {}), ("odd", {"width": W + 1}), ("full", {"tags": TAGS.replace("range=tv", "range=pc")})):
        (clip / f"{name}.json").write_text(json.dumps({**spec, **change}))
        done = run("splice", f"{name}.json", f"out-{name}.mkv", folder=clip, ok=False)
        assert done.returncode == 1, name
        if name == "short":
            assert "short.mkv is 1 frames short for frames 0-71: the output is not whole" in done.stderr
        else:
            assert "carries 8-bit 4:2:0 limited-range frames of even size" in done.stderr
            assert str(SCRIPTS / "splice.py") in done.stderr, "the refusal names the source to copy"


def test_composite_keeps_the_original_exact_where_the_alpha_is_0_and_muxes_the_sound(clip: Path) -> None:
    pytest.importorskip("cv2", reason="composite.py reads its alpha with OpenCV")
    write("other.mkv", [*range(CUTS[0], FRAMES), *range(CUTS[0])], clip)
    ffmpeg("-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=3", "-c:a", "pcm_s16le", "tone.wav",
           folder=clip)
    mask = np.zeros((H, W), np.uint8)
    mask[60:120, 100:220] = 255
    mask[56:60, 100:220] = 128
    png("mask.png", mask, clip)
    run("composite", "src.mkv", "other.mkv", "mask.png", RATE, TAGS, "tone.wav", "comp.mkv", folder=clip)
    comp, orig, other = planes("comp.mkv", clip), planes("src.mkv", clip), planes("other.mkv", clip)
    alpha = mask.astype(np.float32).reshape(H // 2, 2, W // 2, 2).mean(axis=(1, 3))
    zero = np.concatenate([(mask == 0).ravel(), (alpha == 0).ravel(), (alpha == 0).ravel()])
    assert np.array_equal(comp[:, zero], orig[:, zero])
    inside = np.zeros(W * H * 3 // 2, bool)
    inside[: W * H] = (mask == 255).ravel()
    assert np.array_equal(comp[:, inside], other[:, inside])
    streams = ffmpeg_probe("comp.mkv", clip)
    assert streams == ["video", "audio"]


def ffmpeg_probe(path: str, folder: Path) -> list[str]:
    """The kinds of a file's streams, in order."""
    done = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0", path],
                          cwd=folder, capture_output=True, text=True, check=True)
    return done.stdout.split()


def test_composite_fades_a_card_in_over_the_stated_frames_from_its_start(clip: Path) -> None:
    pytest.importorskip("cv2", reason="composite.py reads its alpha with OpenCV")
    card = np.zeros((H, W, 4), np.uint8)
    card[60:120, 80:240] = (250, 250, 250, 255)
    png("card.png", card, clip)
    run("composite", "src.mkv", "card.png", "card.png", RATE, TAGS, "-", "faded.mkv", 10, 4, folder=clip)
    faded, orig = planes("faded.mkv", clip), planes("src.mkv", clip)
    region = np.zeros(W * H * 3 // 2, bool)
    region[: W * H] = (card[..., 3] == 255).ravel()
    full = faded[20, region].astype(float)
    opacity = []
    for n in range(8, 16):
        moved, room = faded[n, region] - orig[n, region].astype(float), full - orig[n, region]
        opacity.append(float((moved * room).sum() / (room * room).sum()))
    assert np.allclose(opacity, [0.0, 0.0, 0.25, 0.5, 0.75, 1.0, 1.0, 1.0], atol=0.02), opacity
    outside = np.ones(W * H * 3 // 2, bool)
    outside[: W * H] = ~(card[..., 3] > 0).ravel()
    outside[W * H :] = False
    assert np.array_equal(faded[:, outside], orig[:, outside]), "nothing outside the card changed"


def test_composite_turns_a_picture_to_yuv_by_the_footages_matrix_and_writes_picture_alone_for_sound_dash(
    clip: Path,
) -> None:
    pytest.importorskip("cv2", reason="composite.py reads its alpha with OpenCV")
    colors = [(230, 30, 40), (20, 200, 60), (30, 60, 220), (250, 210, 20), (128, 128, 128)]
    logo = np.zeros((H, W, 4), np.uint8)
    for i, color in enumerate(colors):
        logo[40:120, 8 + i * 62 : 8 + i * 62 + 56] = (*color, 255)
    png("logo.png", logo, clip)
    write("six.mkv", list(range(6)), clip)
    run("composite", "six.mkv", "logo.png", "logo.png", RATE, TAGS, "-", "logo.mkv", folder=clip)
    assert ffmpeg_probe("logo.mkv", clip) == ["video"] and len(planes("logo.mkv", clip)) == 6
    back = "scale=in_color_matrix=bt709:in_range=tv:flags=bicubic+accurate_rnd+full_chroma_int"
    rgb = np.frombuffer(ffmpeg("-i", "logo.mkv", "-frames:v", "1", "-vf", back, "-f", "rawvideo", "-pix_fmt", "rgb24",
                               "-", folder=clip), np.uint8).reshape(H, W, 3)
    for i, color in enumerate(colors):
        got = rgb[60:100, 8 + i * 62 + 14 : 8 + i * 62 + 42].reshape(-1, 3).mean(axis=0)
        assert np.abs(got - np.array(color)).max() <= 1.0, (color, got)


def test_composite_refuses_an_odd_size_and_a_full_range(clip: Path) -> None:
    pytest.importorskip("cv2", reason="composite.py reads its alpha with OpenCV")
    png("odd.png", np.zeros((H + 1, W + 1), np.uint8), clip)
    png("mask.png", np.zeros((H, W), np.uint8), clip)
    for alpha, tags in (("odd.png", TAGS), ("mask.png", TAGS.replace("range=tv", "range=pc"))):
        done = run("composite", "src.mkv", "src.mkv", alpha, RATE, tags, "-", "no.mkv", folder=clip, ok=False)
        assert done.returncode == 1 and "carries 8-bit 4:2:0 limited-range frames of even size" in done.stderr
        assert not (clip / "no.mkv").exists()


def test_same_reports_identical_frames_psnr_and_a_y_shift(clip: Path) -> None:
    said = run("same", "src.mkv", "src.mkv", folder=clip).stdout.strip()
    assert said == f"frames {FRAMES} and {FRAMES}, identical {FRAMES}, mean |diff| 0.000, Y shift +0.000, PSNR inf dB"
    ffmpeg("-i", "src.mkv", "-vf", "lutyuv=y=val+2", "-c:v", "ffv1", "-level", "3", "bright.mkv", folder=clip)
    said = run("same", "src.mkv", "bright.mkv", folder=clip).stdout
    found = re.search(r"identical (\d+), mean \|diff\| ([0-9.]+), Y shift ([+-][0-9.]+), PSNR ([0-9.]+) dB", said)
    assert found is not None, said
    assert found[1] == "0" and 1.9 < float(found[3]) <= 2.0 and float(found[4]) > 40


def test_same_fails_on_different_lengths_and_refuses_ten_bits_and_a_full_range(clip: Path) -> None:
    ffmpeg("-i", "src.mkv", "-frames:v", "24", "-c:v", "ffv1", "-level", "3", "short.mkv", folder=clip)
    done = run("same", "src.mkv", "short.mkv", folder=clip, ok=False)
    assert done.returncode == 1 and done.stdout.startswith(f"frames {FRAMES} and 24, identical 24")
    assert "the two differ in length" in done.stderr
    ffmpeg("-i", "src.mkv", "-frames:v", "4", "-pix_fmt", "yuv420p10le", "-c:v", "ffv1", "-level", "3", "ten.mkv",
           folder=clip)
    ffmpeg("-i", "src.mkv", "-frames:v", "4", "-vf", "scale=out_range=full", "-color_range", "pc", "-pix_fmt",
           "yuvj420p", "-c:v", "libx264", "-crf", "10", "full.mp4", folder=clip)
    for path in ("ten.mkv", "full.mp4"):
        done = run("same", path, path, folder=clip, ok=False)
        assert done.returncode == 1 and not done.stdout, path
        assert "reads 8-bit 4:2:0 limited range of even size" in done.stderr and str(SCRIPTS / "same.py") in done.stderr


def test_every_command_refuses_a_file_that_is_not_there_and_names_the_folder_it_looked_in(clip: Path) -> None:
    pytest.importorskip("cv2", reason="composite.py reads its alpha with OpenCV")
    png("mask.png", np.zeros((H, W), np.uint8), clip)
    spec = {"width": W, "height": H, "rate": RATE, "tags": TAGS, "shots": [{"input": "missing.mkv", "first": 0, "last": 3}]}
    (clip / "spec.json").write_text(json.dumps(spec))
    for name, *args in (
        ("offsets", "missing.mkv", "src.mkv"),
        ("offsets", "src.mkv", "missing.mkv"),
        ("same", "src.mkv", "missing.mkv"),
        ("lag", "missing.mkv", "src.mkv"),
        ("splice", "missing.json", "no.mkv"),
        ("splice", "spec.json", "no.mkv"),
        ("composite", "src.mkv", "missing.mkv", "mask.png", RATE, TAGS, "-", "no.mkv"),
        ("composite", "src.mkv", "src.mkv", "mask.png", RATE, TAGS, "missing.wav", "no.mkv"),
    ):
        done = run(name, *args, folder=clip, ok=False)
        assert done.returncode != 0 and not done.stdout, (name, args)
        assert re.search(rf"no file missing\.\w+ in {re.escape(str(clip.resolve()))}, the folder", done.stderr), done.stderr
    done = run("composite", "src.mkv", "src.mkv", "missing.png", RATE, TAGS, "-", "no.mkv", folder=clip, ok=False)
    assert done.returncode == 1 and "no picture to read as alpha at missing.png" in done.stderr
    assert not (clip / "no.mkv").exists()


@pytest.fixture
def sound(tmp_path: Path) -> Path:
    """A project folder holding `sound.wav`, 4 s of low-passed noise at 48 kHz, `again.m4a` its AAC encode, and
    `late.wav` a copy 37 samples late."""
    rng = np.random.default_rng(3)
    noise = np.convolve(rng.standard_normal(SOUND_RATE * 4), np.ones(24) / 24, mode="same").astype(np.float32) * 2
    late = np.concatenate([np.zeros(37, np.float32), noise[:-37]])
    for name, samples in (("sound.wav", noise), ("late.wav", late)):
        ffmpeg("-f", "f32le", "-ar", SOUND_RATE, "-ac", 1, "-i", "-", "-c:a", "pcm_f32le", name, folder=tmp_path,
               stdin=samples.tobytes())
    ffmpeg("-i", "sound.wav", "-c:a", "aac", "-b:a", "256k", "again.m4a", folder=tmp_path)
    return tmp_path


def lags(said: str) -> list[int]:
    """The lag of every stretch `lag` printed."""
    return [int(v) for v in re.findall(r"late by ([+-]\d+) samples", said)]


def test_lag_reads_no_lag_on_a_re_encode_and_the_sample_count_of_a_late_copy(sound: Path) -> None:
    said = run("lag", "sound.wav", "again.m4a", folder=sound).stdout
    assert said.startswith(f"{SOUND_RATE * 4} source samples") and lags(said) == [0, 0, 0]
    assert all(float(r) > 0.99 for r in re.findall(r"r ([0-9.-]+)", said))
    assert lags(run("lag", "sound.wav", "late.wav", folder=sound).stdout) == [37, 37, 37]


def test_lag_marks_a_lag_at_the_edge_of_a_search_too_narrow_for_it(sound: Path) -> None:
    said = run("lag", "sound.wav", "late.wav", 1, 16, folder=sound).stdout
    assert 37 not in lags(said)
    assert "late by +16 samples" in said and "AT THE EDGE OF THE SEARCH" in said
