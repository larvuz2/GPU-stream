# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write the two pages about the public feed Gus posts from: `post-next.md` and `feed-check.md`.

    python3 moody/sprint/work/08-editor/tools/post_next.py [--after CARD,CARD,...]

The feed is read and never written. `post-next.md` is read on a phone: the next nine posts of `calendar.md`, each a
link to the feed's video and poster, its length, and what has to be checked first. A row whose "Day" cell is a date, such as
`30 Dec`, has no place in that count and is listed above the nine, so that its day is not missed. `--after` names the cards Gus has
posted, which leave the page. `feed-check.md` compares every feed entry of the sprint with the files the sprint's
branches hold, with `posts.md`, and with the sources its claims name.

Branches are read from the light clone at `/tmp/sprint`, which the run expects to be fetched. What a card is (a fact
or a story) and what has to be checked before it goes out are kept here, in `NOTES`; a card of the next nine without
an entry there stops the run, so that no post reaches the page unread.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import urllib.request
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent.parent
OWN_BRANCH = "claude/sprint-08-editor"
OWN_MEDIA = "moody/sprint/work/08-editor/media"
RAW = "https://github.com/larvuz2/GPU-stream/raw"
HOW_MANY = 9
FEED = "https://homrieizokosubvmegkr.supabase.co/storage/v1/object/public/vertical-videos/videos.json"
CLONE = "/tmp/sprint"
SOUND = "claude/sprint-07-sound-designer"
SOUND_MEDIA = "moody/sprint/work/07-sound-designer/media"
SEARCH_ONLY = re.compile(r"search (summary|summaries|result)", re.I)

HEADER = """<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->
"""

UNOPENED = "Its sources were read only as search summaries: open the pages in the sources link first."

NOTES: dict[str, tuple[str, str]] = {
    "V146": ("Story with a fact", "Try the broom first: two fingers slid together under it. " + UNOPENED),
    "V170": ("Story", "Keep whose sweater it is a surprise in your replies too."),
    "V153": ("Story", "Post only after a person has heard it. Keep the snail a surprise in your replies too."),
    "V53": ("Facts", UNOPENED),
    "V60": ("Story", ""),
    "V51": ("Facts", UNOPENED),
    "V24": ("Story, made up", ""),
    "V27": ("Story", "Keep the passenger a surprise in your replies too."),
    "V01": ("Facts", ""),
    "V13": ("Facts", UNOPENED),
    "V32": ("Story", ""),
    "V05": ("Facts (math)", "Its sound is new: listen once before posting."),
    "V108": (
        "Facts and a story",
        "Post it on 30 December. Nobody has opened a source for its two dates: open one first.",
    ),
    "V90": ("Story", "A Saturday evening or a Sunday: its last joke is that it is Sunday."),
    "V101": ("Facts", "Post it in the first or last days of a month. " + UNOPENED),
    "V159": ("Story", ""),
    "V161": ("Story", "Keep who made the prints a surprise in your replies too."),
    "V162": ("Story", "Keep who follows him a surprise. The lantern is the story's joke, not safety advice."),
    "V163": ("Story", "Open a source on whispering galleries first, and keep who answers a surprise."),
    "V164": ("Story with a fact", UNOPENED),
    "V165": ("Demo", "Never say that Moody's agent healed the photo."),
    "V167": ("Story with a fact", "Say warm water, never hot. " + UNOPENED),
    "V168": ("Story", "Look at the short Burglar Sitter first: its name is near, and it was not opened."),
}


def rows() -> list[dict[str, str]]:
    """The calendar's rows that have a video, the numbered days in posting order, the dated ones where they stand."""
    found = []
    for line in (HERE / "calendar.md").read_text().splitlines():
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) == 10 and cells[0][:1].isdigit() and cells[8] == "ready":
            keys = ("day", "slot", "style", "card", "opening", "file")
            found.append(dict(zip(keys, cells)))
    return found


def place(cell: str) -> tuple[str, str]:
    """The branch and path of a calendar's "File" cell."""
    parts = re.findall(r"`([^`]+)`", cell)
    return (
        (parts[0], parts[1])
        if len(parts) == 2
        else (OWN_BRANCH, f"{OWN_MEDIA}/{parts[0]}")
    )


def show(branch: str, path: str) -> bytes | None:
    """A file as a branch holds it, or nothing where it holds none."""
    done = subprocess.run(
        ["git", "-C", CLONE, "show", f"origin/{branch}:{path}"],
        capture_output=True,
        check=False,
    )
    return None if done.returncode else done.stdout


def post(card: str) -> dict[str, str]:
    """The card's text in each language as `posts.md` has it, under the feed's language codes."""
    section = re.search(
        rf"^## {card} .*?(?=^## |\Z)", (HERE / "posts.md").read_text(), re.M | re.S
    )
    if not section:
        return {}
    found = {}
    for code, language in (("en", "English"), ("es", "Español")):
        block = re.search(
            rf"^\*\*{language}\*\* \(.+\)\n\n((?:>.*\n)+)", section[0], re.M
        )
        if block:
            text = re.sub(r"<!--.*?-->", "", block[1])
            found[code] = " ".join(line.lstrip("> ") for line in text.splitlines())
    return found


def cards(videos: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """The feed's entries of the sprint, by card."""
    found = {}
    for video in videos:
        named = re.match(r"moody-sprint-([vl]\d+)-", video["id"])
        if named:
            found[named[1].upper()] = video
    return found


def entry(heading: str, row: dict[str, str], video: dict[str, Any]) -> list[str]:
    """One post of the page under its heading's prefix: its links, its length, and its check."""
    card = row["card"]
    kind, check = NOTES[card]
    lines = [
        f"## {heading}{video['title']}",
        "",
        f"{when(row)}, post {row['slot']} · {card} · {video['seconds']:.0f} s · {kind}",
        "",
        f"**[Video]({video['url']})** · **[Poster]({video['poster']})**",
        "",
    ]
    if check:
        listed = (
            f" [Sources]({RAW}/{SOUND}/{SOUND_MEDIA}/{card}.json)"
            if check == UNOPENED
            else ""
        )
        lines += [f"**Check first:** {check}{listed}", ""]
    return lines


def when(row: dict[str, str]) -> str:
    """A row's day as the pages name it: its number in the calendar, or its date."""
    return f"Day {row['day']}" if row["day"].isdigit() else row["day"]


def newest(card: str, row: dict[str, str] | None) -> dict[str, str]:
    """The SHA-256 of each file the sprint holds that the feed could rightly carry for a card, by name."""
    held = {}
    if card == "V29":
        places = [
            (
                "claude/sprint-12-scout",
                "moody/sprint/work/12-scout/media/V29-shorter.mp4",
            )
        ]
    elif card == "L19":
        places = [(OWN_BRANCH, f"{OWN_MEDIA}/L19-launch.mp4")]
    else:
        places = [(SOUND, f"{SOUND_MEDIA}/{card}.mp4")]
    if row:
        places.append(place(row["file"]))
    for branch, path in places:
        data = show(branch, path)
        if data is not None:
            name = f"{branch.removeprefix('claude/sprint-')}: {path.rsplit('/', 1)[1]}"
            held[name] = hashlib.sha256(data).hexdigest()
    return held


def unopened(card: str) -> int:
    """How many of a card's claims rest on sources read only as search results."""
    data = show(SOUND, f"{SOUND_MEDIA}/{card}.json")
    claims = json.loads(data).get("claims", []) if data else []
    return sum(
        bool(SEARCH_ONLY.search(str(claim.get("source", "")))) for claim in claims
    )


def check_feed(feed: dict[str, Any], calendar: list[dict[str, str]]) -> str:
    """The text of `feed-check.md`."""
    held = cards(feed["videos"])
    by_card = {row["card"]: row for row in calendar}
    files, texts, silent = [], [], []
    for card, video in sorted(held.items()):
        found = newest(card, by_card.get(card))
        if video["sha256"] not in found.values():
            files.append(
                f"- {card}: the feed's file is none of {', '.join(found) or 'any the sprint holds'}."
            )
        ours = post(card)
        for code, text in ours.items():
            theirs = " ".join(
                video.get("caption", {}).get(code, {}).get("text", "").split()
            )
            if theirs != " ".join(text.split()):
                texts.append(
                    f"- {card} `{code}`: the feed's text is not the one in `posts.md`."
                )
        count = unopened(card)
        if count and not video.get("note") and not video.get("hold"):
            silent.append(f"- {card} ({video['title']}): {count} claims.")
    missing = [
        f"- {card} ({when(row)}, post {row['slot']})"
        for card, row in by_card.items()
        if card not in held
    ]
    parts = [
        ("Files that are not the newest", files),
        ("Texts that differ", texts),
        ("Sources nobody opened, and no word of it on the entry", silent),
        ("In the calendar and not in the feed", missing),
    ]
    lines = [HEADER, "# The feed against the sprint", ""]
    lines += [
        f"Feed as updated {feed['updated_at']}: {feed['count']} videos, {len(held)} of them the sprint's. "
        "No seat writes to it. A file is compared by SHA-256, a text word by word.",
        "",
    ]
    for title, found in parts:
        lines += [f"## {title}", "", *(found or ["None."]), ""]
    return "\n".join(lines).rstrip() + "\n"


def main() -> None:
    """Write both pages from the calendar and the feed, leaving out of the first what `--after` says is posted."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--after", default="", help="cards already posted, separated by commas"
    )
    posted = set(parser.parse_args().after.split(","))
    with urllib.request.urlopen(FEED, timeout=30) as answer:
        feed = json.load(answer)
    held = cards(feed["videos"])
    calendar = rows()
    open_rows = [
        row for row in calendar if row["card"] not in posted and row["card"] in held
    ]
    dated = [row for row in open_rows if not row["day"].isdigit()]
    coming = [row for row in open_rows if row["day"].isdigit()][:HOW_MANY]
    lines = [
        HEADER,
        "# Post next",
        "",
        "The next nine posts, in order, three a day. The order is a proposal: yours wins. "
        "The texts in both languages are with each video in your feed.",
        "",
        "- Listen before you post: nobody who made these can hear them.",
        "- Once posted, pin V53 and V27.",
        "",
    ]
    for row in dated:
        lines += entry(f"On {row['day']}: ", row, held[row["card"]])
    for number, row in enumerate(coming, 1):
        lines += entry(f"{number}. ", row, held[row["card"]])
    (HERE / "post-next.md").write_text("\n".join(lines).rstrip() + "\n")
    (HERE / "feed-check.md").write_text(check_feed(feed, calendar))


if __name__ == "__main__":
    main()
