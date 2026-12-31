# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The source marks OpenAI's models write inside their words, taken out as the words stream.

A model that searched marks a source inside its text in one of two forms: a
run from U+E200 to U+E201 holding a name (`cite`, `filecite`, `navlist`, `i`,
`video`, `entity`, or another) and parts split by U+E202, or the older
`【12†source】`. No reader can use either, so none reaches the page, a saved
message, the next request, or memory. `Marks` takes a reply's text piece by
piece and gives back what may be shown. It holds back only a mark that has
begun (from U+E200, or from `【` followed by a number) until its end, and the
spaces at the end of a piece, which a mark may leave one too many of. A hold
that turns out not to be a mark, by its shape or by running past `LONGEST` or
`LONGEST_BRACKET`, is given back as it was written.

Where the API sends a mark's source beside the text (a `url_citation`
annotation, `Marks.source`, whose `start_index` and `end_index` count the
characters of the text as the model wrote it), the mark becomes a Markdown link
named for the site, `([nytimes.com](https://...))`. A finished mark is held
until the next piece of text so that an annotation sent just after it is used;
where none names it, the mark is gone, and with it a space that would double or
stand before punctuation. An `entity` mark holds a word of the sentence, which
stays.

The form whose private characters were lost (`citeturn0search1`) goes too,
outside code, as it streams (`Lost`) and from a whole text (`cleaned`). While
it streams, only the end of what has come that could still grow into one is
held, so ordinary words are not delayed. The page cleans the same forms where
it shows words (`web/src/studio/citations.ts`).
"""

from __future__ import annotations

import json
import re
from typing import Any
from urllib.parse import urlsplit

OPEN, CLOSE, SPLIT = "\ue200", "\ue201", "\ue202"
# The most a hold grows to before it is taken for ordinary text
LONGEST = 2000
LONGEST_BRACKET = 200
# The private characters that are never part of a person's writing, dropped where one stands alone
STRAY = re.compile("[\ue200-\ue206]")
BRACKET = re.compile(r"【\d+(?::\d+)?†[^【】\n]*】")
# What may still become a bracketed mark: `【`, a number, and, once the dagger came, anything but its end
BEGUN = re.compile(r"【(\d+(:\d*)?(†[^【】\n]*)?)?")
# The mark as it reads once its private characters are lost: a name, then ids of the search, with line ranges
NAMES = ("filecite", "cite", "navlist", "video", "entity", "i")
KINDS = ("search", "view", "news", "image", "file", "fetch", "product", "sports", "finance", "forecast", "academia",
         "reddit", "video", "maps", "ref")
BEFORE = r"(?<![A-Za-z0-9_/.-])"
LOST = re.compile(
    rf"[ \t]*{BEFORE}(?:{'|'.join(NAMES)})(?:turn\d+(?:{'|'.join(KINDS)})\d+)+(?:L\d+(?:-L\d+)?)?"
)


def beginnings(*words: str) -> str:
    """A pattern for any beginning of any of some words, the whole word included."""
    return "|".join(sorted({word[:end] for word in words for end in range(1, len(word) + 1)}, key=len, reverse=True))


# An end of a text that may still grow into the lost form, or into a longer one
GROWING = re.compile(
    rf"[ \t]*{BEFORE}(?:(?:{'|'.join(NAMES)})(?:turn\d+(?:{'|'.join(KINDS)})\d+)*"
    rf"(?:{beginnings('turn')}|turn\d+(?:{beginnings(*KINDS)})?|L(?:\d+(?:-(?:L\d*)?)?)?)?|{beginnings(*NAMES)})\Z"
)
# A fenced block or a code span, which the lost form is left alone in
CODE = re.compile(r"(```[\s\S]*?(?:```|$)|~~~[\s\S]*?(?:~~~|$)|`[^`\n]*`)")
# What a removed mark's space may not stand before
AFTER_SPACE = frozenset(" \t\n.,;:!?)]}。，、！？；：）】»”’؟،؛")


def site(url: str) -> str:
    """A page's site as a link's words: its host without `www.`."""
    host = urlsplit(url).hostname or ""
    return host.removeprefix("www.")


def linked(urls: list[str]) -> str:
    """The sources of a mark as links in parentheses, their addresses written so that Markdown reads them whole."""
    links = [f"[{site(url)}]({url.replace('(', '%28').replace(')', '%29').replace(' ', '%20')})" for url in urls]
    return f"({', '.join(links)})"


def named(mark: str) -> str:
    """The words a private-use mark leaves behind: an `entity`'s name, a `url`'s link, and nothing of any other."""
    name, _, rest = mark[1:-1].partition(SPLIT)
    if name == "entity":
        try:
            parts = json.loads(rest.partition(SPLIT)[0])
        except ValueError:
            return ""
        return str(parts[1]) if isinstance(parts, list) and len(parts) > 1 else ""
    if name == "url":
        title, _, url = rest.partition(SPLIT)
        if urlsplit(url).scheme in ("http", "https") and site(url):
            return f"[{title or site(url)}]({url})"
        return title
    return ""


def in_code(text: str, place: int) -> bool:
    """Whether a place of a text that may still be growing is in code: a fence left open, or a code span only opened."""
    # The letter stands for what comes at the place: an open fence takes it, and nothing is left after the fence
    last = CODE.split(text[:place] + "x")[-1]
    return not last or bool(last[last.rfind("\n") + 1 :].count("`") % 2)


class Lost:
    """The lost form taken out of a text as it streams; `feed` and `flush` give what may now be shown."""

    def __init__(self) -> None:
        self.whole = ""
        self.done = 0

    def feed(self, piece: str, over: bool = False) -> str:
        """The part of the text that may be shown now that this piece has come, or all of it where it is `over`."""
        self.whole += piece
        held = None if over else GROWING.search(self.whole, max(self.done, len(self.whole) - LONGEST))
        end = held.start() if held else len(self.whole)
        out, at = [], self.done
        for found in LOST.finditer(self.whole, self.done):
            if found.start() >= end:
                break
            if not in_code(self.whole, found.start()):
                out.append(self.whole[at : found.start()])
                at = found.end()
        out.append(self.whole[at:end])
        self.done = max(at, end)
        return "".join(out)


class Marks:
    """One text of a reply as it streams (the module's docblock).

    `feed` takes the next piece and `flush` ends the text; both give what may
    now be shown. `source` takes an annotation the API sent for this text.
    `lost` also takes out the form without its private characters.
    """

    def __init__(self, lost: bool = True) -> None:
        self.lost = Lost() if lost else None
        self.held = ""
        self.spaces = ""
        # The finished mark waiting for its source: the mark, and where it starts in the text as written
        self.pending: tuple[str, int] | None = None
        # Whether a mark was just taken out, so the next character decides what becomes of `spaces`
        self.removed = False
        self.read = 0
        self.last = ""
        self.sources: list[tuple[int, int, str]] = []

    def source(self, annotation: Any) -> None:
        """Take a `url_citation`, its fields beside its `type` (Responses) or under `url_citation` (Chat Completions)."""
        if not isinstance(annotation, dict) or annotation.get("type") != "url_citation":
            return
        fields = annotation.get("url_citation") if isinstance(annotation.get("url_citation"), dict) else annotation
        url, start, end = fields.get("url"), fields.get("start_index"), fields.get("end_index")
        if not isinstance(url, str) or urlsplit(url).scheme not in ("http", "https") or not site(url):
            return
        if isinstance(start, int) and isinstance(end, int) and end > start:
            self.sources.append((start, end, url))

    def feed(self, piece: str) -> str:
        """The part of the text that may be shown now that this piece has come."""
        out: list[str] = []
        if piece:
            self.settle(out)
        for character in piece:
            self.take(character, out)
            self.read += 1
        said = "".join(out)
        return self.lost.feed(said) if self.lost else said

    def flush(self) -> str:
        """The rest of the text at its end: a hold given back unless it is a private-use mark that never closed."""
        out: list[str] = []
        self.settle(out)
        held, self.held = self.held, ""
        if held.startswith(OPEN):
            pass
        elif held:
            self.show(held, out)
        elif not self.removed:
            out.append(self.spaces)
        self.spaces = ""
        said = "".join(out)
        return self.lost.feed(said, over=True) if self.lost else said

    def settle(self, out: list[str]) -> None:
        """Turn the finished mark that waits into what it leaves: its links, its words, or nothing."""
        if self.pending is None:
            return
        mark, start = self.pending
        self.pending = None
        end = start + len(mark)
        urls = list(dict.fromkeys(url for first, last, url in self.sources if first < end and last > start))
        words = named(mark) if mark.startswith(OPEN) else ""
        if words:
            self.show(words, out)
        elif urls:
            if not self.spaces and self.last and not self.last.isspace():
                self.spaces = " "
            self.show(linked(urls), out)
        else:
            self.removed = True

    def show(self, words: str, out: list[str]) -> None:
        """Give words out after the spaces that were waiting, or without them where a removed mark left them over."""
        after_nothing = not self.last or self.last == "\n"
        if self.removed and words[0] in AFTER_SPACE:
            self.spaces = ""
        elif self.removed and after_nothing and not self.spaces:
            words = words.lstrip(" \t")
        self.removed = False
        if not words:
            return
        out.append(self.spaces + words)
        self.spaces = ""
        self.last = words[-1]

    def take(self, character: str, out: list[str]) -> None:
        """Take one character: into the hold, or out to the reader."""
        if self.held:
            self.hold(character, out)
            return
        if self.pending is not None:
            self.settle(out)
        if character in (OPEN, "【"):
            self.held = character
        elif STRAY.match(character):
            return
        elif character in " \t":
            # Spaces after a removed mark that already has some waiting before it would double
            if not (self.removed and (self.spaces or self.last in ("", "\n"))):
                self.spaces += character
        else:
            self.show(character, out)

    def hold(self, character: str, out: list[str]) -> None:
        """Grow the hold, and end it where it is a whole mark or can no longer be one."""
        grown = self.held + character
        if self.held.startswith(OPEN):
            if character == CLOSE:
                self.held, self.pending = "", (grown, self.read - len(self.held))
            elif character == "\n" or character == OPEN or len(grown) > LONGEST:
                held, self.held = self.held, ""
                self.show(STRAY.sub("", held) or " ", out)
                self.take(character, out)
            else:
                self.held = grown
        elif BRACKET.fullmatch(grown):
            self.held, self.pending = "", (grown, self.read - len(self.held))
        elif BEGUN.fullmatch(grown) and len(grown) <= LONGEST_BRACKET:
            self.held = grown
        else:
            held, self.held = self.held, ""
            self.show(held, out)
            self.take(character, out)


def cleaned(text: str, annotations: Any = (), *, lost: bool = True) -> str:
    """A whole text without its marks, with links where the annotations name their sources.

    `lost` also takes out the form without its private characters, outside code.
    """
    if STRAY.search(text) or "†" in text:
        marks = Marks(lost=False)
        for annotation in annotations or ():
            marks.source(annotation)
        text = marks.feed(text) + marks.flush()
    if lost and "turn" in text:
        text = "".join(piece if place % 2 else LOST.sub("", piece) for place, piece in enumerate(CODE.split(text)))
    return text


def cleaned_values(value: Any) -> Any:
    """A call's arguments with every text in them cleaned of marks."""
    if isinstance(value, str):
        return cleaned(value, lost=False)
    if isinstance(value, list):
        return [cleaned_values(item) for item in value]
    if isinstance(value, dict):
        return {key: cleaned_values(item) for key, item in value.items()}
    return value
