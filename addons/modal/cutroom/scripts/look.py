#!/usr/bin/env python3
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""See a web page as the person will, on a laptop and on a phone, in one picture.

    cutroom look PAGE.html [--media score=exports/score.mp3 ...] [--click SELECTOR ...] [--after 2] [--out page.png]
    cutroom look http://127.0.0.1:8000/ --click "#start"

The page is opened in the workspace's Chrome at 1366 by 768, with a mouse, and
at 390 by 844, with a finger, both at once. Each is photographed `--after`
seconds from its opening, and once more after each `--click` (a CSS selector,
or a place in the page as `0.5,0.4` of its width and height, for something
drawn on a canvas), so an open menu or a started game is seen too. The
pictures are laid side by side in `--out`, the laptop's first: look at it with
`preview` before the person is shown the page.

A FILE, which may carry a query for the page to read (`PAGE.html?tune=1`), is
opened as the studio opens a published page, in a sandboxed frame with no
origin and no network (`listen`, whose `--media` this takes too), so what is
refused there is refused here. The answer names what a picture may not show: the page's errors, what it asked for and was refused, a page that is one
flat color, one that is wider than the phone, and text or a button that runs
off the phone's side. It ends with status 1 where the page has an error, is
blank, or could not be pressed.

Chrome draws WebGL here on the processor, so a page's speed on a real computer
is not what is seen; its frames in a second are reported only to compare one
version with the next.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from common import is_url
from listen import BUTTONS, chrome, named, page_media, page_python, parse_media, queried, served

# The screens a page is seen on: the name, the width and height, and whether it is touched
SCREENS = (("laptop", 1366, 768, False), ("phone", 390, 844, True))
# The space between two pictures of the sheet, and the height they share, in pixels
GAP, TALL = 16, 844
# A picture none of whose colors differs from another by more than this is a blank page
FLAT = 8
# What runs off the side of the screen: the page's own width, and the text and controls of it that are cut there
OFF_SIDE = """() => {
  const wide = innerWidth, page = document.scrollingElement || document.documentElement, cut = [];
  for (const one of document.querySelectorAll('h1,h2,h3,p,a,button,input,label,li,[role=button]')) {
    const box = one.getBoundingClientRect(), style = getComputedStyle(one);
    if (!box.width || !box.height || style.visibility === 'hidden' || +style.opacity === 0) continue;
    if (box.bottom < 0 || box.top > innerHeight || box.left >= wide || box.right <= 0) continue;
    if (box.right > wide + 2 || box.left < -2) cut.push(one.tagName.toLowerCase() + (one.id ? '#' + one.id : '') + ' "' + (one.innerText || one.value || '').trim().slice(0, 30) + '"');
  }
  return { wider: page.scrollWidth - wide, cut: cut.slice(0, 5) };
}"""
# How many times a page that draws has drawn in a second
FRAMES = """() => new Promise((done) => {
  let count = 0; const began = performance.now();
  const next = () => { count += 1; const spent = performance.now() - began; spent < 1000 ? requestAnimationFrame(next) : done(count * 1000 / spent); };
  requestAnimationFrame(next);
})"""


def photograph(spec: dict[str, Any]) -> None:
    """Open the page on every screen, press what `spec` names, and leave the pictures and `seen.json` in its folder.

    Run by the Python that has Playwright (`listen.page_python`), in a
    process of its own. The two screens are pages of one Chrome, opened
    together so that their waits are one.
    """
    from playwright.sync_api import Error, sync_playwright

    folder = Path(spec["folder"])
    seen: dict[str, Any] = {"errors": [], "refused": [], "screens": []}

    def heard(said: Any) -> None:
        if said.type == "error":
            seen["errors"].append(said.text)

    server, root, _ = served(spec["page"], spec["media"])
    with sync_playwright() as p:
        browser = chrome(p, lambda *_: None)
        opened = []
        for name, width, height, touch in SCREENS:
            # A published page is a frame as wide as the phone; only a site says by itself how wide it is laid out there
            context = browser.new_context(viewport={"width": width, "height": height}, has_touch=touch, is_mobile=touch and not spec["page"])
            page = context.new_page()
            page.on("console", heard)
            page.on("pageerror", lambda error: seen["errors"].append(str(error)))
            page.on("requestfailed", lambda request: seen["refused"].append(f"{request.url} ({request.failure})"))
            screen = {"name": name, "pictures": [], "wider": 0, "cut": [], "frames": None, "unpressed": None}
            seen["screens"].append(screen)
            opened.append((page, screen, touch))
            try:
                page.goto(f"{root}/" if spec["page"] else spec["url"], wait_until="load", timeout=30000)
            except Error as error:
                seen["errors"].append(str(error).strip().splitlines()[0])
        for step, press in enumerate([None, *spec["click"]]):
            for page, screen, touch in opened:
                target = page.main_frame.child_frames[0] if spec["page"] and page.main_frame.child_frames else page.main_frame
                if press is None:
                    continue
                try:
                    if place := re.fullmatch(r"([01]?\.\d+|[01]),([01]?\.\d+|[01])", press.replace(" ", "")):
                        size = page.viewport_size
                        at = (float(place[1]) * size["width"], float(place[2]) * size["height"])
                        page.touchscreen.tap(*at) if touch else page.mouse.click(*at)
                    elif touch:
                        target.locator(press).first.tap(timeout=8000)
                    else:
                        target.locator(press).first.click(timeout=8000)
                except Error as error:
                    there = ", ".join(target.evaluate(BUTTONS)) or "nothing to press"
                    screen["unpressed"] = f"{press}: {str(error).strip().splitlines()[0]} The page has: {there}."
            opened[0][0].wait_for_timeout(1000 * spec["after"])
            for page, screen, _ in opened:
                target = page.main_frame.child_frames[0] if spec["page"] and page.main_frame.child_frames else page.main_frame
                path = folder / f"{screen['name']}-{step}.png"
                try:
                    page.screenshot(path=str(path), timeout=60000)
                    screen["pictures"].append(path.name)
                    screen.update(target.evaluate(OFF_SIDE))
                    if step == 0:
                        screen["frames"] = round(target.evaluate(FRAMES))
                except Error as error:
                    seen["errors"].append(str(error).strip().splitlines()[0])
        browser.close()
    server.shutdown()
    (folder / "seen.json").write_text(json.dumps(seen), encoding="utf-8")


def flat(path: Path) -> bool:
    """Whether a picture is one color from side to side."""
    from PIL import Image

    with Image.open(path) as picture:
        return all(high - low <= FLAT for low, high in picture.convert("RGB").getextrema())


def sheet(pictures: list[Path], out: Path) -> None:
    """Lay the pictures side by side at one height."""
    from PIL import Image

    shown = []
    for path in pictures:
        with Image.open(path) as picture:
            shown.append(picture.convert("RGB").resize((round(picture.width * TALL / picture.height), TALL)) if picture.height != TALL else picture.convert("RGB"))
    whole = Image.new("RGB", (sum(one.width for one in shown) + GAP * (len(shown) + 1), TALL + 2 * GAP), (120, 120, 120))
    at = GAP
    for one in shown:
        whole.paste(one, (at, GAP))
        at += one.width + GAP
    out.parent.mkdir(parents=True, exist_ok=True)
    whole.save(out)


def look(args: argparse.Namespace) -> tuple[list[str], bool]:
    """Photograph the page, write the sheet, and give what to read and whether the page is fit to show."""
    url = args.page if is_url(args.page) else None
    media = {} if url else page_media(args.page, args.media)
    with TemporaryDirectory(prefix="cutroom-look-") as made:
        folder = Path(made)
        spec = {"folder": made, "page": None if url else str(Path(args.page).resolve()), "url": url, "media": media,
                "click": args.click, "after": args.after}
        try:
            done = subprocess.run([page_python(), str(Path(__file__).resolve()), "--photograph", json.dumps(spec)], capture_output=True,
                                  text=True, errors="replace", check=False, timeout=150 + args.after * 3)
        except subprocess.TimeoutExpired:
            sys.exit("ERROR: the page could not be looked at: it held Chrome up for over two minutes.")
        if done.returncode or not (folder / "seen.json").is_file():
            sys.exit(f"cutroom look: the page could not be opened: {(done.stderr.strip().splitlines() or ['Chrome said nothing'])[-1]}")
        seen = json.loads((folder / "seen.json").read_text(encoding="utf-8"))
        pictures = [folder / name for screen in seen["screens"] for name in screen["pictures"]]
        if not pictures:
            sys.exit("cutroom look: the page could not be photographed: " + " ".join(seen["errors"][:3]))
        out = Path(args.out) if args.out else Path("page-look.png" if url else f"{Path(queried(args.page)[0]).stem}-look.png")
        sheet(pictures, out)
        blank = [screen["name"] for screen in seen["screens"] if screen["pictures"] and flat(folder / screen["pictures"][-1])]
    wrong = [f"ERROR: {named(one)}" for one in dict.fromkeys(seen["errors"])][:8]
    wrong += [f"ERROR: could not press {named(one)}" for one in dict.fromkeys(screen["unpressed"] for screen in seen["screens"]) if one]
    if blank:
        wrong.append(f"ERROR: the page is one flat color on the {' and the '.join(blank)}.")
    noted = [f"WARNING: refused, so it did not load: {named(one)}" for one in dict.fromkeys(seen["refused"])][:5]
    phone = next(screen for screen in seen["screens"] if screen["name"] == "phone")
    if phone["wider"] > 2:
        noted.append(f"WARNING: on the phone the page is {phone['wider']} pixels wider than the screen, so it slides sideways.")
    if phone["cut"]:
        noted.append(f"WARNING: cut off at the phone's side: {', '.join(phone['cut'])}.")
    steps = len(args.click)
    shown = ", ".join(f"{screen['name']} ({screen['frames']} frames a second drawn here)" for screen in seen["screens"])
    each = f", each as it opens and after {'the press' if steps == 1 else f'each of {steps} presses'}" if steps else ""
    lines = [f"{args.page}: {shown}{each}", f"picture: {out}", *wrong, *noted]
    if not wrong:
        lines.append("OK: no errors. Now look at the picture: is all of it there, in the middle, and worth showing?")
    return lines, not wrong


def main() -> None:
    """Read the arguments, say what was seen, and end with 1 where the page is not fit to show."""
    if len(sys.argv) == 3 and sys.argv[1] == "--photograph":
        photograph(json.loads(sys.argv[2]))
        return
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("page", metavar="FILE.html|URL")
    ap.add_argument("--media", action="append", type=parse_media, default=[], metavar="NAME=FILE", help="the file the page addresses as moody-media://NAME; repeat for each")
    ap.add_argument("--click", action="append", default=[], metavar="SELECTOR|X,Y", help="what to press next, as a CSS selector or a place in the page (0.5,0.4); repeat for each press")
    ap.add_argument("--after", type=float, default=2, help="how long to wait before each picture, in seconds (2)")
    ap.add_argument("--out", metavar="FILE.png", help="where the picture goes (the page's name and -look.png)")
    args = ap.parse_args()
    if args.media and is_url(args.page):
        ap.error("--media is for a page given as a file: an address has files of its own")
    if not 0 <= args.after <= 60:
        ap.error("--after is at most 60")
    lines, fit = look(args)
    print("\n".join(lines))
    if not fit:
        sys.exit(1)


if __name__ == "__main__":
    main()
