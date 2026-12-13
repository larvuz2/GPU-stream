# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Tests of the Cut Room scripts' own logic: what they compute before FFmpeg or a speech model is asked anything.

Timelines, caption grouping, layouts of text, filter graphs, the parsing of
what FFmpeg prints, the key, and the bit rate that fits a size. Nothing here
runs FFmpeg or loads a model: what those do with what the scripts hand them
is proven on a running engine, by the recipes of `moody/skills/cutroom`.

The scripts import one another by name, as they do where `cutroom` runs
them, so `conftest.py` puts their folder on the path. NumPy and Pillow are
needed for the scripts that use them; a machine without one skips those
tests, saying which is missing. Run with `pytest addons/modal/cutroom`.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

import check
import common
import cut
import explainer
import fit
import join
import narrate
import pytest
import sheet
import translate

EBUR128 = """
[Parsed_ebur128_1 @ 0x55] t: 2.9 TARGET:-23 LUFS M: -13.1 S: -14.0 I: -14.9 LUFS LRA: 1.0 LU
[Parsed_volumedetect_0 @ 0x55] mean_volume: -16.5 dB
[Parsed_volumedetect_0 @ 0x55] max_volume: -0.6 dB
[Parsed_ebur128_1 @ 0x55] Summary:

  Integrated loudness:
    I:         -13.0 LUFS
    Threshold: -23.3 LUFS

  Loudness range:
    LRA:         4.1 LU
    Threshold: -33.3 LUFS
    LRA low:   -16.4 LUFS
    LRA high:  -12.3 LUFS

  True peak:
    Peak:       -0.6 dBFS
"""


def words(*items: tuple[str, float, float]) -> list[dict]:
    """Transcript words from (word, start, end)."""
    return [{"w": w, "s": s, "e": e} for w, s, e in items]


def events(ass: str, style: str) -> list[str]:
    """The text of a subtitle file's events of one style, without their override tags."""
    import re

    lines = [
        line
        for line in ass.splitlines()
        if line.startswith("Dialogue:") and f",{style}," in line
    ]
    return [re.sub(r"\{[^}]*\}", "", line.split(",", 9)[-1]) for line in lines]


def test_segments_are_source_seconds_each_with_a_speed():
    assert cut.parse_segments("12-20, 7.3-9.3@0.5,0-9@3") == [
        (12, 20, 1.0),
        (7.3, 9.3, 0.5),
        (0, 9, 3.0),
    ]
    assert cut.parse_segments("") == []


def test_words_move_onto_the_timeline_the_kept_parts_make():
    spoken = words(
        ("skipped", 1.0, 1.4),
        ("slow", 10.0, 10.5),
        ("fast", 22.0, 23.0),
        ("late", 23.9, 24.6),
    )
    moved, total = cut.remap_words(spoken, [(20.0, 24.0, 2.0), (10.0, 11.0, 0.5)])
    assert total == pytest.approx(4.0)
    assert [(w["w"], w["s"], w["e"]) for w in moved] == [
        ("fast", 1.0, 1.5),
        ("late", 1.95, 2.0),
        ("slow", 2.0, 3.0),
    ], (
        "a part played at twice the speed halves its words' times, a word is cut off where its part ends, and a "
        "word outside every part is gone"
    )


def test_caption_lines_become_words_spread_over_each_lines_time():
    spread = cut.lines_to_words([[2.0, 4.0, "one two", "8FE6FF"], [5.0, 5.5, "three"]])
    assert [(w["w"], w["s"], w["e"], w.get("c")) for w in spread] == [
        ("one", 2.0, 3.0, "8FE6FF"),
        ("two", 3.0, 4.0, "8FE6FF"),
        ("three", 5.0, 5.5, None),
    ]


def test_captions_show_three_words_at_a_time_with_the_spoken_one_highlighted_and_swears_left_out():
    spoken = words(
        ("Wait,", 0.0, 0.3),
        ("what", 0.9, 1.1),
        ("is", 1.1, 1.2),
        ("that", 1.2, 1.4),
        ("shit?", 1.4, 1.7),
    )
    ass = cut.build_ass(spoken, 0.0, 5.0, "A hook", 1380, font="Inter Black")
    shown = events(ass, "Cap")
    assert shown == ["WAIT,", "WHAT IS THAT…?", "WHAT IS THAT…?", "WHAT IS THAT…?"], (
        "punctuation ends a group, a group has three words at most, each word of a group is one event, and a swear "
        "is dropped with its punctuation kept"
    )
    highlighted = [line for line in ass.splitlines() if ",Cap," in line]
    assert (
        highlighted[1].count("\\c&H0000E5FF&") == 1
        and "{\\c&H0000E5FF&}WHAT" in highlighted[1]
    )
    assert "{\\c&H0000E5FF&}IS" in highlighted[2]
    assert (
        events(ass, "Hook") == ["A hook"]
        and "Inter Black" in ass
        and "Arial Black" not in ass
    )


def test_a_hook_stays_for_the_whole_clip_when_its_seconds_are_zero_and_a_title_replaces_it():
    whole = cut.build_ass([], 10.0, 25.0, "Stay", 1420, hook_secs=0, font="Inter Black")
    assert "Dialogue: 1,0:00:00.00,0:00:15.00,Hook" in whole
    titled = cut.build_ass(
        [],
        0.0,
        9.0,
        "Hook",
        1560,
        title=("box", "A TITLE on the seam", 730, 0),
        font="Inter Black",
    )
    assert (
        events(titled, "TitleBox") == ["A TITLE on the seam"]
        and events(titled, "Hook") == []
    )


def test_the_focus_window_glides_between_keyframes_and_holds_outside_them():
    expression = cut.focus_x("0:0.5,4:0.62", "W").replace("\\,", ",")
    assert (
        expression.startswith("max(0,min(iw-W,")
        and "if(lt(t,0.0),(iw*0.5000-W/2)," in expression
    )
    assert "(iw*0.5000-W/2)+((iw*0.6200-W/2)-(iw*0.5000-W/2))*(t-0.0)/4.0" in expression
    assert cut.focus_x("0:0.5,4:0.62", "W").count(",") == cut.focus_x(
        "0:0.5,4:0.62", "W"
    ).count("\\,"), "every comma is escaped, or the filter graph ends at it"


def test_focus_keyframes_that_are_not_seconds_and_fractions_are_refused_before_a_cut():
    assert cut.focus_keys("0:0.3,8:0.7") == "0:0.3,8:0.7"
    for refused in ("left", "0:0.3,8", "0-0.3"):
        with pytest.raises(argparse.ArgumentTypeError, match="t:cx"):
            cut.focus_keys(refused)


def test_a_picture_of_any_shape_is_scaled_to_cover_the_frame():
    """FFmpeg's own reading of `COVER`: the size `scale` makes of a picture, which `crop` then needs to hold the frame."""
    scale = cut.COVER.split(",crop=")[0].removeprefix("scale=").replace("\\,", ",")

    def scaled(iw: int, ih: int) -> tuple[float, float]:
        names = {
            "iw": iw,
            "ih": ih,
            "gte": lambda a, b: a >= b,
            "iff": lambda c, a, b: a if c else b,
        }
        w, h = (eval(part.replace("if(", "iff("), names) for part in scale.split(":"))
        return (iw * h / ih, h) if w < 0 else (w, ih * w / iw)

    for iw, ih in ((1920, 1080), (1080, 1920), (886, 1920), (500, 1080), (1000, 486)):
        w, h = scaled(iw, ih)
        assert w >= cut.W - 1 and h >= cut.H - 1 and (w == cut.W or h == cut.H), (
            iw,
            ih,
        )
    assert all(
        f"]{cut.COVER}" in cut.video_filter(layout, "", "c.ass")
        for layout in ("fill", "blur", "focus")
    )


def test_text_wraps_at_spaces_and_timestamps_are_in_centiseconds():
    assert cut.wrap("This fractal never ENDS", 22) == ["This fractal never", "ENDS"]
    assert cut.ts(3725.5) == "1:02:05.50" and cut.ts(-1) == "0:00:00.00"
    assert cut.esc("a{b}\\c\nd") == "a(b)c d"


def test_a_layouts_filter_graph_ends_in_the_captioned_picture():
    graph = cut.video_filter("focus", "", "jobs/a b/clip.ass", focus="0:0.4")
    assert graph.endswith(";[v]fps=30,subtitles='jobs/a b/clip.ass'[vo]")
    assert (
        f"scale=if(gte(iw+2\\,ih*0.8)\\,{cut.W}\\,ceil(iw*{cut.FOCUS_H}/ih/2)*2):{cut.FOCUS_H}"
        in graph
        and f"overlay=(W-w)/2:{cut.FOCUS_Y}[v]" in graph
    ), (
        "a 4:5 window fills the frame's width, a narrower picture keeps its shape, centered"
    )
    trimmed = cut.video_filter("blur", "", "c.ass", trim_bottom=0.15)
    assert trimmed.startswith("[0:v]crop=iw:floor(ih*0.850/2)*2:0:0[trim];[trim]split")


def test_a_glimpse_is_the_finished_picture_at_half_its_size_named_beside_the_cut():
    graph = cut.video_filter("fill", "auto", "clip.ass")
    small = common.glimpsed(graph + ";[0:a]volume=1[ao]")
    assert small.count("[vo]") == 1 and small.endswith(";[full]scale=iw/2:ih/2[vo]"), (
        "the picture is scaled last, once"
    )
    assert graph.replace("[vo]", "[full]") in small, (
        "what draws the picture is unchanged, captions included"
    )
    assert "[0:a]volume=1[ao]" in small, "the sound is untouched"
    assert common.glimpse_of("edits/launch.mp4") == Path("edits/launch-glimpse.mp4")


def test_an_explainers_subtitles_are_sentences_timed_by_their_length():
    parts = explainer.chunks(
        "One short. A second sentence, three times as long as it.", 0.0, 8.0
    )
    assert [text for _, _, text in parts] == [
        "One short.",
        "A second sentence, three times as long as it.",
    ]
    assert parts[0][1] == pytest.approx(parts[1][0]) and parts[1][1] == pytest.approx(
        8.0
    )
    assert parts[0][1] < 2.0, "a sentence gets time in proportion to its length"
    long = explainer.chunks("word " * 40, 0.0, 10.0)
    assert len(long) > 1 and all(len(text) <= 84 for _, _, text in long)
    assert explainer.wrap2("short") == "short"
    assert (
        explainer.wrap2("The test pattern plays at three times the speed.").count("\\N")
        == 1
    )


def test_a_headline_is_words_each_at_its_second_with_a_bar_starting_a_line():
    assert explainer.parse_title_words("THE@4.72, MAP@5.18,|GOT@5.66") == [
        ("THE", 4.72, False),
        ("MAP", 5.18, False),
        ("GOT", 5.66, True),
    ]


def test_sped_up_parts_are_badged_at_their_place_in_the_output():
    fast, total = explainer.fast_parts(
        [(32.0, 36.0, 1.0), (0.0, 19.0, 4.0), (20.0, 26.0, 4.0), (40.0, 41.0, 0.5)]
    )
    assert fast == [(4.0, 8.75, 4.0), (8.75, 10.25, 4.0)] and total == pytest.approx(
        12.25
    ), "a part at half speed is longer in the output and gets no badge"


def test_an_explainer_leaves_out_the_subtitle_its_headline_already_says():
    pytest.importorskip("PIL", reason="Pillow lays out the headline")
    lines = [
        [4.2, 6.4, "This week, the map got bigger."],
        [7.2, 9.0, "We animated a new attack."],
    ]
    ass = explainer.build_ass(
        lines,
        "",
        "",
        [(0.0, 3.0, 3.0)],
        words="THE@4.7,MAP@5.2,|GOT@5.6,BIGGER@5.9",
        words_end=7.0,
    )
    assert events(ass, "Sub") == ["We animated a new attack."]
    assert events(ass, "Big") == ["THE", "MAP", "GOT", "BIGGER"] and events(
        ass, "Badge"
    ) == ["3× SPEED"]
    assert events(ass, "Tag") == [] and events(ass, "Title") == [], (
        "the tag and the small title are off unless given"
    )
    big = [line for line in ass.splitlines() if ",Big," in line]
    heights = [line.split("\\pos(")[1].split(")")[0].split(",")[1] for line in big]
    assert heights[0] == heights[1] != heights[2] == heights[3], (
        "the bar starts the second line"
    )
    assert all(",0:00:07.00,Big" in line for line in big), (
        "every word leaves at the headline's end"
    )


def badge_events(ass: str) -> list[tuple[str, str, int, str]]:
    """Each badge of a subtitle file as (start, end, top margin, text)."""
    out = []
    for line in ass.splitlines():
        if line.startswith("Dialogue:") and ",Badge," in line:
            fields = line.split(",", 9)
            out.append((fields[1], fields[2], int(fields[7]), fields[9]))
    return out


def test_labels_land_at_their_seconds_and_clear_the_speed_badge():
    labels = explainer.parse_labels("FIRST LOOK@2-6; LATER@9.5-12")
    assert labels == [(2.0, 6.0, "FIRST LOOK"), (9.5, 12.0, "LATER")]
    for refused in ("BACKWARDS@6-2", "NO SECONDS", "@2-5"):
        with pytest.raises(argparse.ArgumentTypeError, match="TEXT@a-b"):
            explainer.parse_labels(refused)
    badges = badge_events(
        explainer.build_ass([], "", "", [(4.0, 8.0, 3.0)], labels=labels)
    )
    speed, first, later = badges
    assert (first[0], first[1], later[0], later[1]) == (
        "0:00:02.00",
        "0:00:06.00",
        "0:00:09.50",
        "0:00:12.00",
    )
    assert first[2] > speed[2], "a label on screen with the speed badge sits below it"
    assert later[2] == speed[2], "a label on its own takes the top row"


def test_the_speed_word_is_what_the_badge_reads():
    ass = explainer.build_ass([], "", "", [(0.0, 3.0, 3.0)], speed_word="VELOCIDAD")
    assert [text for *_, text in badge_events(ass)] == ["3× VELOCIDAD"]


def test_a_crop_is_fractions_turned_into_even_pixels():
    assert cut.box_crop("0:0:1:0.93", (1920, 1080)) == "crop=1920:1004:0:0"
    w, h, x, y = (
        int(v) for v in cut.box_crop("0.1:0.05:0.5:0.5", (1366, 767))[5:].split(":")
    )
    assert all(v % 2 == 0 for v in (w, h, x, y)) and x + w <= 1366 and y + h <= 767
    assert explainer.parse_crop("0:0:1:0.93") == "0:0:1:0.93"
    for outside in ("0.5:0:0.6:1", "0:0:0:1", "-0.1:0:0.5:0.5", "half"):
        with pytest.raises(argparse.ArgumentTypeError, match="x:y:w:h"):
            explainer.parse_crop(outside)
    with pytest.raises(SystemExit, match="keeps nothing"):
        cut.box_crop("0:0:0.001:0.001", (1920, 1080))


def window_left(graph: str, iw: int, ih: int, t: float) -> tuple[float, float]:
    """The vertical's window as (left edge, width) in a picture `iw` by `ih` at output second `t`, as FFmpeg reads the graph."""
    crop = graph.split("[b]crop=", 1)[1].split(",scale=", 1)[0].replace("\\,", ",")
    width, _, left, _ = crop.split(":")
    names = {
        "iw": iw,
        "ih": ih,
        "t": t,
        "floor": lambda v: float(int(v)),
        "lt": lambda a, b: a < b,
        "iff": lambda c, a, b: a if c else b,
    }

    def evaluate(text: str) -> float:
        return eval(text.replace("if(", "iff("), names)

    return evaluate(left), evaluate(width)


def test_the_verticals_window_follows_the_focus_and_stays_inside_the_picture():
    graph = explainer.picture_graph(
        "v.ass", "crop=1920:1004:0:0", vertical=True, focus="0:0.3,10:0.7"
    )
    assert graph.startswith("[0:v]crop=1920:1004:0:0[kept];[kept]split"), (
        "the crop comes first, so the window is taken from what is kept"
    )
    assert f"overlay=(W-w)/2:{explainer.WINDOW_Y}[v]" in graph
    lefts = [window_left(graph, 1920, 1004, t)[0] for t in (-1, 0, 5, 10, 30)]
    assert window_left(graph, 1920, 1004, 0)[1] == 802, "four fifths of the height"
    assert lefts[0] == lefts[1] < lefts[2] < lefts[3] == lefts[4], (
        "it glides between the keyframes and holds outside them"
    )
    assert lefts[1] + 401 == pytest.approx(1920 * 0.3)
    edges = explainer.picture_graph("v.ass", vertical=True, focus="0:0.01,4:0.99")
    assert window_left(edges, 1920, 1080, 0)[0] == 0
    left, width = window_left(edges, 1920, 1080, 4)
    assert left + width == 1920, "the window never leaves the picture"
    assert window_left(edges, 600, 1080, 2) == (0, 600), (
        "a picture narrower than the window is shown whole"
    )


def test_the_verticals_subtitles_sit_under_the_window_and_its_badges_over_it():
    pytest.importorskip("PIL", reason="Pillow lays out the headline")
    frame = explainer.FRAMES["vertical"]
    window_bottom = explainer.WINDOW_Y + cut.FOCUS_H
    ass = explainer.build_ass(
        [[8.0, 12.0, "A line long enough to need two lines on a phone screen here."]],
        "",
        "",
        [(0.0, 3.0, 3.0)],
        words="WHERE@1,THE@1.2,MAP@1.4,GETS@1.6,BIGGER@1.8",
        words_end=3.0,
        labels=[(1.0, 2.0, "NEW")],
        frame=frame,
    )
    assert "PlayResX: 1080\nPlayResY: 1920" in ass
    sub = next(line for line in ass.splitlines() if line.startswith("Style: Sub,"))
    fields = sub.split(",")
    assert fields[18] == "8" and int(fields[21]) > window_bottom, (
        "the subtitles hang from a line under the window"
    )
    assert all("\\N" in text for text in events(ass, "Sub"))
    assert all(
        top + 2.4 * frame.badge_size <= explainer.WINDOW_Y
        for _, _, top, _ in badge_events(ass)
    ), "both rows of badges are above the window"
    centers = [
        tuple(int(v) for v in line.split("\\pos(")[1].split(")")[0].split(","))
        for line in ass.splitlines()
        if ",Big," in line
    ]
    assert len({y for _, y in centers}) > 1
    assert all(
        0 < x < frame.w and explainer.WINDOW_Y < y < window_bottom for x, y in centers
    )


def test_music_is_ducked_by_the_voice_and_the_mix_is_normalized_once():
    plain = explainer.audio_graph(0.2, None, 30.0)
    assert (
        plain
        == "[0:a]volume=0.2[bed];[1:a]apad[vox];[bed][vox]amix=inputs=2:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11[ao]"
    )
    scored = explainer.audio_graph(0.2, 0.16, 30.0)
    assert (
        "[2:a]aresample=48000,volume=0.16,afade=t=in:d=1.2,afade=t=out:st=28.20:d=1.8[mus]"
        in scored
    )
    assert (
        "[mus][key]sidechaincompress=threshold=0.015:ratio=5:attack=40:release=450[md]"
        in scored
    )
    assert scored.count("loudnorm") == 1 and scored.endswith("[ao]")


def test_narration_lines_never_overlap_unless_one_has_no_caption():
    lines = [
        {"text": "First.", "at": 0.2},
        {"text": "Too early.", "at": 1.0},
        {"text": "Ha!", "caption": "", "at": 1.5},
        {"text": "Next."},
    ]
    placed = narrate.place(lines, [2.0, 1.0, 0.5, 1.0], gap=0.25)
    assert placed == [(0.2, 2.2), (2.45, 3.45), (1.5, 2.0), (3.7, 4.7)], (
        "a captioned line waits for the one before it and its gap; a shout lies where it says and moves nothing"
    )


def test_the_voice_track_delays_each_take_to_its_start():
    graph = narrate.mix_graph([0.3, 4.2], master=False)
    assert (
        graph
        == "[0:a]adelay=300:all=1[d0];[1:a]adelay=4200:all=1[d1];[d0][d1]amix=inputs=2:normalize=0:duration=longest[v]"
    )
    mastered = narrate.mix_graph([0.0], master=True)
    assert mastered.endswith(f"[m];[m]{narrate.MASTER}[v]")


def test_a_lines_gain_is_its_volume_in_the_mix():
    graph = narrate.mix_graph([0.0, 2.0], master=False, gains=[1.0, 0.5])
    assert "[0:a]adelay=0:all=1[d0]" in graph, "a take at gain 1 is left as it is"
    assert "[1:a]volume=0.5,adelay=2000:all=1[d1]" in graph


def test_a_sound_is_laid_at_its_second_cut_to_its_length_and_faded_and_moves_no_line():
    plain = narrate.mix_graph([0.3, 4.2], master=False)
    graph = narrate.mix_graph([0.3, 4.2], master=False, sounds=[(1.5, 0.18, 5.2, 0.6)])
    voice = plain.removesuffix("[v]")
    assert graph.startswith(voice + "[l];"), (
        "the lines are delayed and summed as before"
    )
    assert (
        "[2:a]atrim=end=5.2,afade=t=out:st=4.6:d=0.6,volume=0.18,"
        "aformat=sample_rates=48000:channel_layouts=mono,adelay=1500:all=1[s0]"
    ) in graph
    assert graph.endswith("[l][s0]amix=inputs=2:normalize=0:duration=longest[v]")
    mastered = narrate.mix_graph([0.0], master=True, sounds=[(0.0, 1.0, 3.0, 0.0)])
    assert f"[m]{narrate.MASTER}[l]" in mastered, "the voice chain is the lines' alone"
    assert "afade" not in mastered and "volume" not in mastered


def test_a_take_that_says_its_text_passes_whatever_its_case_and_punctuation():
    heard = ["wait", "is", "that", "a", "trumpet?", "dont", "take", "42", "steps"]
    assert (
        narrate.judgment(
            "Wait... is that a TRUMPET? Don't take forty-two steps.", heard, True
        )
        == "ok"
    )


def test_a_digit_that_is_no_number_is_compared_as_it_is_written():
    assert (
        narrate.judgment(
            "An area of 5² meters.", ["an", "area", "of", "5²", "meters"], True
        )
        == "ok"
    )


def test_a_sound_with_a_time_that_is_no_span_is_refused_by_name(tmp_path, monkeypatch):
    sound = tmp_path / "whoosh.wav"
    sound.write_bytes(b"")
    monkeypatch.setattr(narrate, "duration", lambda path: 4.0)
    paths, sounds = narrate.laid_sounds(
        {"sounds": [{"audio": str(sound), "length": 9, "fade": 1}]}
    )
    assert paths == [sound] and sounds == [(0.0, 1.0, 4.0, 1.0)], (
        "a length stops at the file's end"
    )
    for wrong in ({"at": -1}, {"length": 0}, {"length": -2}, {"fade": -0.5}):
        with pytest.raises(SystemExit, match="a sound starts at 0 or later"):
            narrate.laid_sounds({"sounds": [{"audio": str(sound), **wrong}]})


def test_a_take_heard_differently_is_reported_with_what_was_said_and_what_was_heard():
    verdict = narrate.judgment(
        "The gate opens to the north.", ["The", "gait", "opens", "to", "the."], True
    )
    assert verdict == 'said "gate" heard "gait"; said "north" heard nothing'


def test_a_line_with_no_text_is_not_judged(monkeypatch, capsys):
    heard_files = []

    def heard(media, language=None):
        heard_files.append(media)
        return [{"w": "Hello."}], "en", 1.0

    monkeypatch.setitem(sys.modules, "words", argparse.Namespace(heard=heard))
    lines = [{"audio": "a.wav", "text": "Hello"}, {"audio": "b.wav", "caption": ""}]
    assert narrate.check(lines, [Path("a.wav"), Path("b.wav")], "en")
    assert heard_files == ["a.wav"]
    assert capsys.readouterr().out.splitlines() == [
        "01 a.wav: ok",
        "02 b.wav: no text, not judged",
    ]


def test_a_rules_file_sets_only_what_it_names():
    rules, read = check.parse_rules(None)
    assert not read and (
        rules["min"],
        rules["max"],
        rules["tags"],
        rules["mention"],
        rules["banned"],
    ) == (7.0, 60.0, [], None, [])


def test_a_rules_file_is_read_line_by_line(tmp_path):
    file = tmp_path / "rules.md"
    file.write_text(
        "# Terms\nmin_seconds: 15\nrequired_hashtags: #One #two\nrequired_mention: @someone\nbanned_terms: Free Download, giveaway\n"
    )
    rules, read = check.parse_rules(str(file))
    assert read and rules["min"] == 15.0 and rules["max"] == 60.0
    assert rules["tags"] == ["#One", "#two"] and rules["mention"] == "@someone"
    assert check.banned_in("A FREE download inside", rules["banned"]) == [
        "free download"
    ]


def test_the_loudness_read_is_the_summarys_not_a_moments():
    assert check.integrated_lufs(EBUR128) == -13.0, (
        "the running value before the summary is not the answer"
    )
    assert check.integrated_lufs("no sound here") is None
    assert (
        check.fps_of("30000/1001") == pytest.approx(29.97, abs=0.01)
        and check.fps_of("0/0") == 0.0
        and check.fps_of("24") == 24.0
    )
    assert check.parse_fps("30000/1001") == pytest.approx(29.97, abs=0.01)
    with pytest.raises(argparse.ArgumentTypeError):
        check.parse_fps("fast")
    assert check.parse_range("-13:-17") == (-17.0, -13.0) and check.parse_size(
        "1920x1080"
    ) == (1920, 1080)


def test_a_contact_sheets_label_is_the_second_in_the_source():
    assert sheet.time_label(0, 1) == "%{eif\\:trunc(t+0)\\:d}"
    close = sheet.time_label(9, 0.5)
    assert (
        close.startswith("%{eif\\:trunc(t+9)\\:d}.")
        and "mod(trunc((t+9)*10)\\,10)" in close
    ), "frames closer than a second show a tenth, and the seek's start is added back"
    assert (
        sheet.sheet_count(70, 1, 8, 8) == 2
        and sheet.sheet_count(30, 1, 6, 5) == 1
        and sheet.sheet_count(3, 0.5, 6, 1) == 1
    )


def test_scene_cuts_black_and_volume_are_read_from_what_ffmpeg_prints():
    log = (
        "[Parsed_showinfo_1 @ 0x1] n:   0 pts: 128000 pts_time:10 duration: 512\n"
        "[Parsed_showinfo_1 @ 0x1] n:   1 pts: 256000 pts_time:20.3333 duration: 512\n"
        "[blackdetect @ 0x2] black_start:4.5 black_end:5.25 black_duration:0.75\n"
    )
    assert sheet.scene_times(log) == [10.0, 20.333]
    assert sheet.black_spans(log) == [(4.5, 5.25)]
    assert sheet.volume(EBUR128) == {"mean_db": -16.5, "max_db": -0.6}
    assert sheet.stack_layout(6, 4) == "0_0|w0_0|w0+w0_0|w0+w0+w0_0|0_h0|w0_h0"


def test_a_failed_ffmpeg_is_told_in_one_line_with_its_cause_and_the_signal_that_ended_it():
    said = (
        "[out#0/null @ 0x1] Output file does not contain any stream\n"
        "Error opening output file -.\n"
        "Error opening output files: Invalid argument\n"
    )
    told = sheet.failure(
        "cutroom sheet: s03.mp4", subprocess.CompletedProcess([], 1, "", said)
    )
    assert "\n" not in told and "does not contain any stream" not in told
    assert told.startswith("cutroom sheet: s03.mp4: ") and "Invalid argument" in told
    aborted = sheet.failure("the sheet", subprocess.CompletedProcess([], -6, "", ""))
    assert "SIGABRT" in aborted and "\n" not in aborted


def test_the_bit_rate_that_fits_a_size_is_what_the_sound_and_the_container_leave():
    assert fit.video_kbps(18.2, 37.76, 128) == 3715, (
        "the settled encode: 18.2 MB over 37.76 s with 128 kb/s of sound"
    )
    assert fit.video_kbps(18.2, 30.0, 160) == 4681
    assert fit.video_kbps(1.0, 600.0, 160) < fit.LOWEST_KBPS


def test_joined_clips_start_where_the_ones_before_them_end():
    assert join.offsets([56.4, 52.267, 10.0]) == [0.0, 56.4, 108.667]
    graph = join.graph(2, 1920, 1080, [False, True])
    assert "[0:a]aresample=48000" in graph and "[2:a]aresample=48000" in graph, (
        "a silent clip takes the silence made for it"
    )
    assert graph.endswith("[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]")


def test_swears_are_known_in_two_languages_and_harmless_words_pass():
    np = pytest.importorskip("numpy", reason="clean.py reads samples with NumPy")
    assert np is not None
    import clean

    assert all(
        clean.is_bad(word) for word in ("Damn!", "f*ck", "mierda,", "PENDEJO", "sh*t")
    )
    assert not any(
        clean.is_bad(word)
        for word in ("wey", "manches", "class", "assess", "hello", "shell", "")
    )
    dropped = clean.drop_bad(
        words(
            ("What", 0.0, 0.2),
            ("the", 0.2, 0.3),
            ("hell?", 0.3, 0.6),
            ("Go.", 2.0, 2.2),
        )
    )
    assert [(w["w"], w["e"]) for w in dropped] == [
        ("What", 0.2),
        ("the…?", 0.6),
        ("Go.", 2.2),
    ]


def test_mutes_are_widened_joined_and_written_as_one_filter():
    pytest.importorskip("numpy", reason="clean.py reads samples with NumPy")
    import clean

    assert clean.merge([(1.0, 1.4), (1.5, 2.0), (5.0, 5.2)]) == [
        (0.88, 2.12),
        (4.88, 5.32),
    ]
    assert (
        clean.mute_filter([(0.88, 2.12), (4.88, 5.32)])
        == "volume=0:enable='between(t,0.88,2.12)+between(t,4.88,5.32)'"
    )
    assert clean.mute_filter([]) == ""


def test_moments_are_the_best_stretches_snapped_to_words_and_never_overlapping():
    np = pytest.importorskip("numpy", reason="moments.py scores with NumPy")
    import moments

    score = np.zeros(120)
    score[[30, 31, 90]] = [5.0, 4.0, 3.0]
    spoken = words(
        ("Wait", 24.0, 24.4),
        ("what", 24.4, 24.8),
        ("now", 35.0, 35.5),
        ("later", 88.0, 88.6),
    )
    picks = moments.pick_windows(score, spoken, 120.0, top=5, shortest=8, longest=12)
    assert [(p["start"], p["end"], p["peak"]) for p in picks] == [
        (23.7, 31.7, 30),
        (87.7, 95.7, 90),
    ], (
        "a stretch starts just before its first word, is stretched to the shortest allowed where its words end "
        "early, and a peak whose stretch touches one already taken is skipped"
    )
    assert moments.smooth(np.ones(3), 30).shape == (3,), (
        "a kernel longer than the signal keeps its length"
    )
    assert not moments.z(np.ones(5)).any()


def test_what_was_heard_is_used_again_until_the_footage_is_newer(tmp_path):
    pytest.importorskip("numpy", reason="moments.py scores with NumPy")
    import moments

    footage, heard = tmp_path / "ep01.mp4", tmp_path / "transcript.json"
    footage.write_bytes(b"")
    assert not moments.kept(heard, footage), "nothing was heard yet"
    heard.write_text("[]", encoding="utf-8")
    os.utime(footage, ns=(1, 1))
    os.utime(heard, ns=(2, 2))
    assert moments.kept(heard, footage)
    os.utime(footage, ns=(3, 3))
    assert not moments.kept(heard, footage), (
        "footage rendered again to the same path is heard again"
    )


def test_a_cut_takes_its_seconds_from_its_candidate_unless_they_are_given():
    found = [{"n": 1, "start": 4.0, "end": 19.0}]
    assert cut.span(found, 1, None, None) == (4.0, 19.0)
    assert cut.span(found, 1, 0.0, None) == (0.0, 19.0)
    assert cut.span([], 1, 0.0, 62.5) == (0.0, 62.5), (
        "a cut given both seconds needs no candidate"
    )
    with pytest.raises(SystemExit, match="no candidate 2"):
        cut.span(found, 2, None, 30.0)


def test_a_sign_is_cut_out_of_green_or_magenta_with_a_soft_edge_and_no_fringe():
    np = pytest.importorskip("numpy", reason="key.py computes the key with NumPy")
    pytest.importorskip("PIL", reason="key.py reads pictures with Pillow")
    import key

    green = np.zeros((40, 40, 3), np.uint8)
    green[...] = (0, 255, 0)
    green[10:30, 10:30] = (200, 120, 40)
    green[10, 10] = (100, 190, 20)
    assert key.background(green) == "green"
    cut_out = key.key(green, "green")
    assert cut_out[0, 0, 3] == 0 and cut_out[20, 20].tolist() == [200, 120, 40, 255]
    edge = cut_out[10, 10]
    assert 0 < edge[3] < 255 and edge[1] <= max(edge[0], edge[2]), (
        "an edge pixel is partly clear and loses its green"
    )
    magenta = np.zeros((40, 40, 3), np.uint8)
    magenta[...] = (255, 0, 255)
    magenta[10:30, 10:30] = (40, 160, 60)
    assert key.background(magenta) == "magenta"
    leaves = key.key(magenta, "magenta")
    assert leaves[0, 0, 3] == 0 and leaves[20, 20].tolist() == [40, 160, 60, 255], (
        "green art survives a magenta key"
    )
    with pytest.raises(ValueError):
        key.background(np.full((40, 40, 3), 128, np.uint8))


def test_levels_reads_the_summary_and_measures_a_stretch():
    np = pytest.importorskip("numpy", reason="levels.py measures with NumPy")
    import levels

    assert levels.summary(EBUR128) == {"lufs": -13.0, "lra": 4.1, "true_peak_db": -0.6}
    assert levels.parse_spans("6.7-10.7, 23.3-25.2") == [(6.7, 10.7), (23.3, 25.2)]
    assert levels.rms_db(np.full(1000, 0.5, np.float32)) == pytest.approx(-6.0, abs=0.1)
    assert levels.rms_db(np.zeros(0, np.float32)) == -180.0


def test_a_sign_pops_in_past_its_size_and_settles():
    pytest.importorskip("PIL", reason="reveal.py draws with Pillow")
    import reveal

    assert reveal.pop(0) == 0 and reveal.pop(-1) == 0 and reveal.pop(1.0) == 1.0
    scales = [reveal.pop(reveal.POP_SECONDS * step / 20) for step in range(1, 21)]
    assert scales[0] > 0.55 and max(scales) > 1.0 and scales[-1] == 1.0, (
        "it overshoots before it settles"
    )
    assert reveal.parse_sign("art/sign@2x.png@1.9") == ("art/sign@2x.png", 1.9)
    assert (
        reveal.parse_sign("art/sign.png")[1] != reveal.parse_sign("art/sign.png")[1]
    ), "no second is not a number"


def test_a_word_as_type_pops_like_a_sign():
    pytest.importorskip("PIL", reason="reveal.py draws with Pillow")
    if not os.path.exists(common.INTER_BLACK):
        pytest.skip("Inter Black is not on this machine")
    import reveal

    art = reveal.type_art("GO", 200, "#F4C542", "#3B2314")
    colors = {rgba[:3] for _, rgba in art.getcolors(art.width * art.height)}
    assert (0xF4, 0xC5, 0x42) in colors and (0x3B, 0x23, 0x14) in colors, (
        "the word is filled and outlined in the colors asked for"
    )
    sign = (art, 1.0, 540, art.width // 2, -2.5)
    size = (1920, 1080)
    assert reveal.frame(0.9, 3.0, [sign], size).getbbox() is None, (
        "nothing before its second"
    )
    over = reveal.frame(1.0 + reveal.POP_SECONDS * 0.6, 3.0, [sign], size).getbbox()
    left, _, right, _ = reveal.frame(1.5, 3.0, [sign], size).getbbox()
    assert right - left == pytest.approx(art.width // 2, abs=2), "it lands at its width"
    assert (left + right) / 2 == pytest.approx(960, abs=2), "in the middle"
    assert over[2] - over[0] > right - left, "it overshoots on the way in"


def test_a_reveals_layout_scales_with_the_frame():
    pytest.importorskip("PIL", reason="reveal.py draws with Pillow")
    import reveal

    wide = reveal.placements(2, (1920, 1080))
    assert wide == [(300, 880, -2.5), (780, 1060, 2.0)]
    tall = reveal.placements(2, (1080, 1920))
    assert max(width for _, width, _ in tall) == round(reveal.SPAN * 1080), (
        "on a frame narrower than 16:9 the wider sign spans the same share of the width"
    )
    assert tall[0][1] / tall[1][1] == pytest.approx(880 / 1060, abs=0.002), (
        "and the pair keeps its proportions"
    )
    assert reveal.placements(2, (2560, 1080)) == wide, (
        "a frame wider than 16:9 is composed by its height"
    )
    (first, _, _), (second, _, _) = tall
    assert first < 960 < second and first + second == 1920, (
        "the pair stays stacked around the middle of a vertical frame"
    )
    assert reveal.placements(1, (1080, 1920))[0][0] == 960


def test_a_translation_is_spread_over_the_time_each_sentence_took():
    spoken = words(
        ("Wait,", 1.0, 1.4), ("what?", 1.4, 2.0), ("Look", 3.5, 3.8), ("here", 3.8, 4.1)
    )
    parts = translate.sentences(spoken)
    assert [[w["w"] for w in part] for part in parts] == [
        ["Wait,", "what?"],
        ["Look", "here"],
    ], "closing punctuation ends a sentence, and so does a pause"
    placed = translate.spread(parts, ["Espera, ¿qué es eso?", "Mira"])
    assert [(w["w"], round(w["s"], 2), round(w["e"], 2)) for w in placed] == [
        ("Espera,", 1.0, 1.25),
        ("¿qué", 1.25, 1.5),
        ("es", 1.5, 1.75),
        ("eso?", 1.75, 2.0),
        ("Mira", 3.5, 4.1),
    ]


def test_a_translation_with_the_wrong_number_of_sentences_is_refused(tmp_path):
    file = tmp_path / "es.json"
    file.write_text('{"hook": "Un gancho", "sentences": ["Una sola."]}')
    assert translate.given(str(file), 1) == ("Un gancho", ["Una sola."])
    with pytest.raises(SystemExit, match="has 1 sentences and the clip has 2"):
        translate.given(str(file), 2)
