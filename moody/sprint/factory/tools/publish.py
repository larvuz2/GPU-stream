# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Put passed films into the public folder and at the top of its feed, then download them again to be sure.

    FACTORY_KEY_FILE=<file with the upload key> python3 publish.py <folder> [<folder> ...]

Each folder holds `film.mp4`, `cover.jpg`, and `post.json`: `id`, `title`, `about`, `kind`, `cta` (`angle`, `words`,
`at`), `takeaway`, `sources`, `caption` (`en` and `es`, each `title` and `text`), and `gate` (`verdict`, which must be
`pass`). The key only adds files named `moody-factory-` or `moody-sprint-` and changes the feed; it can neither
replace nor delete a film. An entry that is in the feed already is left as it is, so a run can be repeated.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

STORE = "https://homrieizokosubvmegkr.supabase.co/storage/v1/object/"
PUBLIC = STORE + "public/vertical-videos/"
PUBLISHABLE = "sb_publishable_NUemaTAZhyt-LAKcAhliYA_k8FDU9TV"
"""The project's publishable key, which every browser that opens Moody receives; it opens nothing by itself."""


def curl(*arguments: str) -> bytes:
    """Run curl and return its body."""
    return subprocess.run(["curl", "-s", "-m", "120", *arguments], capture_output=True, check=False).stdout


def fetch(name: str) -> bytes:
    """A public file as it is served now, past any copy a cache kept."""
    return curl("-H", "cache-control: no-cache", f"{PUBLIC}{name}?at={time.time_ns()}")


def send(headers: Path, method: str, name: str, file: Path, kind: str, age: int) -> str:
    """Upload one file and return the status."""
    return curl("-X", method, "-H", f"@{headers}", "-H", f"apikey: {PUBLISHABLE}", "-H", f"content-type: {kind}", "-H", f"cache-control: max-age={age}",
                "--data-binary", f"@{file}", "-o", "/dev/null", "-w", "%{http_code}", f"{STORE}vertical-videos/{name}").decode()


def entry(folder: Path) -> dict:
    """The feed's entry for the film in `folder`; a film without a pass raises."""
    post, film = json.loads((folder / "post.json").read_text(encoding="utf-8")), folder / "film.mp4"
    if post["gate"]["verdict"] != "pass":
        raise SystemExit(f"{post['id']}: the gate did not pass it")
    probe = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(film)], capture_output=True, check=True).stdout)
    picture = next(stream for stream in probe["streams"] if stream["codec_type"] == "video")
    now = datetime.datetime.now(datetime.timezone.utc)
    return {
        "id": post["id"], "title": post["title"], "kind": post.get("kind", "film"), "about": post["about"], "url": f"{PUBLIC}{post['id']}.mp4",
        "poster": f"{PUBLIC}{post['id']}.jpg", "width": picture["width"], "height": picture["height"], "seconds": round(float(probe["format"]["duration"]), 1),
        "sound": any(stream["codec_type"] == "audio" for stream in probe["streams"]), "bytes": film.stat().st_size,
        "sha256": hashlib.sha256(film.read_bytes()).hexdigest(), "made": now.strftime("%Y-%m-%d"), "added_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "language": "en", "note": post.get("note"), "hold": None, "caption": post["caption"], "takeaway": post["takeaway"],
        "cta": {**post["cta"], "link": f"https://moody.tools/?utm_source=social&utm_medium=video&utm_campaign={post['id']}"}, "sources": post["sources"],
    }


def main() -> int:
    """Upload, compare, and list every film named on the command line."""
    folders = [Path(name) for name in sys.argv[1:]]
    if not folders:
        print(__doc__)
        return 2
    entries = [entry(folder) for folder in folders]
    with tempfile.TemporaryDirectory() as name:
        headers = Path(name) / "headers"
        headers.touch(0o600)
        headers.write_text(f"x-sprint-upload-key: {Path(os.environ['FACTORY_KEY_FILE']).read_text(encoding='utf-8').strip()}\n", encoding="utf-8")
        files = [(film["id"] + end, folder / own, kind) for film, folder in zip(entries, folders)
                 for end, own, kind in ((".jpg", "cover.jpg", "image/jpeg"), (".mp4", "film.mp4", "video/mp4"))]

        def deliver(job: tuple[str, Path, str]) -> str | None:
            """Send one file unless it is there, download it, and say what is wrong with it, if anything."""
            target, file, kind = job
            wanted = hashlib.sha256(file.read_bytes()).digest()
            if hashlib.sha256(curl(PUBLIC + target)).digest() == wanted:
                return None
            status = send(headers, "POST", target, file, kind, 3600)
            return None if hashlib.sha256(fetch(target)).digest() == wanted else f"{target}: status {status}, and the public file differs"

        with ThreadPoolExecutor(4) as pool:
            faults = [fault for fault in pool.map(deliver, files) if fault]
        if faults:
            print("\n".join(faults))
            return 1
        for _ in range(4):
            feed = json.loads(fetch("videos.json"))
            listed = {video["id"] for video in feed["videos"]}
            fresh = [film for film in entries if film["id"] not in listed]
            if not fresh:
                print(f"{len(entries)} films public and listed; the feed holds {len(feed['videos'])}")
                return 0
            before = len(feed["videos"])
            feed["videos"] = fresh + feed["videos"]
            feed["count"], feed["updated_at"] = before + len(fresh), fresh[0]["added_at"]
            file = Path(name) / "videos.json"
            file.write_text(json.dumps(feed, indent=1, ensure_ascii=False), encoding="utf-8")
            print("feed", send(headers, "PUT", "videos.json", file, "application/json", 0))
            time.sleep(8)
    print("the feed does not show the new films yet")
    return 1


if __name__ == "__main__":
    sys.exit(main())
