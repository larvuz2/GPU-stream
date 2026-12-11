# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The ready-made catalog's ingest: packs fetched, their models made servable, named, measured, and thumbnailed.

The packs are listed in `packs.json` beside this file, one entry per pack:
its source, slug, page, name, theme words, license, author, and placement
rule, and for a pack kept in a git repository the repository and the commit it
is taken at. A run writes a staging folder as the catalog's contract lays it
out: `<source>/<pack>/<slug>.glb` and `<slug>.webp` per model and one
`index.json` listing packs and assets, which the operator's publish uploads and
upserts. Nothing here reaches the database or the bucket.

```text
python moody/catalog/ingest.py --staging DIR --cache DIR [--pack kenney/food-kit ...]
python moody/catalog/ingest.py --staging DIR --cache DIR --check
python moody/catalog/ingest.py --staging DIR --cache DIR --contact-sheet kenney OUT.png
```

A pack is taken only once its license is confirmed as CC0 where its author
states it: Kenney's page links the CC0 deed, and a KayKit repository's license
file carries the CC0 text. The pack's page and the day of the run are its
provenance in the index (`source_url`, `fetched`). Kenney's download is the
site's own flow, one request at a time with a pause between: the page, the
signed link the page's button asks `download-link/<id>` for, then the zip.
KayKit's packs are cloned with plain `git clone --depth 1`, and the head has to
be the commit the registry pins, so a run takes the same files each time.

Every archive is untrusted data. A zip is unpacked into a fresh folder of its
own, only the model, buffer, texture, and license files, with each member's
path resolved and checked to stay under that folder and no link or device
extracted; a model's references are read through `glb.Resolver`, which keeps
them under the pack's folder too. Nothing from a pack is ever run.

Each model goes through `glb.load` and `glb.finish`: one self-contained GLB
with no decoder needed, stood on y = 0 and centered on x and z when the pack's
placement is `ground`, or left on its own pivot when it is `pivot`, which is
what a modular kit gets so its pieces keep snapping to the kit's grid. Its
slug is its file name's (made unique within the pack by its folders when two
files share a name), its id `<source>/<pack>/<slug>`, its name the file name's
words, and its tags the name's words and the pack's theme words.

Thumbnails come from `render.ts` in headless Chromium, one camera, light, and
framing for every model; each is checked not to be blank (`blank`) before it is
written as a 384 by 384 WebP with a transparent background. A run is safe to
repeat: a pack whose index entry and files are all in place is skipped, and
the same files give the same ids and bytes.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import http.cookiejar
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

import numpy as np
from PIL import Image, ImageDraw

import glb

HERE = Path(__file__).resolve().parent
REGISTRY = HERE / "packs.json"
RENDERER = HERE / "render.ts"
THREE = HERE.parent / "web" / "node_modules" / "three"

USER_AGENT = "catalog-ingest/1.0"
PAUSE = 2.0
RENDER_SIZE = 768
THUMB_SIZE = 384
ID_LIMIT = 120
ID_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*(?:/[a-z0-9]+(?:-[a-z0-9]+)*)*$")
CC0_DEED = "creativecommons.org/publicdomain/zero/1.0"
KENNEY_DOWNLOAD = "https://kenney.nl/download/"
# What an unpacked zip may hold: models, their buffers and textures, and the license
UNPACKED = (".glb", ".gltf", ".bin", ".png", ".jpg", ".jpeg", ".txt")
UNPACKED_LIMIT = 2 << 30


@dataclass(frozen=True)
class Pack:
    """One pack as the registry lists it."""

    source: str
    pack: str
    name: str
    theme: str
    page: str
    license: str
    author: str
    placement: str
    repo: str | None = None
    commit: str | None = None
    # Lowercase path fragments whose models are left out (another round's characters, say)
    exclude: tuple[str, ...] = field(default_factory=tuple)

    @property
    def id(self) -> str:
        """The pack's id, `<source>/<pack>`."""
        return f"{self.source}/{self.pack}"


def load_registry(path: Path = REGISTRY) -> list[Pack]:
    """The packs `packs.json` lists, each checked for a valid id and a known placement rule.

    Raises:
        ValueError: an entry is malformed or two share an id.
    """
    packs = []
    for entry in json.loads(path.read_text(encoding="utf-8"))["packs"]:
        pack = Pack(**{**entry, "exclude": tuple(entry.get("exclude", ()))})
        if not ID_PATTERN.match(pack.id) or pack.id.count("/") != 1:
            raise ValueError(f"not a pack id: {pack.id!r}")
        if pack.placement not in ("ground", "pivot"):
            raise ValueError(f"{pack.id}: placement is ground or pivot, not {pack.placement!r}")
        packs.append(pack)
    if len({p.id for p in packs}) != len(packs):
        raise ValueError("two packs share an id")
    return packs


def words(text: str) -> list[str]:
    """The words of a file name: split at separators, at lower-to-upper case changes, and between letters and digits."""
    text = re.sub(r"([a-z])([A-Z])", r"\1 \2", text)
    text = re.sub(r"(?<=[A-Za-z])(?=[0-9])|(?<=[0-9])(?=[A-Za-z])", " ", text)
    return [w for w in re.split(r"[^A-Za-z0-9]+", text) if w]


def slug(text: str) -> str:
    """Lowercase `[a-z0-9]` words joined by hyphens, as an id segment is."""
    return "-".join(w.lower() for w in words(text))


def human_name(stem: str) -> str:
    """A person's name for a model from its file name: `building-skyscraper-a` is `Building Skyscraper A`."""
    return " ".join(w[:1].upper() + w[1:].lower() if w.isalpha() else w for w in words(stem))


def model_stem(path: Path) -> str:
    """A model file's name without its model suffixes: `chest.gltf.glb` is `chest`."""
    name = path.name
    while name.lower().endswith((".glb", ".gltf")):
        name = name.rsplit(".", 1)[0]
    return name


def tags(name: str, theme: str) -> list[str]:
    """The name's words and the theme's, lowercase, once each, leaving out single letters and bare numbers."""
    found: list[str] = []
    for word in [*words(name), *words(theme)]:
        word = word.lower()
        if len(word) > 1 and not word.isdigit() and word not in found:
            found.append(word)
    return found


def asset_id(pack: Pack, asset_slug: str) -> str:
    """`<source>/<pack>/<slug>`, its slug shortened with a hash of the whole when the id would pass 120 characters."""
    prefix = f"{pack.id}/"
    if len(prefix) + len(asset_slug) <= ID_LIMIT:
        return prefix + asset_slug
    digest = hashlib.sha1(asset_slug.encode()).hexdigest()[:8]
    keep = ID_LIMIT - len(prefix) - len(digest) - 1
    return f"{prefix}{asset_slug[:keep].rstrip('-')}-{digest}"


def unique_slugs(paths: list[Path], root: Path) -> dict[Path, str]:
    """A slug for each model file, unique within its pack and the same on every run.

    A file's slug is its stem's; files whose stems collide take their folders
    below the deepest folder they share as well, and any that still collide a
    counter, in path order.
    """
    by_stem: dict[str, list[Path]] = {}
    for path in sorted(paths):
        by_stem.setdefault(slug(model_stem(path)), []).append(path)
    taken: dict[Path, str] = {}
    for stem, group in by_stem.items():
        if len(group) == 1:
            taken[group[0]] = stem
            continue
        parts = [p.relative_to(root).parent.parts for p in group]
        shared = 0
        while all(len(q) > shared for q in parts) and len({q[shared] for q in parts}) == 1:
            shared += 1
        for path, folders in zip(group, parts):
            taken[path] = slug(" ".join([*folders[shared:], model_stem(path)])) or stem
    used: set[str] = set()
    for path in sorted(taken):
        name, counter = taken[path], 1
        while taken[path] in used:
            counter += 1
            taken[path] = f"{name}-{counter}"
        used.add(taken[path])
    return taken


def is_cc0(text: str) -> bool:
    """Whether a page or license file states CC0: it names CC0 and links or quotes the CC0 1.0 deed."""
    return "CC0" in text and CC0_DEED in text


def kenney_download_id(html: str, pack: Pack) -> str:
    """The download id on a Kenney pack page, checked to be the hex of `assets/<pack>`.

    Raises:
        ValueError: the page has no download id, or one for another pack.
    """
    found = re.search(r"data-download-id='([0-9a-f]+)'", html)
    if not found:
        raise ValueError("no download button on the page")
    if bytes.fromhex(found.group(1)).decode("ascii", "replace") != f"assets/{pack.pack}":
        raise ValueError("the page's download is for another pack")
    return found.group(1)


def safe_extract(archive: Path, dest: Path, suffixes: Iterable[str] = UNPACKED) -> list[Path]:
    """Unpack the regular files of `archive` whose suffix is one of `suffixes` into the fresh folder `dest`.

    Each member's path is resolved and has to stay under `dest`; links,
    folders, and other kinds are skipped, and the unpacked total is capped at
    `UNPACKED_LIMIT`, so a hostile zip cannot write elsewhere or fill the disk.

    Raises:
        FileExistsError: `dest` already exists, so it would not be fresh.
        ValueError: a member escapes `dest`, or the total passes the cap.
    """
    dest.mkdir(parents=True)
    root = dest.resolve()
    wanted = tuple(s.lower() for s in suffixes)
    written, total = [], 0
    with zipfile.ZipFile(archive) as bundle:
        for member in bundle.infolist():
            kind = (member.external_attr >> 16) & 0o170000
            if member.is_dir() or kind not in (0, 0o100000) or not member.filename.lower().endswith(wanted):
                continue
            target = (root / member.filename).resolve()
            if not target.is_relative_to(root) or target == root:
                raise ValueError(f"a member escapes the folder: {member.filename!r}")
            total += member.file_size
            if total > UNPACKED_LIMIT:
                raise ValueError("the archive unpacks to more than the cap")
            target.parent.mkdir(parents=True, exist_ok=True)
            with bundle.open(member) as source, open(target, "wb") as sink:
                shutil.copyfileobj(source, sink)
            written.append(target)
    return written


def model_files(root: Path, exclude: Iterable[str] = ()) -> list[Path]:
    """The models of an unpacked pack: its GLB files, or its `.gltf` files where it has no GLB.

    Files whose path under `root` holds an `exclude` fragment are left out,
    and of files with identical bytes only the first in path order is kept.
    """
    skip = tuple(exclude)

    def kept(suffix: str) -> list[Path]:
        return sorted(
            p for p in root.rglob(f"*{suffix}")
            if p.is_file() and not p.is_symlink() and p.suffix.lower() == suffix
            and not any(s in p.relative_to(root).as_posix().lower() for s in skip)
            and "__macosx" not in p.relative_to(root).as_posix().lower()
        )

    found = kept(".glb") or kept(".gltf")
    seen, unique = set(), []
    for path in found:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest not in seen:
            seen.add(digest)
            unique.append(path)
    return unique


def blank(image: Image.Image) -> bool:
    """Whether a render shows nothing: under 0.2% of its pixels drawn, or every drawn pixel one flat shade."""
    pixels = np.asarray(image.convert("RGBA"))
    drawn = pixels[..., 3] > 16
    if drawn.sum() < 0.002 * drawn.size:
        return True
    shades = pixels[..., :3][drawn].astype(np.int16).sum(axis=1)
    return int(shades.max() - shades.min()) < 24


class Http:
    """One polite HTTP client: a generic User-Agent, a cookie jar the site's download flow needs, and a pause."""

    def __init__(self, pause: float = PAUSE) -> None:
        self.pause = pause
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self.last = 0.0

    def _open(self, url: str, referer: str | None = None) -> Any:
        wait = self.last + self.pause - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        headers = {"User-Agent": USER_AGENT}
        if referer:
            headers["Referer"] = referer
        response = self.opener.open(urllib.request.Request(url, headers=headers), timeout=120)
        self.last = time.monotonic()
        return response

    def text(self, url: str, referer: str | None = None) -> str:
        """The body of `url` as text."""
        with self._open(url, referer) as response:
            return response.read().decode("utf-8", "replace")

    def save(self, url: str, dest: Path, referer: str | None = None) -> None:
        """Download `url` to `dest`, through a partial file so an interrupted run leaves nothing that looks whole."""
        partial = dest.with_suffix(dest.suffix + ".part")
        with self._open(url, referer) as response, open(partial, "wb") as sink:
            shutil.copyfileobj(response, sink)
        partial.replace(dest)
        self.last = time.monotonic()


def fetch_kenney(pack: Pack, cache: Path, http_client: Http, unpacked: Path) -> Path:
    """Confirm a Kenney pack is CC0 on its page, download its zip once, and unpack it into `unpacked`.

    Raises:
        ValueError: the page does not state CC0, or the download flow is not as expected.
    """
    page = http_client.text(pack.page)
    if not is_cc0(page):
        raise ValueError("the page does not state CC0")
    archive = cache / "kenney" / f"{pack.pack}.zip"
    if not archive.is_file():
        archive.parent.mkdir(parents=True, exist_ok=True)
        download = kenney_download_id(page, pack)
        link = json.loads(http_client.text(f"https://kenney.nl/download-link/{download}", referer=pack.page))
        url = link.get("url") if isinstance(link, dict) else None
        if not isinstance(url, str) or not url.startswith(KENNEY_DOWNLOAD + download + "/"):
            raise ValueError("the download link is not the site's own")
        http_client.save(url, archive, referer=pack.page)
    safe_extract(archive, unpacked)
    licenses = [p for p in unpacked.rglob("*") if p.is_file() and p.name.lower() in ("license.txt", "licence.txt")]
    if licenses and not any(is_cc0(p.read_text(encoding="utf-8", errors="replace")) for p in licenses):
        raise ValueError("the pack's license file does not state CC0")
    return unpacked


def fetch_kaykit(pack: Pack, cache: Path) -> Path:
    """Clone a KayKit repository once at depth one, check it is at the pinned commit, and confirm its CC0 license.

    Raises:
        ValueError: the head is not the pinned commit, or no license file states CC0.
        subprocess.CalledProcessError: the clone was refused.
    """
    clone = cache / "kaykit" / pack.pack
    if not (clone / ".git").is_dir():
        if clone.exists():
            shutil.rmtree(clone)
        clone.parent.mkdir(parents=True, exist_ok=True)
        environment = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
        subprocess.run(["git", "-c", "core.symlinks=false", "clone", "--quiet", "--depth", "1", "--", str(pack.repo), str(clone)],
                       check=True, env=environment, cwd=cache)
    head = subprocess.run(["git", "-C", str(clone), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    if head != pack.commit:
        raise ValueError(f"the repository is at {head[:12]}, not the pinned {str(pack.commit)[:12]}")
    licenses = [p for p in clone.iterdir() if p.is_file() and p.name.lower() in ("license.txt", "license", "license.md")]
    if not any(is_cc0(p.read_text(encoding="utf-8", errors="replace")) for p in licenses):
        raise ValueError("no license file states CC0")
    return clone


def render(paths: list[tuple[Path, Path | None]], mode: str, work: Path) -> list[dict[str, Any]]:
    """Run `render.ts` over `paths` (a GLB and the PNG to write, or None) and return its result per item, in order.

    Raises:
        RuntimeError: the renderer did not report on every item.
    """
    jobs = {"mode": mode, "size": RENDER_SIZE,
            "items": [{"glb": str(g), **({"png": str(p)} if p else {})} for g, p in paths]}
    listing = work / "jobs.json"
    listing.write_text(json.dumps(jobs), encoding="utf-8")
    done = subprocess.run(["node", str(RENDERER), str(listing), str(THREE)], capture_output=True, text=True, cwd=HERE)
    results = [json.loads(line) for line in done.stdout.splitlines() if line.startswith("{")]
    if len(results) != len(paths):
        raise RuntimeError(f"the renderer stopped after {len(results)} of {len(paths)}: {done.stderr[-2000:]}")
    return results


def thumbnail(png: Path, webp: Path) -> bool:
    """Write a render as the 384 by 384 WebP thumbnail, unless it is blank; whether it was written."""
    with Image.open(png) as image:
        small = image.convert("RGBA").resize((THUMB_SIZE, THUMB_SIZE), Image.Resampling.LANCZOS)
    if blank(small):
        return False
    small.save(webp, "WEBP", quality=88, method=5)
    return True


def read_index(staging: Path) -> dict[str, Any]:
    """The staging folder's index, or an empty one."""
    path = staging / "index.json"
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"packs": [], "assets": []}


def write_index(staging: Path, index: dict[str, Any]) -> None:
    """Write the index sorted by id, through a temporary file so a reader never sees half of it."""
    index = {"packs": sorted(index["packs"], key=lambda p: p["id"]),
             "assets": sorted(index["assets"], key=lambda a: a["id"])}
    partial = staging / "index.json.part"
    partial.write_text(json.dumps(index, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    partial.replace(staging / "index.json")


def staged(staging: Path, index: dict[str, Any], pack: Pack) -> bool:
    """Whether a pack is in the index with every file it lists in place."""
    if not any(p["id"] == pack.id for p in index["packs"]):
        return False
    assets = [a for a in index["assets"] if a["pack"] == pack.id]
    return bool(assets) and all((staging / a["file"]).is_file() and (staging / a["thumb"]).is_file() for a in assets)


def stage_pack(pack: Pack, root: Path, staging: Path, work: Path, fetched: str) -> tuple[dict[str, Any], list[dict[str, Any]], list[str]]:
    """Stage every model of an unpacked pack; its index entry, its assets, and what was left out and why.

    A model or thumbnail in the pack's folder that this run did not keep (one
    the registry now excludes, or whose render came out blank) is removed, so
    the folder holds exactly what the index lists.
    """
    folder = staging / pack.source / pack.pack
    folder.mkdir(parents=True, exist_ok=True)
    files = model_files(root, pack.exclude)
    slugs = unique_slugs(files, root)
    assets, left_out, to_render = [], [], []
    for path in files:
        asset_slug = slugs[path]
        relative = path.relative_to(root).as_posix()
        try:
            packed, box = glb.finish(glb.load(path, root), ground=pack.placement == "ground")
        except (glb.Unsupported, KeyError, IndexError, TypeError, ValueError) as error:
            left_out.append(f"{relative}: {error}")
            continue
        model = folder / f"{asset_slug}.glb"
        if not model.is_file() or model.read_bytes() != packed:
            model.write_bytes(packed)
        name = human_name(model_stem(path))
        assets.append({
            "id": asset_id(pack, asset_slug), "pack": pack.id, "kind": "model", "name": name,
            "tags": tags(name, pack.theme), "file": f"{pack.id}/{asset_slug}.glb", "thumb": f"{pack.id}/{asset_slug}.webp",
            "bytes": len(packed), "triangles": box.triangles, "size": box.size,
        })
        if not (folder / f"{asset_slug}.webp").is_file():
            to_render.append((model, work / f"{asset_slug}.png"))
    kept = {a["file"] for a in assets}
    if to_render:
        for (model, png), result in zip(to_render, render(to_render, "render", work)):
            file = f"{pack.id}/{model.name}"
            if not result.get("ok"):
                left_out.append(f"{model.name}: the loader refused it: {result.get('error')}")
                kept.discard(file)
            elif not thumbnail(png, model.with_suffix(".webp")):
                left_out.append(f"{model.name}: its render is blank")
                kept.discard(file)
    for stale in folder.iterdir():
        if stale.suffix in (".glb", ".webp") and f"{pack.id}/{stale.with_suffix('.glb').name}" not in kept:
            stale.unlink()
    entry = {"id": pack.id, "source": pack.source, "name": pack.name, "theme": pack.theme, "license": pack.license,
             "source_url": pack.page, "author": pack.author, "fetched": fetched}
    return entry, [a for a in assets if a["file"] in kept], left_out


def ingest(staging: Path, cache: Path, only: list[str], force: bool) -> dict[str, Any]:
    """Fetch and stage every registered pack (or those in `only`), writing the index after each; a summary of the run."""
    staging.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    index = read_index(staging)
    http_client = Http()
    fetched = datetime.date.today().isoformat()
    summary: dict[str, Any] = {"staged": {}, "skipped": [], "failed": {}, "left_out": {}}
    for pack in load_registry():
        if only and pack.id not in only:
            continue
        if staged(staging, index, pack) and not force:
            summary["skipped"].append(pack.id)
            continue
        print(f"{pack.id}: fetching", file=sys.stderr, flush=True)
        with tempfile.TemporaryDirectory(dir=cache, prefix="work-") as scratch:
            work = Path(scratch)
            try:
                if pack.source == "kenney":
                    root = fetch_kenney(pack, cache, http_client, work / "unpacked")
                elif pack.source == "kaykit":
                    root = fetch_kaykit(pack, cache)
                else:
                    raise ValueError(f"no fetcher for source {pack.source!r}")
                (work / "renders").mkdir()
                entry, assets, left_out = stage_pack(pack, root, staging, work / "renders", fetched)
            except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError, zipfile.BadZipFile) as error:
                summary["failed"][pack.id] = str(error)
                print(f"{pack.id}: left out: {error}", file=sys.stderr, flush=True)
                continue
        if not assets:
            summary["failed"][pack.id] = "no model could be staged"
            continue
        index["packs"] = [p for p in index["packs"] if p["id"] != pack.id] + [entry]
        index["assets"] = [a for a in index["assets"] if a["pack"] != pack.id] + assets
        write_index(staging, index)
        summary["staged"][pack.id] = {"models": len(assets), "bytes": sum(a["bytes"] for a in assets),
                                      "placement": pack.placement}
        if left_out:
            summary["left_out"][pack.id] = left_out
        print(f"{pack.id}: {len(assets)} models", file=sys.stderr, flush=True)
    return summary


def check(staging: Path, cache: Path) -> dict[str, Any]:
    """Check a staging folder against the contract; every problem found, by asset id.

    Ids valid and unique, every file in place with the bytes the index states,
    every GLB self-contained, decoder-free, and of the triangle count stated,
    loaded by three's `GLTFLoader` with no decoder, and every thumbnail 384 by
    384 and not blank.
    """
    index = read_index(staging)
    problems: dict[str, list[str]] = {}
    ids = [a["id"] for a in index["assets"]] + [p["id"] for p in index["packs"]]
    for duplicate in {i for i in ids if ids.count(i) > 1}:
        problems.setdefault(duplicate, []).append("id used twice")
    packs = {p["id"] for p in index["packs"]}
    for asset in index["assets"]:
        trouble = problems.setdefault(asset["id"], [])
        if not ID_PATTERN.match(asset["id"]) or len(asset["id"]) > ID_LIMIT:
            trouble.append("not a valid id")
        if asset["pack"] not in packs:
            trouble.append("its pack is not listed")
        model, thumb = staging / asset["file"], staging / asset["thumb"]
        if not model.is_file() or model.stat().st_size != asset["bytes"]:
            trouble.append("model missing or not the stated size")
        else:
            try:
                if glb.check_served(model.read_bytes()).triangles != asset["triangles"]:
                    trouble.append("triangle count differs")
            except glb.Unsupported as error:
                trouble.append(str(error))
        if not thumb.is_file():
            trouble.append("thumbnail missing")
        else:
            with Image.open(thumb) as image:
                if image.size != (THUMB_SIZE, THUMB_SIZE) or blank(image):
                    trouble.append("thumbnail blank or not 384x384")
    with tempfile.TemporaryDirectory(dir=cache, prefix="check-") as scratch:
        assets = index["assets"]
        results = render([(staging / a["file"], None) for a in assets], "load", Path(scratch))
        for asset, result in zip(assets, results):
            if not result.get("ok"):
                problems[asset["id"]].append(f"GLTFLoader: {result.get('error')}")
    found = {k: v for k, v in problems.items() if v}
    return {"assets": len(index["assets"]), "packs": len(index["packs"]), "problems": found}


def contact_sheet(staging: Path, source: str, out: Path, count: int = 60, columns: int = 10) -> int:
    """A grid of up to `count` thumbnails from one source, evenly spread over its assets by id, on a light gray; how many."""
    assets = [a for a in read_index(staging)["assets"] if a["id"].startswith(f"{source}/")]
    step = max(len(assets) / count, 1)
    chosen = [assets[int(i * step)] for i in range(min(count, len(assets)))]
    cell, label = 192, 28
    rows = -(-len(chosen) // columns)
    sheet = Image.new("RGB", (columns * cell, rows * (cell + label)), (232, 232, 232))
    draw = ImageDraw.Draw(sheet)
    for n, asset in enumerate(chosen):
        x, y = (n % columns) * cell, (n // columns) * (cell + label)
        with Image.open(staging / asset["thumb"]) as thumb:
            tile = thumb.convert("RGBA").resize((cell, cell), Image.Resampling.LANCZOS)
        sheet.paste(tile, (x, y), tile)
        draw.text((x + 4, y + cell + 2), asset["id"].split("/", 1)[1][:30], fill=(40, 40, 40))
    sheet.save(out)
    return len(chosen)


def main(argv: list[str] | None = None) -> int:
    """Run an ingest, a check, or a contact sheet, as the arguments say, and print its summary as JSON."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--staging", type=Path, required=True, help="the staging folder the index and files go to")
    parser.add_argument("--cache", type=Path, required=True, help="where downloads and clones are kept between runs")
    parser.add_argument("--pack", action="append", default=[], help="stage only this pack id (repeatable)")
    parser.add_argument("--force", action="store_true", help="stage packs again even when already staged")
    parser.add_argument("--check", action="store_true", help="check the staging folder instead of ingesting")
    parser.add_argument("--contact-sheet", nargs=2, metavar=("SOURCE", "OUT"), help="write a contact sheet of a source")
    args = parser.parse_args(argv)
    if args.check:
        result = check(args.staging, args.cache)
        print(json.dumps(result, indent=1))
        return 1 if result["problems"] else 0
    if args.contact_sheet:
        source, out = args.contact_sheet
        print(json.dumps({"thumbnails": contact_sheet(args.staging, source, Path(out))}))
        return 0
    summary = ingest(args.staging, args.cache, args.pack, args.force)
    print(json.dumps(summary, indent=1))
    return 1 if summary["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
