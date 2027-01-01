# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What the tests of this folder share with the browser's kit: its recipes rendered here, and its TypeScript run by Node.

A recipe of `moody/web/src/soundmap/fixtures/recipes.json` is a small piece of
sound written as data; `render` makes it the way `fixtures/recipe.ts` says,
sample for sample. `in_node` runs a few lines against the kit's modules as
they stand in the tree, Node stripping their types; `built` is the kit as the
image has it, and `chrome` a page to open it in.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import numpy as np
import pytest

KIT = Path(__file__).resolve().parents[3] / "moody" / "web" / "src" / "soundmap"
LENGTHS = {"click": 0.02, "kick": 1, "snare": 0.6, "hat": 0.25}
# The bundler that builds the kit finds `./control` as `control.ts` and takes a JSON file as a module; Node is told to
RESOLVER = """
import { registerHooks } from 'node:module';
import { existsSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
registerHooks({
  resolve(name, context, next) {
    if (name.startsWith('.') && context.parentURL) {
      const url = new URL(name + '.ts', context.parentURL);
      if (existsSync(url)) return { url: url.href, shortCircuit: true };
    }
    return next(name, context);
  },
  load(url, context, next) {
    if (!url.endsWith('.json')) return next(url, context);
    return { format: 'module', source: 'export default ' + readFileSync(fileURLToPath(url), 'utf8'), shortCircuit: true };
  },
});
"""


def recipes() -> dict[str, Any]:
    """Every recipe by its name."""
    return json.loads((KIT / "fixtures" / "recipes.json").read_text(encoding="utf-8"))


def _noise(seed: int, count: int) -> np.ndarray:
    out, state = np.empty(count), seed
    for index in range(count):
        state = (state * 1664525 + 1013904223) % 2**32
        out[index] = state / 2**31 - 1
    return out


def _voice(voice: dict[str, Any], count: int, rate: int) -> np.ndarray:
    """One sounding of a voice, before its gain."""
    t = np.arange(count) / rate
    kind, turn = voice["kind"], 2 * np.pi
    length, rise = count / rate if "length" not in voice else voice["length"], voice.get("rise", 0)
    swell = np.minimum(np.minimum(1, t / rise), (length - t) / rise) if rise else 1
    noise = _noise(voice.get("seed", 1), count) if kind in ("snare", "hat", "noise") else np.zeros(count)
    if kind == "click":
        return np.cos(turn * 2000 * t) * np.exp(-t / 0.002)
    if kind == "kick":
        return np.sin(turn * (45 * t + 3.6 * (1 - np.exp(-t / 0.03)))) * np.exp(-t / 0.12)
    if kind == "snare":
        return 0.5 * np.sin(turn * 190 * t) * np.exp(-t / 0.06) + 0.5 * noise * np.exp(-t / 0.08)
    if kind == "hat":
        return 0.5 * np.diff(noise, prepend=0.0) * np.exp(-t / 0.03)
    return (np.sin(turn * voice.get("hz", 440) * t) if kind == "tone" else noise) * swell


def render(recipe: dict[str, Any]) -> tuple[np.ndarray, int]:
    """A recipe's two channels and their rate."""
    rate = recipe.get("rate", 48000)
    out = np.zeros((2, int(recipe["seconds"] * rate + 0.5)))
    for voice in recipe["voices"]:
        at = voice.get("at") or []
        if "every" in voice:
            count = int(np.ceil((voice["until"] - voice["from"]) / voice["every"]))
            at = [voice["from"] + index * voice["every"] for index in range(count)]
        made = voice.get("gain", 1) * _voice(voice, int(voice.get("length", LENGTHS.get(voice["kind"], 1)) * rate + 0.5), rate)
        for second in at:
            start = int(second * rate + 0.5)
            for channel, pan in enumerate(voice.get("pan", (1, 1))):
                piece = out[channel, start : start + len(made)]
                piece += made[: len(piece)] * pan
    return out, rate


def in_node(code: str, given: Any = None) -> Any:
    """What `code` prints as JSON; it may use `KIT`, the address of the kit's folder, and `given`."""
    node = shutil.which("node")
    assert node, "needs Node"
    text = f"{RESOLVER}\nconst KIT = {json.dumps(KIT.as_uri())};\nconst given = JSON.parse(readFileSync(0, 'utf8'));\n{code}"
    command = [node, "--experimental-strip-types", "--no-warnings", "--input-type=module", "--eval", text]
    done = subprocess.run(command, input=json.dumps(given), capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stderr[-2000:]
    return json.loads(done.stdout)


def built(folder: Path) -> Path:
    """The kit built for a page, as the image has it, in a folder; the test skipped where the web's packages are not installed."""
    web = KIT.parents[1]
    if shutil.which("node") is None or not (web / "node_modules" / "rolldown").is_dir():
        pytest.skip("needs Node and the web's packages")
    done = subprocess.run(["node", "--experimental-strip-types", str(web / "scripts" / "soundmap.ts"), str(folder)], capture_output=True, text=True, check=False)
    assert done.returncode == 0, done.stderr
    return folder


@contextmanager
def chrome(**options: Any) -> Iterator[Any]:
    """A page of a headless Chrome; the test skipped where there is none."""
    found = next((path for name in ("google-chrome", "chromium", "chrome") if (path := shutil.which(name))), None)
    if found is None or importlib.util.find_spec("playwright") is None:
        pytest.skip("needs Chrome and Playwright")
    from playwright.sync_api import sync_playwright

    with sync_playwright() as player:
        browser = player.chromium.launch(executable_path=found, args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-sandbox"])
        yield browser.new_page(**options)
        browser.close()
