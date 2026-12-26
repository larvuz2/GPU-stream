# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write `post-next.md`, the page Gus posts from on a phone: the next nine posts of the calendar.

    python3 moody/sprint/work/08-editor/tools/post_next.py [--after CARD,CARD,...]

Nothing is written twice: the order and the files come from `calendar.md`, the texts from `posts.md`, and each length
from the video itself. `--after` names the cards Gus has posted, which leave the page. What a card is (a fact or a
story) and what has to be checked before it goes out are the only things kept here, in `NOTES`; a card without an
entry there stops the run, so that no post reaches the page unread.
"""

from __future__ import annotations

import argparse
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
ROOT = HERE.parents[3]
OWN_BRANCH = "claude/sprint-08-editor"
OWN_MEDIA = "moody/sprint/work/08-editor/media"
RAW = "https://github.com/larvuz2/GPU-stream/raw"
HOW_MANY = 9

UNOPENED = "Its sources were read only as search summaries: open the pages in the sources link first."

NOTES: dict[str, tuple[str, str]] = {
    "V53": ("Facts", UNOPENED),
    "V60": ("Story", ""),
    "V51": ("Facts", UNOPENED),
    "V24": ("Story, made up", ""),
    "V27": ("Story", "Keep the passenger a surprise in your replies too."),
    "V01": ("Facts", ""),
    "V13": ("Facts", UNOPENED),
    "V32": ("Story", ""),
    "V05": ("Facts (math)", "Its sound is new: listen once before posting."),
}


def rows() -> list[dict[str, str]]:
    """The calendar's rows that have a video, in posting order."""
    found = []
    for line in (HERE / "calendar.md").read_text().splitlines():
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) == 10 and cells[0].isdigit() and cells[8] == "ready":
            keys = ("day", "slot", "style", "card", "opening", "file")
            found.append(dict(zip(keys, cells)))
    return found


def place(cell: str) -> tuple[str, str]:
    """The branch and path of a calendar's "File" cell."""
    parts = re.findall(r"`([^`]+)`", cell)
    return (parts[0], parts[1]) if len(parts) == 2 else (OWN_BRANCH, f"{OWN_MEDIA}/{parts[0]}")


def seconds(branch: str, path: str) -> float:
    """How long a video lasts, read from the working tree or from the branch that holds it."""
    local = ROOT / path
    if branch == OWN_BRANCH:
        data = local.read_bytes()
    else:
        ref = f"origin/{branch}:{path}"
        data = subprocess.run(["git", "-C", "/tmp/sprint", "show", ref], capture_output=True, check=True).stdout
    probe = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", "-"]
    return float(subprocess.run(probe, input=data, capture_output=True, check=True).stdout)


def post(card: str) -> dict[str, tuple[str, str]]:
    """The card's Shorts title and text in each language, as `posts.md` has them."""
    section = re.search(rf"^## {card} .*?(?=^## |\Z)", (HERE / "posts.md").read_text(), re.M | re.S)
    if not section:
        raise ValueError(f"posts.md has no post for {card}")
    found = {}
    for language, label in (("English", "Shorts title"), ("Español", "título de Shorts")):
        block = re.search(rf"^\*\*{language}\*\* \({label}: (.+)\)\n\n((?:>.*\n)+)", section[0], re.M)
        if not block:
            raise ValueError(f"posts.md has no {language} text for {card}")
        text = re.sub(r"<!--.*?-->", "", block[2])
        found[language] = (block[1], "\n".join(line.lstrip("> ").rstrip() for line in text.splitlines()))
    return found


def entry(number: int, row: dict[str, str]) -> list[str]:
    """One post of the page: its links, its length, its check, and both texts ready to copy."""
    card = row["card"]
    kind, check = NOTES[card]
    branch, path = place(row["file"])
    texts = post(card)
    lines = [
        f"## {number}. {card} (day {row['day']}, post {row['slot']})",
        "",
        f"**[Video]({RAW}/{branch}/{path})** · **[Cover]({RAW}/{OWN_BRANCH}/{OWN_MEDIA}/{card}-cover.jpg)** · "
        f"{seconds(branch, path):.0f} s · {kind}",
        "",
    ]
    if check:
        listed = f" [Sources]({RAW}/{branch}/{path.removesuffix('.mp4')}.json)" if check == UNOPENED else ""
        lines += [f"**Check first:** {check}{listed}", ""]
    for language, (title, text) in texts.items():
        lines += [f"{language} (Shorts title: {title})", "", "```text", text, "```", ""]
    return lines


def main() -> None:
    """Write the page from the calendar, leaving out what `--after` says is posted."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--after", default="", help="cards already posted, separated by commas")
    posted = set(parser.parse_args().after.split(","))
    coming = [row for row in rows() if row["card"] not in posted][:HOW_MANY]
    lines = [
        "<!--",
        "  This Source Code Form is subject to the terms of the Mozilla Public",
        "  License, v. 2.0. If a copy of the MPL was not distributed with this",
        "  file, You can obtain one at https://mozilla.org/MPL/2.0/.",
        "-->",
        "",
        "# Post next",
        "",
        "The next nine posts, in order, three a day. The order is a proposal: yours wins.",
        "",
        "- One post goes to TikTok, Reels, Shorts, and X with the same file and text. Shorts takes the title too.",
        "- Add the cover where the network accepts a picture.",
        "- Listen before you post: nobody who made these can hear them.",
        "- Once posted, pin numbers 1 and 5 (V53 and V27).",
        "",
    ]
    for number, row in enumerate(coming, 1):
        lines += entry(number, row)
    (HERE / "post-next.md").write_text("\n".join(lines).rstrip() + "\n")


if __name__ == "__main__":
    main()
