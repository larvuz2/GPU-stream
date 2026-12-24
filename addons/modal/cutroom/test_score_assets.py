# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The score's instruments: the lock their recordings are pinned in, the step that installs them, and their converter.

The step (`score-assets.sh`) runs here as the image runs it, offline:
`DESTDIR` puts every path it writes under a temporary folder, and a stand-in
on PATH answers for curl, handing each address of the list it is given the
file a test wrote for it. The converter is tried on tones made here, whose
pitch and loudness are known. The real downloads and what is made of them are
the image build's to prove, in its `verify` step.
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy", reason="the converter is written in NumPy")
AudioFile = pytest.importorskip("pedalboard.io", reason="the converter reads and writes sound with Pedalboard").AudioFile

from scorekit import convert, recordings  # noqa: E402

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "score-assets.sh"
LOCK = (HERE / "instruments.lock").read_text()
RATE = 48000

# curl's stand-in: notes each address of the list it was given and copies the file a test wrote for it
CURL = f"""#!{sys.executable}
import os, re, shutil, sys
from pathlib import Path

listed = Path(sys.argv[sys.argv.index("--config") + 1]).read_text()
for url, output in re.findall(r'url = "(.+)"\\noutput = "(.+)"', listed):
    with open(os.environ["FETCHED"], "a") as fetched:
        print(url, file=fetched)
    Path(output).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(Path(os.environ["FIXTURES"]) / re.sub(r"[^A-Za-z0-9._-]", "_", url), output)
"""

# The converter's stand-in: writes the names of the files it was given, and proves a folder that has them
CONVERTER = """import sys
from pathlib import Path

if sys.argv[1] == "build":
    raw, out = Path(sys.argv[2]), Path(sys.argv[3])
    out.mkdir(parents=True)
    (out / "index.json").write_text("\\n".join(sorted(path.relative_to(raw).as_posix() for path in raw.rglob("*") if path.is_file())))
elif not (Path(sys.argv[2]) / "index.json").is_file():
    sys.exit("no instruments")
"""


@pytest.fixture
def image(tmp_path: Path) -> Image:
    return Image(tmp_path)


class Image:
    """A folder the step installs into as if it were the image, with the stand-ins and the files they hand out."""

    def __init__(self, folder: Path) -> None:
        self.home = folder / "root" / "opt" / "cutroom"
        self.fixtures, self.fetched, self.temporary = folder / "fixtures", folder / "fetched.txt", folder / "tmp"
        self.packages, self.lock = folder / "packages", folder / "instruments.lock"
        stand_ins = folder / "bin"
        for path in (self.fixtures, self.temporary, stand_ins, self.home / "venv" / "bin", self.packages / "scorekit"):
            path.mkdir(parents=True)
        (self.packages / "scorekit" / "__init__.py").touch()
        (self.packages / "scorekit" / "convert.py").write_text(CONVERTER)
        for path, text in ((stand_ins / "curl", CURL), (self.home / "venv" / "bin" / "python3", f'#!/bin/sh\nexec "{sys.executable}" "$@"\n')):
            path.write_text(text)
            path.chmod(0o755)
        self.env = {**os.environ, "DESTDIR": str(folder / "root"), "FIXTURES": str(self.fixtures), "FETCHED": str(self.fetched),
                    "TMPDIR": str(self.temporary), "PATH": f"{stand_ins}{os.pathsep}{os.environ['PATH']}"}  # fmt: skip

    def serve(self, url: str, data: bytes) -> str:
        """Hands out `data` for `url`, and answers with its SHA-256."""
        (self.fixtures / re.sub(r"[^A-Za-z0-9._-]", "_", url)).write_bytes(data)
        return hashlib.sha256(data).hexdigest()

    def run(self, *arguments: object) -> subprocess.CompletedProcess[str]:
        return subprocess.run(["sh", str(SCRIPT), *map(str, arguments)], env=self.env, capture_output=True, text=True, timeout=60)


# The lock


def test_every_recording_is_pinned_at_a_commit_and_by_its_sha256_and_every_source_has_its_license() -> None:
    rows = [line for line in LOCK.splitlines() if line and not line.startswith("#")]
    sources = dict(row.split(" ")[1:] for row in rows if row.startswith("source "))
    assert all(re.search(r"^https://raw\.githubusercontent\.com/[^/]+/[^/]+/[0-9a-f]{40}(/|$)", base) for base in sources.values())
    pins = [row for row in rows if not row.startswith("source ")]
    assert all(re.fullmatch(r"[0-9a-f]{64}  [a-z0-9]+/[^\"\\]+", pin) for pin in pins)
    files = [pin.split("  ", 1)[1] for pin in pins]
    assert len(set(files)) == len(files) and {file.split("/")[0] for file in files} == set(sources) == set(recordings.SOURCES)
    assert {f"{name}/{file}" for name, source in recordings.SOURCES.items() for file in source.license_files} <= set(files)


def test_every_source_may_be_sold_in_music_and_passed_on_and_one_that_asks_for_a_credit_has_its_words() -> None:
    for source in recordings.SOURCES.values():
        assert source.license in {"CC0-1.0", "CC-BY-3.0", "CC-BY-4.0", "MIT"}, source.title
        assert source.credit or not source.required, source.title
        assert source.required or source.music or not source.license.startswith("CC-BY"), source.title


# The step


def test_the_step_checks_the_recordings_hands_them_to_the_converter_and_keeps_none(image: Image) -> None:
    base = "https://raw.githubusercontent.com/a/piano/abc"
    sums = [image.serve(f"{base}/Soft%20Takes/A%231.wav", b"a note"), image.serve(f"{base}/LICENSE", b"CC0")]
    image.lock.write_text(f"# a comment\n\nsource piano {base}\n\n{sums[0]}  piano/Soft Takes/A#1.wav\n{sums[1]}  piano/LICENSE\n")
    done = image.run("instruments", image.lock, image.packages)
    assert done.returncode == 0, done.stderr
    assert image.fetched.read_text().split() == [f"{base}/Soft%20Takes/A%231.wav", f"{base}/LICENSE"], "a path is escaped in its address"
    assert (image.home / "instruments" / "index.json").read_text() == "piano/LICENSE\npiano/Soft Takes/A#1.wav"
    assert not list(image.temporary.iterdir()), "nothing that was downloaded is left"
    said = (image.home / "provenance.txt").read_text()
    assert f"2 files of {base}" in said and hashlib.sha256(image.lock.read_bytes()).hexdigest() in said
    assert image.run("verify", image.packages).returncode == 0


def test_a_recording_whose_bytes_differ_from_its_pin_fails_the_step_before_it_is_opened(image: Image) -> None:
    base = "https://raw.githubusercontent.com/a/piano/abc"
    image.serve(f"{base}/A1.wav", b"something else")
    image.lock.write_text(f"source piano {base}\n{hashlib.sha256(b'a note').hexdigest()}  piano/A1.wav\n")
    done = image.run("instruments", image.lock, image.packages)
    assert done.returncode != 0 and "does not have the checksum" in done.stderr
    assert not (image.home / "instruments").exists() and image.run("verify", image.packages).returncode != 0


def test_the_layer_carries_every_module_the_converter_imports_and_no_other() -> None:
    tree = ast.parse((HERE.parent / "sandbox.py").read_text())
    carried = next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign) and node.targets[0].id == "SCORE_CONVERTER")
    needed, looked_at = {"__init__", "convert"}, set()
    while name := next(iter(needed - looked_at), None):
        looked_at.add(name)
        for node in ast.walk(ast.parse((HERE / "scripts" / "scorekit" / f"{name}.py").read_text())):
            if isinstance(node, ast.ImportFrom) and node.level:
                needed |= {node.module} if node.module else {alias.name for alias in node.names}
    assert {f"{name}.py" for name in needed} == set(carried)


# The converter


def recording(path: Path, sound: np.ndarray) -> Path:
    """Writes a sound as a recording is: a moment of near silence, then the note, with a faint hiss under it."""
    hiss = np.random.default_rng(3).standard_normal(len(sound) + RATE // 2) * 1e-5
    hiss[RATE // 2 :] += sound
    with AudioFile(str(path), "w", RATE, 1, bit_depth=24) as file:
        file.write(hiss.astype(np.float32)[None])
    return path


def converted(folder: Path, sound: np.ndarray, **known: object) -> tuple[dict[str, object], np.ndarray]:
    """What the converter makes of a recording: its zone, and the sound it stored."""
    made = convert.converted(convert.Job(recording(folder / "take.wav", sound), Path("made.flac"), folder, **known))
    return made, convert.read(folder / "made.flac")[0]


@pytest.mark.parametrize("cents", [-37, 0, 24])
def test_a_struck_note_is_trimmed_to_its_start_and_tuned_by_what_it_sounds(tmp_path: Path, cents: int) -> None:
    time = np.arange(4 * RATE) / RATE
    hertz = 220 * 2 ** (cents / 1200)
    note = sum(0.3 / n * np.sin(2 * np.pi * n * hertz * time) * np.exp(-time * n) for n in range(1, 6))
    zone, sound = converted(tmp_path, note, key=57)
    assert zone["pitch"] == pytest.approx(57 + cents / 100, abs=0.02)
    assert zone["onset"] < 0.01 * RATE and np.abs(sound[0, : RATE // 50]).max() > 0.2, "the half second before the note is gone"


def test_a_held_note_goes_round_its_loop_with_no_jump_in_wave_or_level(tmp_path: Path) -> None:
    time = np.arange(6 * RATE) / RATE
    rise = np.minimum(1, time / 0.2) * np.minimum(1, (6 - time) / 0.3)
    note = sum(0.2 / n * np.sin(2 * np.pi * n * 220 * time) for n in range(1, 5)) * rise
    zone, sound = converted(tmp_path, note, key=57, held=True)
    start, end = zone["loop"]
    assert end - start > RATE
    around = np.concatenate([sound[0, end - RATE // 5 : end], sound[0, start : start + RATE // 5]])
    steps = np.abs(np.diff(around))
    assert steps[RATE // 5 - 1] <= np.abs(np.diff(sound[0, start:end])).max() * 1.05
    before, after = around[: RATE // 5], around[RATE // 5 :]
    assert 20 * np.log10(after.std() / before.std()) == pytest.approx(0, abs=0.2)


def test_verify_names_an_instrument_whose_recording_is_missing_or_silent(tmp_path: Path) -> None:
    note = np.sin(np.arange(RATE) / 20) * 0.3
    recording(tmp_path / "one.flac", note)
    (tmp_path / "licenses" / "free").mkdir(parents=True)
    (tmp_path / "licenses" / "free" / "LICENSE").write_text("CC0")
    (tmp_path / "tone.json").write_text(json.dumps({"zones": [{"file": "one.flac"}, {"file": "two.flac"}], "keys": {}}))
    source = {"title": "Free", "author": "Ada", "license": "CC0-1.0", "page": "https://example.com"}
    (tmp_path / "index.json").write_text(json.dumps({"sources": {"free": source}, "instruments": {"tone": {"file": "tone.json", "source": "free"}}}))
    with pytest.raises(SystemExit, match=r"two\.flac"):
        convert.verify(tmp_path)
    recording(tmp_path / "two.flac", note * 0)
    with pytest.raises(SystemExit, match=r"two\.flac"):
        convert.verify(tmp_path)
    recording(tmp_path / "two.flac", note)
    convert.verify(tmp_path)
