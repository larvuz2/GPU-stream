# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What `library_read` hands the model of a file: its text, what an archive holds, or what the file is.

A person attaches anything to a message (`Sessions.attach`), and the agent
reads it here. What a file is, is decided by its bytes before its name
(`category`): a PDF and a zip archive by their signatures, an Office document
by the parts its archive holds, text by its ending or by reading as text, and
a picture, a video, or a sound by the library's kind. Then:

- Text is decoded without failing (UTF-8, with or without its byte order
  mark, UTF-16 with one, else Windows-1252), its control characters left out,
  and cut at `TEXT_CHARACTERS`, which the answer says.
- A PDF is read by poppler's `pdftotext`, at most `PDF_PAGES` pages a call,
  and counted by `pdfinfo`. A page is looked at by `pdftoppm`, as one small
  JPEG no larger than `looking.picture_of` makes of an image (`pdf_picture`).
- A Word document, a spreadsheet, and a presentation are zip archives of XML,
  whose main parts are read here with the standard library: the document's
  paragraphs, each sheet's rows, each slide's text. That is best effort, and
  the answer says so: layout, pictures, formulas, and comments are left out.
- A zip archive is listed: its members, their sizes, and the total. A member
  is read by its path with the same rules, by its own kind, one level deep: a
  zip inside the archive is listed and nothing inside that is opened.
- Anything else is named, by its signature and its ending, with its size, and
  the answer says that an engine opens it.

The file is untrusted, and the process that reads it holds every secret of
the deployment. So poppler's programs run as `looking.py` runs ffmpeg: as
another user where the worker is root, with an empty environment, in a
directory of the call's own that holds the one file, for `looking.LOOK_SECONDS`
at most, and, where the machine has util-linux's `prlimit`, unable to write
more than `OUTPUT_BYTES`. Unlike ffmpeg they open no address a file names,
so they need no list of the protocols they may read. An archive is never
unpacked to disk: its members are read into memory through `zipfile`, and
only by their names in the archive's directory, never by a path built from
one. An archive is refused where its directory claims more than
`ZIP_MEMBERS` members or more than `ZIP_TOTAL_BYTES` unpacked, a member over
`MEMBER_BYTES` is not read and none is read past that bound whatever its
header says, a member that is a link is not followed, and a path with `..`
or a root is refused. The XML of an Office document is parsed only where it
declares no document type, which is where entity expansion would live, and
only up to `OFFICE_PART_BYTES` a part.

A message hands the agent the text of a text file it attaches at once, by
the same decision and decoding (`text_in`). The same reading serves the
facts a message lists of each file it attaches (`facts`): a PDF's pages,
a video's or a sound's length, and whether a video has sound, which are cheap
to know while the file is in hand and costly to learn later.
"""

from __future__ import annotations

import codecs
import io
import json
import mimetypes
import re
import shutil
import stat
import zipfile
import zlib
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any
from xml.etree import ElementTree

from looking import LOOK_BYTES, SOURCE, NoPicture, holding, length, picture_of, run

# The most characters of text one call hands the model; the loop keeps a tool's result to far more
TEXT_CHARACTERS = 50_000
# The most pages of a PDF one call reads
PDF_PAGES = 20
# The widest or tallest a page is drawn, in pixels: what `looking.picture_of` makes of an image
PAGE_PIXELS = 1280
# What a video's facts say of its sound where a person hears none: it has no track, or one with nothing in it
NO_TRACK, SILENT_TRACK = "none", "silent"
MUTE = frozenset({NO_TRACK, SILENT_TRACK})
# The loudest peak, in decibels, of a track with nothing in it
SILENT_PEAK = -60.0
# How long this machine listens to a video's sound for a peak; one it cannot get through in that is given by its codec
LISTEN_SECONDS = 5
# The most a reading program may write, and the most of what it wrote that is read
OUTPUT_BYTES = 16 * 1024 * 1024
# The most members an archive's directory may claim, and the most it may claim they unpack to
ZIP_MEMBERS = 10_000
ZIP_TOTAL_BYTES = 4 * 1024 * 1024 * 1024
# The largest member of an archive that is read, which is also as far as any member is read
MEMBER_BYTES = 64 * 1024 * 1024
# The most members a listing names
LISTED_MEMBERS = 500
# The largest part of an Office document that is parsed, and the most sheets or slides read
OFFICE_PART_BYTES = 32 * 1024 * 1024
OFFICE_PARTS = 500
# The most columns of a sheet's row that are read
SHEET_COLUMNS = 200
# How much of a file is read to tell whether it is text
SNIFF_BYTES = 8192
# The file name endings of text: prose, data, markup, code, subtitles, scripts
TEXT_ENDINGS = frozenset(
    ".txt .text .md .markdown .rst .csv .tsv .json .jsonl .ndjson .geojson .yaml .yml .toml .ini .cfg .conf .env .xml "
    ".html .htm .xhtml .css .scss .less .svg .js .mjs .cjs .ts .tsx .jsx .py .pyi .rs .go .java .kt .kts .swift .c .h "
    ".cc .cpp .cxx .hpp .hh .cs .rb .php .pl .lua .r .m .scala .dart .sh .bash .zsh .fish .ps1 .bat .cmd .sql .graphql "
    ".gql .proto .glsl .hlsl .frag .vert .wgsl .shader .usda .gltf .obj .mtl .srt .vtt .ass .ssa .sub .fountain .fdx "
    ".tex .bib .log .diff .patch .gitignore .dockerfile .makefile .cmake .gradle .lock .po .pot .strings .ics .vcf "
    ".rtf".split()
)
# The content types of text that are not of the `text/` family
TEXT_TYPES = frozenset(
    ("application/json", "application/xml", "application/javascript", "application/x-yaml", "application/yaml",
     "application/toml", "application/sql", "application/x-sh", "image/svg+xml", "application/rtf")
)
# What a file is by the bytes it begins with, at an offset: the commonest formats a person brings
SIGNATURES: tuple[tuple[int, bytes, str], ...] = (
    (0, b"%PDF-", "a PDF document"),
    (0, b"PK\x03\x04", "a zip archive"),
    (0, b"PK\x05\x06", "an empty zip archive"),
    (0, b"\x89PNG\r\n\x1a\n", "a PNG image"),
    (0, b"\xff\xd8\xff", "a JPEG image"),
    (0, b"GIF8", "a GIF image"),
    (0, b"II*\x00", "a TIFF image"),
    (0, b"MM\x00*", "a TIFF image"),
    (0, b"8BPS", "a Photoshop document"),
    (0, b"v/1\x01", "an OpenEXR image"),
    (0, b"\x00\x00\x00\x0cjXL ", "a JPEG XL image"),
    (8, b"WEBP", "a WebP image"),
    (8, b"WAVE", "a WAV sound"),
    (8, b"AVI ", "an AVI video"),
    (4, b"ftypavif", "an AVIF image"),
    (4, b"ftypheic", "a HEIC image"),
    (4, b"ftypqt", "a QuickTime video"),
    (4, b"ftypM4A", "an M4A sound"),
    (4, b"ftyp", "an MP4 video"),
    (0, b"\x1a\x45\xdf\xa3", "a Matroska or WebM video"),
    (0, b"OggS", "an Ogg stream"),
    (0, b"fLaC", "a FLAC sound"),
    (0, b"ID3", "an MP3 sound"),
    (0, b"\xff\xfb", "an MP3 sound"),
    (0, b"FORM", "an AIFF sound"),
    (0, b"MThd", "a MIDI file"),
    (0, b"\x1f\x8b", "a gzip archive"),
    (0, b"BZh", "a bzip2 archive"),
    (0, b"\xfd7zXZ\x00", "an xz archive"),
    (0, b"(\xb5/\xfd", "a Zstandard archive"),
    (0, b"7z\xbc\xaf\x27\x1c", "a 7-Zip archive"),
    (0, b"Rar!\x1a\x07", "a RAR archive"),
    (257, b"ustar", "a tar archive"),
    (0, b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1", "an Office document of the old binary kind (.doc, .xls, or .ppt)"),
    (0, b"{\\rtf", "an RTF document"),
    (0, b"SQLite format 3\x00", "an SQLite database"),
    (0, b"BLENDER", "a Blender scene"),
    (0, b"glTF", "a binary glTF model"),
    (0, b"Kaydara FBX Binary", "an FBX model"),
    (0, b"AC10", "an AutoCAD drawing (DWG)"),
    (0, b"\x7fELF", "a Linux program"),
    (0, b"MZ", "a Windows program"),
    (0, b"\xcf\xfa\xed\xfe", "a macOS program"),
    (0, b"\x00asm", "a WebAssembly module"),
    (0, b"wOFF", "a WOFF font"),
    (0, b"wOF2", "a WOFF2 font"),
    (0, b"OTTO", "an OpenType font"),
    (0, b"\x00\x01\x00\x00\x00", "a TrueType font"),
)
# The Office documents a zip archive may be, by the part only that kind holds
OFFICE_KINDS = {"word/document.xml": "docx", "xl/workbook.xml": "xlsx", "ppt/presentation.xml": "pptx"}
# What each is called in an answer
NAMED = {
    "text": "a text file",
    "pdf": "a PDF document",
    "docx": "a Word document",
    "xlsx": "a spreadsheet",
    "pptx": "a presentation",
    "zip": "a zip archive",
    "image": "an image",
    "video": "a video",
    "audio": "a sound",
}
BEST_EFFORT = (
    "Its text, read from the document's XML as best this can: layout, pictures, charts, formulas, and comments are "
    "left out, and a cell shows the value last saved in it."
)
# The relationship attribute of an Office document's parts, by its full name
RELATIONSHIP_ID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
# Characters that are neither printable nor line structure, which text read here leaves out
CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
PAGES = re.compile(r"\s*(\d+)\s*(?:-\s*(\d+)\s*)?")


class Unreadable(Exception):
    """Why a file, or the part of it asked for, could not be read, in words for the model."""


@dataclass(frozen=True)
class Read:
    """What reading a file found: what it is, its text or listing, a picture where it is one, and a line for the page."""

    what: str
    text: str
    summary: str
    picture: bytes | None = None


def signature(data: bytes) -> str | None:
    """What a file is by the bytes it begins with (`SIGNATURES`), in words, or nothing where they say nothing."""
    for offset, begins, named in SIGNATURES:
        if data[offset : offset + len(begins)] == begins:
            return named
    return None


def ending(name: str) -> str:
    """A file name's ending, lowercase, with its dot; a name that is all ending (`.gitignore`, `Makefile`) is one."""
    path = PurePosixPath(name.lower())
    return path.suffix or f".{path.name.lstrip('.')}"


def looks_like_text(data: bytes) -> bool:
    """Whether a file reads as text: no NUL in its start, which decodes as UTF-8 up to a character it cuts."""
    sample = data[:SNIFF_BYTES]
    if b"\x00" in sample:
        return False
    try:
        codecs.getincrementaldecoder("utf-8")().decode(sample, final=False)
    except UnicodeDecodeError:
        return False
    return True


def by_name(name: str, content_type: str, kind: str) -> str:
    """What a file is likely to be from what the library knows of it, without reading it.

    `kind` is the library's (`service.media_kind`). The answer is one of
    `NAMED`'s keys, or `other`; this is what a message lists of an attached
    file, and `category` decides from the bytes when the file is read.
    """
    suffix = ending(name)
    family = content_type.split(";")[0].strip().lower()
    if suffix == ".pdf" or family == "application/pdf":
        return "pdf"
    for office in ("docx", "xlsx", "pptx"):
        if suffix in (f".{office}", f".{office[:-1]}m"):
            return office
    if suffix == ".zip" or family in ("application/zip", "application/x-zip-compressed"):
        return "zip"
    if suffix in TEXT_ENDINGS or family.startswith("text/") or family in TEXT_TYPES:
        return "text"
    return kind if kind in ("image", "video", "audio") else "other"


def category(data: bytes, name: str, content_type: str, kind: str) -> str:
    """What a file is to `read`, by its bytes first: one of `NAMED`'s keys, or `other`.

    A zip archive is an Office document where it holds the part only that
    kind has; it is read as an archive before anything else, since a PDF it
    stores may begin within its first kilobyte, which is where a PDF's own
    header may be after bytes of something else. A file is text by its
    ending, its content type, or by reading as text; a picture, a video, or a
    sound by the library's kind, since those are looked at rather than read.
    """
    if data.startswith((b"PK\x03\x04", b"PK\x05\x06")):
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                names = set(archive.namelist()[:ZIP_MEMBERS])
        except (zipfile.BadZipFile, ValueError, OSError):
            return "other"
        return next((office for part, office in OFFICE_KINDS.items() if part in names), "zip")
    if b"%PDF-" in data[:1024]:
        return "pdf"
    guessed = by_name(name, content_type, kind)
    if guessed == "text" or (guessed == "other" and signature(data) is None and looks_like_text(data)):
        return "text"
    return guessed if guessed in ("image", "video", "audio") else "other"


def decoded(data: bytes) -> str:
    """Text from bytes of an unknown encoding, never failing, without the control characters that are not text."""
    if data.startswith(codecs.BOM_UTF8):
        text = data[len(codecs.BOM_UTF8) :].decode("utf-8", errors="replace")
    elif data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        text = data.decode("utf-16", errors="replace")
    else:
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            text = data.decode("cp1252", errors="replace")
    return CONTROL.sub("", text.replace("\r\n", "\n"))


def text_in(data: bytes, name: str, content_type: str, kind: str) -> str | None:
    """A file's text as `read` decodes it, or nothing where the file is not text.

    It is text where `category` sorts it so, as for `read`, and its start
    holds no NUL outside a UTF-16 file: `category` takes a text ending or
    content type at its word, and binary bytes under such a name decode to
    noise, which a message that hands a file's text unasked
    (`Agent.attached`) leaves out rather than show.
    """
    if category(data, name, content_type, kind) != "text":
        return None
    if b"\x00" in data[:SNIFF_BYTES] and not data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return None
    return decoded(data)


def cut(text: str, rest: str) -> str:
    """Text as the model is handed it: whole, or its first `TEXT_CHARACTERS` and a note of how much is left out."""
    if len(text) <= TEXT_CHARACTERS:
        return text
    return f"{text[:TEXT_CHARACTERS]}\n\n[Cut at {TEXT_CHARACTERS:,} characters of {len(text):,}. {rest}]"


def limited(command: list[str]) -> list[str]:
    """A command that may write no more than `OUTPUT_BYTES`, where the machine has `prlimit` to say so."""
    prlimit = shutil.which("prlimit")
    return [prlimit, f"--fsize={OUTPUT_BYTES}", "--", *command] if prlimit else command


def poppler(program: str) -> str:
    """Where one of poppler's programs is.

    Raises:
        Unreadable: The machine has no poppler.
    """
    found = shutil.which(program)
    if found is None:
        raise Unreadable(f"the machine this turn runs on has no {program}, which reads PDFs")
    return found


def pdf_pages(data: bytes) -> int:
    """How many pages a PDF has, as `pdfinfo` reads it.

    Raises:
        Unreadable: The machine has no poppler, or poppler could not read the file.
    """
    with holding(data) as folder:
        try:
            ran = run(folder, limited([poppler("pdfinfo"), "-enc", "UTF-8", SOURCE]))
        except NoPicture as reason:
            raise Unreadable(str(reason)) from None
    found = re.search(r"^Pages:\s+(\d+)\s*$", ran.stdout, re.MULTILINE)
    if ran.returncode != 0 or found is None:
        raise Unreadable(f"it is not a PDF poppler can read: {ran.stderr.strip()[-300:] or 'it says nothing more'}")
    return int(found.group(1))


def page_range(pages: str | None, count: int) -> tuple[int, int]:
    """The first and last page a call reads, from `pages` as the model gave it (`4`, `3-9`), or the first ones.

    Raises:
        Unreadable: `pages` is not a page or a range of this PDF's, or is more than `PDF_PAGES` pages.
    """
    if pages is None or not pages.strip():
        return 1, min(count, PDF_PAGES)
    matched = PAGES.fullmatch(pages)
    if matched is None:
        raise Unreadable(f"pages is one page, like 4, or a range, like 3-9; {pages!r} is neither")
    first = int(matched.group(1))
    last = int(matched.group(2) or first)
    if not 1 <= first <= last <= count:
        raise Unreadable(f"it has {count} page{'s' if count != 1 else ''}, so {pages!r} is none of them")
    if last - first + 1 > PDF_PAGES:
        raise Unreadable(f"one call reads at most {PDF_PAGES} pages; ask for {first}-{first + PDF_PAGES - 1} first")
    return first, last


def pdf_text(data: bytes, pages: str | None) -> Read:
    """A PDF's text, as `pdftotext` reads it, of the pages asked for or the first `PDF_PAGES`.

    Raises:
        Unreadable: The machine has no poppler, poppler could not read the file, or `pages` is none of its.
    """
    count = pdf_pages(data)
    if count == 0:
        return Read("a PDF document with no pages", "", "A PDF with no pages")
    first, last = page_range(pages, count)
    with holding(data) as folder:
        command = [poppler("pdftotext"), "-f", str(first), "-l", str(last), "-enc", "UTF-8", "-eol", "unix", SOURCE, "out.txt"]
        try:
            ran = run(folder, limited(command))
        except NoPicture as reason:
            raise Unreadable(str(reason)) from None
        out = folder / "out.txt"
        if ran.returncode != 0 or not out.is_file() or out.is_symlink():
            raise Unreadable(f"poppler could not read its text: {ran.stderr.strip()[-300:] or 'it says nothing more'}")
        with out.open("rb") as written:
            said = written.read(OUTPUT_BYTES)
    # pdftotext ends every page with a form feed, which `decoded` would leave out as a control character
    pages_read = [decoded(page) for page in said.split(b"\f")]
    body = "\n\n".join(
        f"--- Page {number} ---\n{page.strip()}" for number, page in zip(range(first, last + 1), pages_read)
    )
    span = f"page {first}" if first == last else f"pages {first}-{last}"
    notes = []
    if not any(page.strip() for page in pages_read):
        notes.append(
            "These pages have no text to read, as a scan or a drawing has none: look at a page with library_look "
            "and its page."
        )
    if last < count:
        following = f"{last + 1}-{min(count, last + PDF_PAGES)}"
        notes.append(f"Pages {last + 1}-{count} are not read yet: read on with pages {following!r}.")
    text = cut(f"Its {span} of {count}, as text:\n\n{body}", "Read fewer pages at a time to see the rest.")
    return Read(
        f"a PDF document of {count} page{'s' if count != 1 else ''}",
        "\n\n".join([text, *(f"[{note}]" for note in notes)]),
        f"Read {span} of {count}",
    )


def pdf_picture(data: bytes, page: int) -> bytes:
    """One page of a PDF as a small JPEG, no wider or taller than `PAGE_PIXELS`, as `pdftoppm` draws it.

    Raises:
        Unreadable: The machine has no poppler, poppler could not read the file, or it has no such page.
    """
    count = pdf_pages(data)
    if not 1 <= page <= count:
        raise Unreadable(f"it has {count} page{'s' if count != 1 else ''}, and no page {page}")
    with holding(data) as folder:
        command = [
            poppler("pdftoppm"), "-f", str(page), "-l", str(page), "-singlefile", "-scale-to", str(PAGE_PIXELS),
            "-jpeg", "-jpegopt", "quality=80", SOURCE, "page",
        ]
        try:
            ran = run(folder, limited(command))
        except NoPicture as reason:
            raise Unreadable(str(reason)) from None
        picture = folder / "page.jpg"
        if ran.returncode != 0 or not picture.is_file() or picture.is_symlink():
            raise Unreadable(f"poppler could not draw the page: {ran.stderr.strip()[-300:] or 'it says nothing more'}")
        if picture.stat().st_size > LOOK_BYTES:
            raise Unreadable("its picture came out too large to hand over")
        return picture.read_bytes()


def seconds_in(folder: Path) -> float:
    """How long the video or the sound in `folder` plays, as ffprobe reads it, or zero where it cannot say."""
    try:
        return length(folder)
    except NoPicture:
        return 0.0


def sound_said(codec: str | None, peak: float | None) -> str:
    """What a video's facts say of its sound: its track's codec, `NO_TRACK`, or `SILENT_TRACK` for one whose peak is silence.

    `peak` is the track's loudest, in decibels, or nothing where it was not listened to.
    """
    if not codec:
        return NO_TRACK
    return SILENT_TRACK if peak is not None and peak <= SILENT_PEAK else codec


def peak_in(folder: Path) -> float | None:
    """The loudest peak of the first sound track of the file in `folder`, in decibels, or nothing where ffmpeg cannot say."""
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        return None
    command = [ffmpeg, "-nostdin", "-hide_banner", "-nostats", "-protocol_whitelist", "file", "-i", SOURCE, "-map", "0:a:0",
               "-af", "volumedetect", "-f", "null", "-"]
    try:
        found = re.search(r"max_volume: (-?[\d.]+) dB", run(folder, command, LISTEN_SECONDS).stderr)
    except NoPicture:
        return None
    return float(found[1]) if found else None


def sound_in(folder: Path) -> str | None:
    """What the video in `folder` has for sound (`sound_said`), or nothing where ffprobe is not there or reads no video in it."""
    ffprobe = shutil.which("ffprobe")
    if ffprobe is None:
        return None
    command = [ffprobe, "-v", "error", "-protocol_whitelist", "file", "-show_entries", "stream=codec_type,codec_name",
               "-of", "json", SOURCE]
    try:
        streams = json.loads(run(folder, command).stdout or "{}").get("streams") or []
    except (NoPicture, ValueError):
        return None
    tracks = {stream.get("codec_type"): stream.get("codec_name") or "unknown" for stream in reversed(streams)}
    if "video" not in tracks:
        return None
    return sound_said(tracks.get("audio"), peak_in(folder) if "audio" in tracks else None)


def facts(data: bytes, name: str, content_type: str, kind: str) -> dict[str, Any]:
    """What a message lists of a file it attaches beside its kind and size.

    It is a PDF's pages, a video's or a sound's length, and what a video has
    for sound (`sound_said`). Best effort, and cheap while the file is in
    hand: a fact that cannot be had is left out, never the file.
    """
    sorted_as = category(data, name, content_type, kind)
    if sorted_as == "pdf":
        try:
            return {"pages": pdf_pages(data)}
        except Unreadable:
            return {}
    if sorted_as in ("video", "audio"):
        with holding(data) as folder:
            seconds, sound = seconds_in(folder), sound_in(folder) if sorted_as == "video" else None
        return {**({"seconds": round(seconds, 2)} if seconds > 0 else {}), **({"sound": sound} if sound else {})}
    return {}


# Office documents


def local(tag: str) -> str:
    """An XML element's name without its namespace."""
    return tag.rsplit("}", 1)[-1]


def office_part(archive: zipfile.ZipFile, name: str) -> ElementTree.Element | None:
    """A part of an Office document, parsed, or nothing where the document has no such part.

    Raises:
        Unreadable: The part is larger than `OFFICE_PART_BYTES`, declares a document type, or is not XML.
    """
    try:
        info = archive.getinfo(name)
    except KeyError:
        return None
    if info.file_size > OFFICE_PART_BYTES:
        raise Unreadable(f"its part {name} is larger than {OFFICE_PART_BYTES // (1024 * 1024)} MB")
    data = member_bytes(archive, info, OFFICE_PART_BYTES)
    if re.search(rb"<!(DOCTYPE|ENTITY)", data, re.IGNORECASE):
        raise Unreadable(f"its part {name} declares a document type, which no Office document does")
    try:
        return ElementTree.fromstring(data)
    except ElementTree.ParseError as error:
        raise Unreadable(f"its part {name} is not XML: {error}") from None


def paragraphs(root: ElementTree.Element, paragraph: str, run_text: str) -> list[str]:
    """The text of each paragraph of a part, a tab and a break in it kept, in order."""
    found = []
    for element in root.iter():
        if local(element.tag) != paragraph:
            continue
        pieces = []
        for inner in element.iter():
            name = local(inner.tag)
            if name == run_text and inner.text:
                pieces.append(inner.text)
            elif name == "tab":
                pieces.append("\t")
            elif name in ("br", "cr"):
                pieces.append("\n")
        found.append("".join(pieces))
    return found


def numbered(name: str) -> int:
    """The number in a part's name (`ppt/slides/slide12.xml` is 12), for putting parts in order."""
    digits = re.findall(r"\d+", PurePosixPath(name).name)
    return int(digits[-1]) if digits else 0


def docx_text(archive: zipfile.ZipFile) -> str:
    """A Word document's paragraphs, in order."""
    root = office_part(archive, "word/document.xml")
    return "\n".join(paragraphs(root, "p", "t")) if root is not None else ""


def pptx_text(archive: zipfile.ZipFile) -> str:
    """A presentation's slides, in order, each its text paragraphs under a line that numbers it."""
    slides = sorted(
        (name for name in archive.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", name)), key=numbered
    )[:OFFICE_PARTS]
    shown = []
    for number, name in enumerate(slides, start=1):
        root = office_part(archive, name)
        lines = [line for line in paragraphs(root, "p", "t") if line.strip()] if root is not None else []
        shown.append(f"--- Slide {number} ---\n" + "\n".join(lines))
    return "\n\n".join(shown)


def column(reference: str) -> int:
    """A cell's column, counted from zero, from its reference (`C7` is 2)."""
    letters = re.match(r"[A-Z]+", reference.upper())
    number = 0
    for letter in letters.group(0) if letters else "":
        number = number * 26 + ord(letter) - ord("A") + 1
    return number - 1


def xlsx_text(archive: zipfile.ZipFile) -> str:
    """A spreadsheet's sheets, in the workbook's order, each its rows with their cells a tab apart."""
    shared_root = office_part(archive, "xl/sharedStrings.xml")
    shared = (
        ["".join(piece.text or "" for piece in item.iter() if local(piece.tag) == "t") for item in shared_root if local(item.tag) == "si"]
        if shared_root is not None
        else []
    )
    workbook = office_part(archive, "xl/workbook.xml")
    relations = office_part(archive, "xl/_rels/workbook.xml.rels")
    targets = {
        element.get("Id"): element.get("Target", "")
        for element in (relations.iter() if relations is not None else ())
        if local(element.tag) == "Relationship"
    }
    sheets = [
        (element.get("name", "Sheet"), targets.get(element.get(RELATIONSHIP_ID), ""))
        for element in (workbook.iter() if workbook is not None else ())
        if local(element.tag) == "sheet"
    ][:OFFICE_PARTS]
    shown = []
    for name, target in sheets:
        path = target.lstrip("/") if target.startswith("/") else f"xl/{target}"
        root = office_part(archive, str(PurePosixPath(path)))
        rows = []
        for row in root.iter() if root is not None else ():
            if local(row.tag) != "row":
                continue
            cells: dict[int, str] = {}
            for cell in row:
                if local(cell.tag) != "c":
                    continue
                kind = cell.get("t", "")
                value = next((inner.text or "" for inner in cell if local(inner.tag) == "v"), "")
                if kind == "s" and value.isdigit() and int(value) < len(shared):
                    value = shared[int(value)]
                elif kind == "inlineStr":
                    value = "".join(piece.text or "" for piece in cell.iter() if local(piece.tag) == "t")
                elif kind == "b":
                    value = "TRUE" if value == "1" else "FALSE"
                place = column(cell.get("r", "")) if cell.get("r") else len(cells)
                if 0 <= place < SHEET_COLUMNS:
                    cells[place] = value.replace("\t", " ").replace("\n", " ")
            if cells:
                rows.append("\t".join(cells.get(place, "") for place in range(max(cells) + 1)))
        shown.append(f"--- Sheet {name} ---\n" + "\n".join(rows))
    return "\n\n".join(shown)


OFFICE_READERS = {"docx": docx_text, "xlsx": xlsx_text, "pptx": pptx_text}


def office_text(data: bytes, office: str) -> Read:
    """An Office document's text, best effort (`BEST_EFFORT`).

    Raises:
        Unreadable: The archive breaks a bound of `opened`, or a part of it one of `office_part`.
    """
    with opened(data) as archive:
        text = OFFICE_READERS[office](archive)
    if not text.strip():
        return Read(NAMED[office], f"{BEST_EFFORT}\n\n[No text was found in it.]", "Found no text in it")
    return Read(NAMED[office], f"{BEST_EFFORT}\n\n{cut(text, 'The rest is not shown here.')}", "Read its text")


# Zip archives


class opened:
    """A zip archive read from bytes, refused where its directory breaks a bound, and closed on leaving."""

    def __init__(self, data: bytes) -> None:
        try:
            self.archive = zipfile.ZipFile(io.BytesIO(data))
        except (zipfile.BadZipFile, ValueError, OSError, EOFError) as error:
            raise Unreadable(f"it is not a zip archive that can be read: {error}") from None
        members = self.archive.infolist()
        total = sum(info.file_size for info in members)
        if len(members) > ZIP_MEMBERS or total > ZIP_TOTAL_BYTES:
            self.archive.close()
            raise Unreadable(
                f"its directory claims {len(members):,} members and {total:,} bytes unpacked, over the "
                f"{ZIP_MEMBERS:,} members and {ZIP_TOTAL_BYTES // (1024 * 1024 * 1024)} GB this reads: import it into "
                "an engine (engine_import) and look into it there with engine_exec"
            )

    def __enter__(self) -> zipfile.ZipFile:
        return self.archive

    def __exit__(self, *_: Any) -> None:
        self.archive.close()


def is_link(info: zipfile.ZipInfo) -> bool:
    """Whether a member is a symbolic link, as the Unix mode a zip records says."""
    return stat.S_ISLNK(info.external_attr >> 16)


def safe_path(path: str) -> bool:
    """Whether a path names a place inside an archive: relative, with no `..` and no drive or backslash."""
    if not path or path.startswith("/") or "\\" in path or re.match(r"[A-Za-z]:", path):
        return False
    return ".." not in PurePosixPath(path).parts


def member_bytes(archive: zipfile.ZipFile, info: zipfile.ZipInfo, limit: int) -> bytes:
    """A member's bytes, read into memory and never further than `limit`, whatever its header says it holds.

    Raises:
        Unreadable: The member holds more than `limit`, is encrypted, or cannot be unpacked.
    """
    try:
        with archive.open(info) as source:
            data = source.read(limit + 1)
    except (RuntimeError, NotImplementedError, zipfile.BadZipFile, zlib.error, EOFError, OSError) as error:
        raise Unreadable(f"{info.filename} cannot be unpacked here: {error}") from None
    if len(data) > limit:
        raise Unreadable(f"{info.filename} unpacks to more than {limit // (1024 * 1024)} MB")
    return data


def listing(data: bytes, nested: bool) -> Read:
    """What a zip archive holds: each member's size in bytes and its path, and the total.

    Raises:
        Unreadable: The archive cannot be read, or breaks a bound of `opened`.
    """
    with opened(data) as archive:
        members = archive.infolist()
    files = [info for info in members if not info.is_dir()]
    total = sum(info.file_size for info in files)
    lines = []
    for info in members[:LISTED_MEMBERS]:
        marks = []
        if info.is_dir():
            marks.append("folder")
        if is_link(info):
            marks.append("a link, not followed")
        if not safe_path(info.filename):
            marks.append("a name outside the archive, not read")
        elif info.filename.lower().endswith(".zip") and not info.is_dir():
            marks.append("an archive, listed but not opened further" if nested else "an archive: its path lists it")
        lines.append(f"{info.file_size:>12}  {info.filename}" + (f"  ({'; '.join(marks)})" if marks else ""))
    if len(members) > LISTED_MEMBERS:
        lines.append(f"[{len(members) - LISTED_MEMBERS:,} more members are not listed.]")
    folders = len(members) - len(files)
    head = (
        f"It holds {len(files):,} file{'s' if len(files) != 1 else ''}"
        + (f" and {folders:,} folder{'s' if folders != 1 else ''}" if folders else "")
        + f", {total:,} bytes unpacked. Bytes, then path:"
    )
    how = (
        "This archive is inside another, so nothing in it is opened here: import the outer one into an engine "
        "(engine_import) and unzip it there with engine_exec."
        if nested
        else "Read a file of it with library_read and its path. engine_import brings the archive itself into an "
        "engine, where engine_exec unzips it."
    )
    return Read(NAMED["zip"], "\n".join([head, *lines, "", how]), f"Listed {len(files):,} file{'s' if len(files) != 1 else ''}")


def read_member(data: bytes, path: str, pages: str | None) -> Read:
    """One member of a zip archive, by its path in the archive's directory, read by its own kind, one level deep.

    Raises:
        Unreadable: The path is outside the archive or names no member, the member is a folder, a link, or
            over `MEMBER_BYTES`, or reading it failed.
    """
    path = path.strip()
    if not safe_path(path):
        raise Unreadable(f"{path!r} is not a path inside the archive: a path has no root, no drive, and no '..'")
    with opened(data) as archive:
        info = next((one for one in archive.infolist() if one.filename == path), None)
        if info is None:
            raise Unreadable(f"the archive has no member {path!r}; list it to see what it holds")
        if info.is_dir():
            raise Unreadable(f"{path} is a folder; list the archive to see what is in it")
        if is_link(info):
            raise Unreadable(f"{path} is a link, which is not followed")
        if info.file_size > MEMBER_BYTES:
            raise Unreadable(
                f"{path} is {info.file_size:,} bytes, over the {MEMBER_BYTES // (1024 * 1024)} MB of a member this "
                "reads: import the archive into an engine (engine_import) and unzip it there"
            )
        inner = member_bytes(archive, info, MEMBER_BYTES)
    guessed = (mimetypes.guess_type(path)[0] or "").split("/")[0]
    return read(inner, path, mimetypes.guess_type(path)[0] or "", guessed, None, pages, nested=True)


# Any file


def described(data: bytes, name: str, content_type: str) -> str:
    """What a file this does not read is, by its signature, else its ending's type, else its content type."""
    return (
        signature(data)
        or (f"a file of type {mimetypes.guess_type(name)[0]}" if mimetypes.guess_type(name)[0] else None)
        or (f"a file of type {content_type}" if content_type and content_type != "application/octet-stream" else None)
        or f"a file whose kind is not known{f' (ending {ending(name)})' if PurePosixPath(name).suffix else ''}"
    )


def media_read(data: bytes, kind: str, nested: bool) -> Read:
    """A picture, a video, or a sound: a member's picture where it is an image, and how to look at it otherwise."""
    if kind == "image":
        if nested:
            try:
                return Read(NAMED["image"], "Its picture follows.", "Looked at it", picture_of(data, "image"))
            except NoPicture as reason:
                return Read(NAMED["image"], f"No picture could be made of it: {reason}", "Could not look at it")
        return Read(NAMED["image"], "library_look hands you its picture.", "Pointed to library_look")
    with holding(data) as folder:
        seconds = seconds_in(folder)
    played = f" of {seconds:.1f} seconds" if seconds > 0 else ""
    how = (
        "To see or hear it, import the archive into an engine (engine_import) and unzip it there."
        if nested
        else f"library_look hands you {'four frames of it on one sheet' if kind == 'video' else 'its waveform'}, and "
        "engine_import brings it into an engine."
    )
    return Read(f"{NAMED[kind]}{played}", how, "Pointed to library_look" if not nested else "Said what it is")


def read(
    data: bytes,
    name: str,
    content_type: str,
    kind: str,
    path: str | None = None,
    pages: str | None = None,
    nested: bool = False,
) -> Read:
    """What `library_read` hands the model of a file, or of the member of an archive that `path` names.

    `kind` is the library's kind of the file. `nested` is a member read out of
    an archive, whose own archives are listed and not opened.

    Raises:
        Unreadable: Why the file, or what was asked of it, could not be read, in words for the model.
    """
    sorted_as = category(data, name, content_type, kind)
    if path:
        if sorted_as not in ("zip", "docx", "xlsx", "pptx"):
            raise Unreadable(f"path names a file inside a zip archive, and this is {NAMED.get(sorted_as, 'not one')}")
        if nested:
            raise Unreadable(
                "this archive is inside another, so nothing in it is opened here: import the outer one into an "
                "engine (engine_import) and unzip it there with engine_exec"
            )
        return read_member(data, path, pages)
    if sorted_as == "text":
        whole = decoded(data)
        return Read(
            NAMED["text"],
            cut(whole, "The rest is not shown here; engine_import brings the whole file into an engine."),
            f"Read {len(whole):,} characters" if len(whole) <= TEXT_CHARACTERS else f"Read {TEXT_CHARACTERS:,} characters",
        )
    if sorted_as == "pdf":
        return pdf_text(data, pages)
    if sorted_as in OFFICE_READERS:
        return office_text(data, sorted_as)
    if sorted_as == "zip":
        return listing(data, nested)
    if sorted_as in ("image", "video", "audio"):
        return media_read(data, sorted_as, nested)
    how = (
        "Import the archive into an engine (engine_import), unzip it there with engine_exec, and open it in the app "
        "that reads it."
        if nested
        else "It is not text, so it is not read here: engine_import brings it into an engine, whose app opens it."
    )
    return Read(described(data, name, content_type), how, "Said what it is")
