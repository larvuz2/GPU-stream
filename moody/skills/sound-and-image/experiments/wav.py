#!/usr/bin/env python3
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""wav.py PAGE.html OUT.wav [KNOB=VALUE ...]: the sound an experiment makes, as a file beside its film.

The page is opened with its knobs as named, as `?KNOB=VALUE` would open it, and asked for its sound by `window.wav()`: one
loop at 48 kHz in 16 bits, the same samples the page plays. The page has to hold the kit, as `moody-sound inline` leaves it.
"""

from __future__ import annotations

import base64
import os
import sys
from pathlib import Path
from urllib.parse import urlencode

from playwright.sync_api import sync_playwright


def main(page: str, out: str, *knobs: str) -> None:
    """Save the page's sound, and say how long it is."""
    query = urlencode(dict(knob.split("=", 1) for knob in knobs))
    with sync_playwright() as play:
        chrome = play.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/hyperframes/chrome/chrome"), args=["--enable-unsafe-swiftshader"])
        view = chrome.new_page()
        view.goto(f"{Path(page).resolve().as_uri()}?{query}")
        view.wait_for_function("window.wav")
        sound = base64.b64decode(view.evaluate("window.wav()").split(",", 1)[1])
        chrome.close()
    Path(out).write_bytes(sound)
    print(f"{out}  {(len(sound) - 44) / 4 / 48000:.2f} s, stereo, 48 kHz, 16 bits")


if __name__ == "__main__":
    if len(sys.argv) < 3 or any("=" not in knob for knob in sys.argv[3:]):
        sys.exit(__doc__.splitlines()[0])
    main(*sys.argv[1:])
