# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What a picture's palette and light measure as (`palettes.py`)."""

from __future__ import annotations

import time

import pytest

import palettes


def painted(*parts: tuple[str, int]) -> bytes:
    """A picture of flat colors, each over so many pixels."""
    return b"".join(bytes(palettes.rgb_of(color)) * count for color, count in parts)


def test_a_color_stands_where_the_published_conversion_puts_it() -> None:
    for color, wanted in (("#ffffff", (100, 0, 0)), ("#000000", (0, 0, 0)), ("#ff0000", (53.24, 80.09, 67.20)), ("#0000ff", (32.30, 79.19, -107.86))):
        assert palettes.lab_of(color) == pytest.approx(wanted, abs=0.05), color


@pytest.mark.parametrize("text", ["", "#fff", "teal", "#12345g", "#1234567"])
def test_what_is_not_a_color_is_refused(text: str) -> None:
    with pytest.raises(ValueError, match="like #1a2b3c"):
        palettes.lab_of(text)


def test_a_palette_has_each_color_by_how_much_it_covers() -> None:
    reading = palettes.measure(painted(("#0b2a3a", 600), ("#e08a3c", 300), ("#f4efe6", 100)))
    assert [(swatch.hex, swatch.share) for swatch in reading.palette] == [("#0b2a3a", 0.6), ("#e08a3c", 0.3), ("#f4efe6", 0.1)]


def test_a_small_vivid_color_keeps_a_swatch_among_many_grays() -> None:
    grays = [(f"#{level:02x}{level:02x}{level:02x}", 60) for level in range(30, 200, 10)]
    reading = palettes.measure(painted(*grays, ("#c81e1e", 30)))
    assert "#c81e1e" in [swatch.hex for swatch in reading.palette]


def test_a_flat_picture_has_one_swatch_and_no_contrast() -> None:
    reading = palettes.measure(painted(("#808080", 500), ("#828282", 500)))
    assert len(reading.palette) == 1 and reading.palette[0].share == 1.0
    assert reading.contrast < 0.1 and reading.chroma < 1


def test_light_is_metered_as_a_cinematographer_would() -> None:
    low = palettes.measure(painted(("#050607", 800), ("#c8b48c", 200)))
    high = palettes.measure(painted(("#f2f2f0", 800), ("#c4c2bc", 200)))
    assert low.key < 28 < 62 < high.key
    assert low.contrast > 5 > 1 > high.contrast
    assert low.shadows == 0.8 and high.highlights == 0.8
    assert "low key" in palettes.said(low) and "hard contrast" in palettes.said(low)
    assert "high key" in palettes.said(high) and "soft contrast" in palettes.said(high)


def test_warm_lights_over_cool_shadows_are_told_from_the_reverse() -> None:
    teal_and_orange = palettes.measure(painted(("#0d3a46", 500), ("#e6a06a", 500)))
    reverse = palettes.measure(painted(("#4a2408", 500), ("#9fd0e6", 500)))
    assert teal_and_orange.split > 30 and "warm lights over cooler shadows" in palettes.said(teal_and_orange)
    assert reverse.split < -30 and "cool lights over warmer shadows" in palettes.said(reverse)


def test_palettes_are_as_far_apart_as_their_colors() -> None:
    night = palettes.measure(painted(("#07131f", 700), ("#e2873a", 300))).palette
    close = palettes.measure(painted(("#0a1824", 650), ("#d97f35", 350))).palette
    noon = palettes.measure(painted(("#f6e7c8", 700), ("#7fb6d9", 300))).palette
    assert palettes.apart(night, night) == 0
    assert palettes.apart(night, close) < 12 < 40 < palettes.apart(night, noon)
    assert palettes.apart(night, noon) == pytest.approx(palettes.apart(noon, night))


def test_the_same_colors_in_other_proportions_are_apart() -> None:
    night = palettes.measure(painted(("#07131f", 900), ("#f2e6c8", 100))).palette
    day = palettes.measure(painted(("#07131f", 100), ("#f2e6c8", 900))).palette
    assert palettes.apart(night, day) > 50


def test_a_color_that_covers_more_is_held_more() -> None:
    wide = palettes.measure(painted(("#0e7c7b", 400), ("#202020", 600))).palette
    speck = palettes.measure(painted(("#0e7c7b", 20), ("#202020", 980))).palette
    assert palettes.holds(wide, "#0e7c7b") < 1 < palettes.holds(speck, "#0e7c7b") < palettes.holds(wide, "#ff2ad4")


def test_a_reading_survives_json() -> None:
    reading = palettes.measure(painted(("#0b2a3a", 600), ("#e08a3c", 400)))
    assert palettes.Reading.from_data(reading.as_data()) == reading


@pytest.mark.parametrize("pixels", [b"", b"\x00\x01"])
def test_what_is_not_whole_pixels_is_refused(pixels: bytes) -> None:
    with pytest.raises(ValueError, match="three bytes"):
        palettes.measure(pixels)


def test_the_most_varied_picture_of_the_sample_size_is_read_at_once() -> None:
    seed, pixels = 7, bytearray()
    for _ in range(palettes.SAMPLE * palettes.SAMPLE * 3):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        pixels.append(seed >> 16 & 255)
    began = time.perf_counter()
    palettes.measure(bytes(pixels))
    assert time.perf_counter() - began < 5
