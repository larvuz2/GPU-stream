# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# This file incorporates work covered by the following copyright and
# permission notice:
#
#   MIT License
#
#   Copyright (c) 2026 Bodila51
#
#   Permission is hereby granted, free of charge, to any person obtaining a copy
#   of this software and associated documentation files (the "Software"), to deal
#   in the Software without restriction, including without limitation the rights
#   to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
#   copies of the Software, and to permit persons to whom the Software is
#   furnished to do so, subject to the following conditions:
#
#   The above copyright notice and this permission notice shall be included in all
#   copies or substantial portions of the Software.
#
#   THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
#   IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
#   FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
#   AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
#   LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
#   OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
#   SOFTWARE.
"""Cut an explainer, 1920x1080 or 1080x1920: kept parts of a recording under a narration, with subtitles and titles.

    cutroom explainer --src footage.mp4 --segments "63.5-66.5,84-92@2,..." \\
        --lines narration/lines.json --voice narration/voice_warm.wav --out edits/name.mp4 \\
        [--title "How the map works" --title-start 0] [--tag "DEV DIARY"] \\
        [--title-words "THE@4.72,MAP@5.18,|GOT@5.66,BIGGER@5.92" --title-end 7.0] \\
        [--labels "NEW AREA@2-5;SECOND TRY@9-12"] [--speed-word SPEED] [--crop 0:0:1:0.93] \\
        [--vertical [--focus "0:0.3,10:0.7"]] \\
        [--music music.mp3 --music-gain 0.16] [--bed-gain 0.2] [--lang en] [--glimpse]

The form of a dev diary, a tutorial, a walkthrough: one calm voice over
screen footage, the dull stretches sped up and the point shown at speed.

- `--segments` are the parts of `--src` kept, in source seconds, in the order
  they play; `a-b@3` plays one at three times the speed and `@0.5` at half. A
  yellow badge ("3× SPEED") shows over every part that is sped up;
  `--speed-word` is the word on it, for a video in another language.
- `--labels` are more badges in the same style, each `TEXT@a-b` shown from
  second `a` to second `b` of the output. A badge that is on screen while
  another is takes the next row down, so none covers another.
- `--crop x:y:w:h` keeps that part of the source's picture, as fractions of
  its width and height (the form `cut --cam` takes), in even pixels, before
  the picture is fitted to the frame: a task bar, a menu bar, a burned-in
  label left out.
- `--lines` and `--voice` are what `narrate.py` wrote. Each line becomes
  sentence subtitles at the bottom, raised to clear an interface's lower
  edge: one sentence at a time, at most 84 characters, on two lines, each
  shown for a share of the line's time in proportion to its length.
- `--title` is a small title at the top left for 4.6 s from `--title-start`,
  with `--tag` on a colored label above it. Both are off unless given.
- `--title-words` throws a headline at the screen word by word, large and
  centered, each word slamming in at its own second (the second the voice
  says it, which `words.py` reads off the narration), all fading together at
  `--title-end`. `|` before a word starts a new line. The subtitle of the
  line the headline repeats is left out.
- `--music` loops under everything, faded in and out, and ducks further
  whenever the voice speaks; the footage's own sound stays as a quiet bed.

`--vertical` lays the same explainer out for a phone, 1080x1920, with the
same sound: a 4:5 window of the picture, 1080x1350 with its top at y 285,
over a blurred, darkened copy of the picture filling the frame (the window
and the fill of `cut --layout focus`, which this calls). The window is as
tall as the picture and four fifths of that wide, or the picture's whole
width where it is narrower. `--focus` keyframes, `t:cx` in output seconds and
a fraction of the width as `cut --focus` takes them, say where its center is,
gliding between them and holding outside them, the middle by default; the
window never leaves the picture. The window sits 285 px from either end, so
two rows of badges have room above it (a third lies over its top edge) and
two lines of subtitles under it; the
small title and its tag sit in the window's top left corner and the
headline across its middle. Every other option means what it means for the
horizontal one, so a vertical is the horizontal's command with `--vertical`
and another `--out`. Each frame's numbers are one row of `FRAMES`.

The headline is laid out here, with Pillow measuring Inter Black, since
each word is its own subtitle event at its own place. libass draws that face
at 0.828 of the advance width Pillow reports at the same size, which is the
ratio of the font's em to its ascent plus descent, and was measured.

The finished file is listened to for swears by two speech models, and the
script exits with status 1 if any is heard.

`--glimpse` makes the same explainer small and quick, to be judged before the
cut is made: the picture at half its size from the quickest encoder, written
beside `--out` as `<name>-glimpse.mp4` with its own subtitles, its joined
parts not kept, and not listened to.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, NamedTuple, Sequence

from common import (
    GLIMPSE_ENCODER,
    INTER_BLACK,
    MUSIC_GAIN,
    glimpse_of,
    glimpsed,
    hold_peak,
    subtitles_path,
    video_stream,
)
from cut import (
    JOINED_ENCODER,
    Segment,
    FOCUS_H,
    H,
    box_crop,
    concat_segments,
    esc,
    focus_keys,
    parse_segments,
    ts,
    video_filter,
)

# libass's width of Inter Black over Pillow's advance width at the same size
LIBASS_WIDTH = 0.828
# The top of the vertical's 4:5 window, which leaves the same room above it as under it
WINDOW_Y = (H - FOCUS_H) // 2

Chunk = tuple[float, float, str]
Badge = tuple[float, float, str]


class Frame(NamedTuple):
    """Where an explainer's text sits on one shape of frame, in that frame's pixels.

    The subtitles have a size, an alignment (2 hangs them from the bottom
    margin, 8 from the top), side margins, and a vertical margin; a chunk of
    them is at most `max_chars` long and takes two lines past `wrap`
    characters. The tag and the small title start at `text_left`, their tops
    at `tag_v` and `title_v`. The headline's middle is at `big_y`, its lines
    no wider than `big_max_w`. The badges' first row has its top at
    `badge_v`, and each further row is 2.4 times `badge_size` lower.
    """

    w: int
    h: int
    sub_size: int
    sub_align: int
    sub_side: int
    sub_v: int
    max_chars: int
    wrap: int
    text_left: int
    tag_v: int
    title_v: int
    title_size: int
    big_size: int
    big_y: int
    big_max_w: int
    badge_size: int
    badge_v: int


FRAMES = {
    "horizontal": Frame(
        w=1920,
        h=1080,
        sub_size=46,
        sub_align=2,
        sub_side=200,
        sub_v=150,
        max_chars=84,
        wrap=46,
        text_left=150,
        tag_v=190,
        title_v=246,
        title_size=58,
        big_size=232,
        big_y=470,
        big_max_w=1760,
        badge_size=30,
        badge_v=110,
    ),
    "vertical": Frame(
        w=1080,
        h=1920,
        sub_size=50,
        sub_align=8,
        sub_side=60,
        sub_v=WINDOW_Y + FOCUS_H + 28,
        max_chars=68,
        wrap=34,
        text_left=60,
        tag_v=WINDOW_Y + 36,
        title_v=WINDOW_Y + 92,
        title_size=52,
        big_size=150,
        big_y=WINDOW_Y + FOCUS_H // 2,
        big_max_w=960,
        badge_size=40,
        badge_v=92,
    ),
}


def chunks(text: str, a: float, b: float, max_chars: int = 84) -> list[Chunk]:
    """A narration line as subtitle chunks: by sentence, then by words, each timed by its length."""
    parts = [p for p in re.split(r"(?<=[.?!:])\s+", text.strip()) if p]
    out = []
    for part in parts:
        while len(part) > max_chars:
            cut = part.rfind(" ", 0, max_chars)
            out.append(part[:cut])
            part = part[cut + 1 :]
        out.append(part)
    total = sum(len(x) for x in out) or 1
    at, timed = a, []
    for part in out:
        length = (b - a) * len(part) / total
        timed.append((at, at + length, part))
        at += length
    return timed


def wrap2(text: str, width: int = 46) -> str:
    """Text over `width` characters broken into two lines of about equal length, at a space."""
    if len(text) <= width:
        return text
    mid = len(text) // 2
    left, right = text.rfind(" ", 0, mid + 6), text.find(" ", mid - 6)
    cut = left if left > 0 and (right < 0 or mid - left <= right - mid) else right
    return text[:cut] + "\\N" + text[cut + 1 :] if cut > 0 else text


def parse_title_words(spec: str) -> list[tuple[str, float, bool]]:
    """`"THE@4.7,|MAP@5.2"` as (word, second, starts a new line) for each word."""
    out = []
    for item in (x.strip() for x in spec.split(",") if x.strip()):
        word, _, at = item.rpartition("@")
        out.append((word.lstrip("|"), float(at), word.startswith("|")))
    return out


def parse_labels(spec: str) -> list[Badge]:
    """`"NEW AREA@2-5;SECOND TRY@9-12"` as (start, end, text) for each label, in output seconds.

    An argparse type: an item that is not `TEXT@a-b` with `a` before `b` is
    refused by name.
    """
    out = []
    for item in (x.strip() for x in spec.split(";") if x.strip()):
        text, _, span = item.rpartition("@")
        try:
            a, b = (float(x) for x in span.split("-"))
        except ValueError:
            a = b = 0.0
        if not text.strip() or b <= a:
            raise argparse.ArgumentTypeError(
                f"{item!r} is not TEXT@a-b, output seconds with a before b"
            )
        out.append((a, b, text.strip()))
    return out


def parse_crop(spec: str) -> str:
    """A `--crop` argument, `x:y:w:h` fractions of a box inside the picture, checked and returned as given.

    An argparse type: anything else is refused by name.
    """
    try:
        x, y, w, h = (float(v) for v in spec.split(":"))
    except ValueError:
        x = y = w = h = -1.0
    if min(x, y) < 0 or w <= 0 or h <= 0 or x + w > 1 or y + h > 1:
        raise argparse.ArgumentTypeError(
            f"{spec!r} is not x:y:w:h, fractions of a box inside the picture"
        )
    return spec


def badge_rows(badges: Sequence[Badge]) -> list[int]:
    """The row each badge takes: the first one that no badge before it holds while it is on screen."""
    rows: list[int] = []
    for index, (a, b, _) in enumerate(badges):
        taken = {
            rows[j] for j, (c, d, _) in enumerate(badges[:index]) if c < b and a < d
        }
        rows.append(next(row for row in range(len(badges)) if row not in taken))
    return rows


def big_words(
    spec: str, end: float, frame: Frame = FRAMES["horizontal"]
) -> tuple[list[str], float]:
    """The headline's subtitle events, one per word, and the second the first word lands.

    The words are laid out centered over lines no wider than the frame's
    `big_max_w`, around its height `big_y`. Each slams in at its own second
    (165% and tilted, through 96%, to 100% in 230 ms) and all fade out
    together at `end`.
    """
    from PIL import ImageFont

    words = parse_title_words(spec)
    size = frame.big_size
    try:
        font = ImageFont.truetype(INTER_BLACK, size)
    except OSError:
        font = ImageFont.load_default()
    space = font.getlength(" ") * LIBASS_WIDTH
    lines: list[tuple[list[tuple[str, float, float]], float]] = []
    current: list[tuple[str, float, float]] = []
    width = 0.0
    for word, at, new_line in words:
        length = font.getlength(word) * LIBASS_WIDTH
        if current and (new_line or width + space + length > frame.big_max_w):
            lines.append((current, width))
            current, width = [], 0.0
        width = width + (space if current else 0) + length
        current.append((word, at, length))
    if current:
        lines.append((current, width))
    line_height = size * 1.05
    top = frame.big_y - line_height * (len(lines) - 1) / 2
    events = []
    for index, (line, line_width) in enumerate(lines):
        x = frame.w / 2 - line_width / 2
        for word, at, length in line:
            cx, cy = x + length / 2, top + index * line_height
            events.append(
                f"Dialogue: 3,{ts(at)},{ts(end)},Big,,0,0,0,,{{\\an5\\pos({cx:.0f},{cy:.0f})\\fad(40,220)"
                f"\\fscx165\\fscy165\\frz-6\\t(0,140,\\fscx96\\fscy96\\frz1)\\t(140,230,\\fscx100\\fscy100\\frz0)}}{esc(word)}"
            )
            x += length + space
    return events, (min(at for _, at, _ in words) if words else 0.0)


def build_ass(
    lines: list[list[Any]],
    title: str,
    tag: str,
    fast: list[tuple[float, float, float]],
    t0: float = 0.0,
    words: str = "",
    words_end: float = 0.0,
    labels: Sequence[Badge] = (),
    speed_word: str = "SPEED",
    frame: Frame = FRAMES["horizontal"],
) -> str:
    """The explainer's subtitle file: sentence subtitles, the tag and title, the headline, and the badges.

    `fast` is (start, end, speed) for each sped-up stretch of the output,
    badged `3× SPEED` with `speed_word` as the word, and `labels` are
    (start, end, text) badges besides; each badge takes the row
    `badge_rows` gives it. A narration line that starts within the
    headline's time, from 0.8 s before its first word, gets no subtitle: the
    headline already says it. `frame` places everything (`FRAMES`).
    """
    f = frame
    outline = round(14 * f.big_size / 232)
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {f.w}
PlayResY: {f.h}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Inter SemiBold,{f.sub_size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,0,0,0,0,100,100,0,0,3,14,0,{f.sub_align},{f.sub_side},{f.sub_side},{f.sub_v},1
Style: Tag,Inter ExtraBold,30,&H00FFFFFF,&H00FFFFFF,&H007F45E8,&H007F45E8,-1,0,0,0,100,100,2,0,3,12,0,7,{f.text_left},64,{f.tag_v},1
Style: Title,Inter Black,{f.title_size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,3,16,0,7,{f.text_left},64,{f.title_v},1
Style: Big,Inter Black,{f.big_size},&H0042C5F4,&H0042C5F4,&H0014233B,&HA0000000,0,0,0,0,100,100,0,0,1,{outline},{outline * 4 // 7},5,40,40,0,1
Style: Badge,Inter ExtraBold,{f.badge_size},&H00000000,&H00000000,&H0000E5FF,&H0000E5FF,-1,0,0,0,100,100,2,0,3,10,0,8,64,64,{f.badge_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    words_start = None
    if words:
        headline, words_start = big_words(words, words_end, f)
        events += headline
    for a, b, text, *_ in lines:
        if words_start is not None and words_start - 0.8 <= a <= words_end:
            continue
        for start, end, chunk in chunks(text, a, b, f.max_chars):
            events.append(
                f"Dialogue: 0,{ts(start)},{ts(end)},Sub,,0,0,0,,{{\\fad(80,80)}}{wrap2(esc(chunk), f.wrap)}"
            )
    if tag:
        events.append(
            f"Dialogue: 1,{ts(t0)},{ts(t0 + 4.6)},Tag,,0,0,0,,{{\\fad(150,250)}}{esc(tag)}"
        )
    if title:
        events.append(
            f"Dialogue: 1,{ts(t0)},{ts(t0 + 4.6)},Title,,0,0,0,,{{\\fad(150,250)}}{esc(title)}"
        )
    badges = [(a, b, f"{speed:g}× {speed_word}") for a, b, speed in fast]
    badges += list(labels)
    for (a, b, text), row in zip(badges, badge_rows(badges)):
        margin = f.badge_v + round(row * f.badge_size * 2.4)
        events.append(f"Dialogue: 1,{ts(a)},{ts(b)},Badge,,0,0,{margin},,{esc(text)}")
    return header + "\n".join(events) + "\n"


def fast_parts(segs: list[Segment]) -> tuple[list[tuple[float, float, float]], float]:
    """The sped-up stretches of the output as (start, end, speed), and the output's whole length."""
    fast, at = [], 0.0
    for a, b, speed in segs:
        length = (b - a) / speed
        if speed > 1:
            fast.append((round(at, 2), round(at + length, 2), speed))
        at += length
    return fast, at


def picture_graph(
    ass: str | Path, crop: str = "", vertical: bool = False, focus: str | None = None
) -> str:
    """The picture's filter graph, from the joined footage `[0:v]` to `[vo]` with the subtitles burned in.

    `crop` is a `crop` filter applied first (`box_crop`). The horizontal fits
    the picture inside 1920x1080; the vertical is `cut.py`'s focus layout
    with its window's top at `WINDOW_Y`, so the window, its `focus`
    keyframes, and the blurred fill behind it are the ones `cut` draws.
    """
    source, pre = "[0:v]", ""
    if crop:
        source, pre = "[kept]", f"[0:v]{crop}[kept];"
    if vertical:
        return pre + video_filter(
            "focus", "", ass, inp=source, focus=focus, focus_y=WINDOW_Y
        )
    w, h = FRAMES["horizontal"].w, FRAMES["horizontal"].h
    return pre + (
        f"{source}scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,"
        f"subtitles='{subtitles_path(ass)}'[vo]"
    )


def audio_graph(bed_gain: float, music_gain: float | None, total: float) -> str:
    """The sound's filter graph, ending in `[ao]` at -14 LUFS: the footage as a bed, the voice, and music if any.

    Input 0 is the joined footage and 1 the voice; with `music_gain`, input
    2 is the music, looped by the caller. The music is faded in over 1.2 s
    and out over the last 1.8 s, and pushed down by a compressor keyed by the
    voice whenever it speaks.
    """
    graph = f"[0:a]volume={bed_gain}[bed];[1:a]apad[vox];"
    if music_gain is None:
        return (
            graph
            + "[bed][vox]amix=inputs=2:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11[ao]"
        )
    return graph + (
        f"[vox]asplit[vox][key];[2:a]aresample=48000,volume={music_gain},afade=t=in:d=1.2,"
        f"afade=t=out:st={max(0, total - 1.8):.2f}:d=1.8[mus];"
        f"[mus][key]sidechaincompress=threshold=0.015:ratio=5:attack=40:release=450[md];"
        f"[bed][vox][md]amix=inputs=3:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11[ao]"
    )


def main() -> None:
    """Join the parts, burn the text, mix the sound, and listen to the result."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--src", required=True)
    ap.add_argument("--segments", required=True)
    ap.add_argument("--lines", required=True)
    ap.add_argument("--voice", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument(
        "--title", default="", help="a small title at the top left for 4.6 s"
    )
    ap.add_argument("--title-start", type=float, default=0.0)
    ap.add_argument(
        "--tag", default="", help='a label above the title, such as "DEV DIARY"'
    )
    ap.add_argument(
        "--bed-gain", type=float, default=0.2, help="volume of the footage's own sound"
    )
    ap.add_argument("--lang", default="en")
    ap.add_argument(
        "--title-words",
        default="",
        help='a large centered headline thrown word by word: "THE@4.72,MAP@5.18,..."',
    )
    ap.add_argument("--title-end", type=float, default=0.0)
    ap.add_argument(
        "--labels",
        type=parse_labels,
        default=[],
        help='badges in the speed badge\'s style, "TEXT@a-b;TEXT@a-b" in output seconds',
    )
    ap.add_argument(
        "--speed-word",
        default="SPEED",
        help='the word on the speed badge, "3× SPEED" by default',
    )
    ap.add_argument(
        "--crop",
        type=parse_crop,
        default=None,
        help="x:y:w:h fractions of the source's picture to keep, such as 0:0:1:0.93",
    )
    ap.add_argument(
        "--vertical",
        action="store_true",
        help="1080x1920 for a phone: a 4:5 window over a blurred fill, the same sound",
    )
    ap.add_argument(
        "--focus",
        type=focus_keys,
        default=None,
        help='with --vertical, the window\'s center: "t:cx,..." output seconds : fraction of the width',
    )
    ap.add_argument(
        "--music",
        default="",
        help="music kept under the voice and ducked while it speaks",
    )
    ap.add_argument("--music-gain", type=float, default=MUSIC_GAIN)
    ap.add_argument(
        "--glimpse",
        action="store_true",
        help="a small quick copy to judge first: half size, no swear check, named <name>-glimpse",
    )
    a = ap.parse_args()
    if a.focus and not a.vertical:
        sys.exit("--focus works with --vertical")
    out = glimpse_of(a.out) if a.glimpse else Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    segs = parse_segments(a.segments)
    joined = concat_segments(
        a.src,
        segs,
        out.with_suffix(".src.mp4"),
        GLIMPSE_ENCODER if a.glimpse else JOINED_ENCODER,
    )
    crop = ""
    if a.crop:
        stream = video_stream(joined) or {}
        crop = box_crop(a.crop, (int(stream["width"]), int(stream["height"])))
    fast, total = fast_parts(segs)
    lines = json.loads(Path(a.lines).read_text(encoding="utf-8"))
    ass = out.with_suffix(".ass")
    ass.write_text(
        build_ass(
            lines,
            a.title,
            a.tag,
            fast,
            a.title_start,
            a.title_words,
            a.title_end,
            a.labels,
            a.speed_word,
            FRAMES["vertical" if a.vertical else "horizontal"],
        ),
        encoding="utf-8",
    )
    inputs = ["-i", str(joined), "-i", a.voice]
    if a.music:
        inputs += ["-stream_loop", "-1", "-i", a.music]
    graph = (
        picture_graph(ass, crop, a.vertical, a.focus)
        + ";"
        + audio_graph(a.bed_gain, a.music_gain if a.music else None, total)
    )
    if a.glimpse:
        graph = glimpsed(graph)
    cmd = ["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", graph]
    cmd += ["-map", "[vo]", "-map", "[ao]"]
    cmd += (
        GLIMPSE_ENCODER
        if a.glimpse
        else [
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "19",
            "-pix_fmt",
            "yuv420p",
        ]
    )
    cmd += ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart"]
    subprocess.run([*cmd, str(out)], check=True)
    if a.glimpse:
        joined.unlink()
        print(f"{out} {total:.1f}s, fast parts {fast}, a glimpse: not listened to")
        return
    hold_peak(out, "192k")
    from clean import heard_bad

    left = heard_bad(out, language=a.lang) + heard_bad(
        out, model_name="small", language=a.lang
    )
    heard = [word for _, _, word in left] or "none"
    print(f"{out} {total:.1f}s, fast parts {fast}, swears heard: {heard}")
    if left:
        sys.exit(1)


if __name__ == "__main__":
    main()
