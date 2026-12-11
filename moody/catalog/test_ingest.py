# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What `ingest` decides without the network: ids, names, tags, the registry, unpacking, license reading, and blank renders."""

from __future__ import annotations

import stat
import zipfile
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

import ingest

KENNEY = ingest.Pack(source="kenney", pack="city-kit-commercial", name="City Kit (Commercial)", theme="city",
                     page="https://kenney.nl/assets/city-kit-commercial", license="CC0-1.0", author="Kenney",
                     placement="pivot")


@pytest.mark.parametrize(("stem", "name"), [
    ("building-skyscraper-a", "Building Skyscraper A"),
    ("building_H_withoutBase", "Building H Without Base"),
    ("Primitive_Slope_Half_OuterCorner", "Primitive Slope Half Outer Corner"),
    ("pan_006", "Pan 006"),
    ("tree2b", "Tree 2 B"),
])
def test_a_name_is_the_file_names_words(stem, name):
    assert ingest.human_name(stem) == name


def test_a_slug_is_lowercase_words_joined_by_hyphens_as_an_id_segment_is():
    assert ingest.slug("building_H_withoutBase") == "building-h-without-base"
    assert ingest.ID_PATTERN.match(f"kenney/x/{ingest.slug('  Odd__Name (2) ')}")


def test_tags_are_the_names_words_and_the_themes_without_letters_numbers_or_repeats():
    assert ingest.tags("Building Skyscraper A", "city building") == ["building", "skyscraper", "city"]
    assert ingest.tags("Pan 006", "restaurant food") == ["pan", "restaurant", "food"]


def test_files_that_share_a_name_take_their_folders_and_double_suffixes_drop(tmp_path):
    root = tmp_path / "Assets" / "gltf"
    paths = [root / "buildings" / "blue" / "home.gltf", root / "buildings" / "red" / "home.gltf",
             root / "props" / "chest.gltf.glb", root / "props" / "barrel.glb"]
    slugs = ingest.unique_slugs(paths, tmp_path)
    assert slugs == {paths[0]: "blue-home", paths[1]: "red-home", paths[2]: "chest", paths[3]: "barrel"}
    assert ingest.unique_slugs(list(reversed(paths)), tmp_path) == slugs, "the same on every run"


def test_an_id_never_passes_120_characters_and_stays_the_same_for_the_same_slug():
    long_slug = "-".join(["segment"] * 30)
    first = ingest.asset_id(KENNEY, long_slug)
    assert len(first) <= ingest.ID_LIMIT and ingest.ID_PATTERN.match(first)
    assert first == ingest.asset_id(KENNEY, long_slug)
    assert first != ingest.asset_id(KENNEY, long_slug + "-b"), "two long slugs still differ"
    assert ingest.asset_id(KENNEY, "building-a") == "kenney/city-kit-commercial/building-a"


def test_the_registry_lists_each_pack_once_with_a_cc0_license_a_page_and_a_placement_rule():
    packs = ingest.load_registry()
    assert packs and all(p.license == "CC0-1.0" and p.page.startswith("https://") for p in packs)
    assert all(p.repo and p.commit and len(p.commit) == 40 for p in packs if p.source == "kaykit"), "pinned"


def test_a_page_states_cc0_only_by_naming_it_and_the_deed():
    assert ingest.is_cc0("<a href='https://creativecommons.org/publicdomain/zero/1.0/'>CC0 License</a>")
    assert not ingest.is_cc0("<a href='https://creativecommons.org/licenses/by/4.0/'>CC BY</a> not CC0")


def test_a_kenney_download_id_has_to_be_for_the_pack_on_whose_page_it_is():
    own = "assets/city-kit-commercial".encode().hex()
    assert ingest.kenney_download_id(f"data-download-id='{own}'", KENNEY) == own
    with pytest.raises(ValueError):
        ingest.kenney_download_id(f"data-download-id='{'assets/other'.encode().hex()}'", KENNEY)


def test_unpacking_keeps_models_and_textures_inside_the_fresh_folder(tmp_path):
    archive = tmp_path / "pack.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr("Models/GLB format/a.glb", b"glb")
        bundle.writestr("Models/GLB format/Textures/colormap.png", b"png")
        bundle.writestr("tool.exe", b"never")
        link = zipfile.ZipInfo("Models/link.glb")
        link.external_attr = (stat.S_IFLNK | 0o777) << 16
        bundle.writestr(link, "/etc/hostname")
    written = ingest.safe_extract(archive, tmp_path / "out")
    assert sorted(p.relative_to(tmp_path / "out").as_posix() for p in written) == [
        "Models/GLB format/Textures/colormap.png", "Models/GLB format/a.glb"]
    with pytest.raises(FileExistsError):
        ingest.safe_extract(archive, tmp_path / "out")


def test_a_member_that_climbs_out_of_the_folder_stops_the_unpacking(tmp_path):
    archive = tmp_path / "pack.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr("../escaped.glb", b"glb")
    with pytest.raises(ValueError, match="escapes"):
        ingest.safe_extract(archive, tmp_path / "out")
    assert not (tmp_path / "escaped.glb").exists()


def test_identical_models_are_kept_once_and_gltf_is_taken_only_where_there_is_no_glb(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    (tmp_path / "a" / "x.glb").write_bytes(b"same")
    (tmp_path / "b" / "x.glb").write_bytes(b"same")
    (tmp_path / "b" / "y.gltf").write_text("{}")
    (tmp_path / "characters").mkdir()
    (tmp_path / "characters" / "hero.glb").write_bytes(b"hero")
    assert ingest.model_files(tmp_path, ("characters",)) == [tmp_path / "a" / "x.glb"]
    assert ingest.model_files(tmp_path / "b") == [tmp_path / "b" / "x.glb"]


def test_a_render_with_nothing_drawn_or_one_flat_shade_is_blank():
    empty = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    assert ingest.blank(empty)
    flat = empty.copy()
    ImageDraw.Draw(flat).rectangle((10, 10, 50, 50), fill=(120, 120, 120, 255))
    assert ingest.blank(flat)
    shaded = flat.copy()
    ImageDraw.Draw(shaded).polygon([(10, 10), (50, 10), (30, 30)], fill=(200, 200, 210, 255))
    assert not ingest.blank(shaded)


def test_a_pack_counts_as_staged_only_with_every_file_its_entry_lists(tmp_path):
    index = {"packs": [{"id": KENNEY.id}], "assets": [{"pack": KENNEY.id, "file": "k/a.glb", "thumb": "k/a.webp"}]}
    (tmp_path / "k").mkdir()
    (tmp_path / "k" / "a.glb").write_bytes(b"glb")
    assert not ingest.staged(tmp_path, index, KENNEY)
    (tmp_path / "k" / "a.webp").write_bytes(b"webp")
    assert ingest.staged(tmp_path, index, KENNEY)


def test_the_index_is_written_sorted_and_read_back_whole(tmp_path):
    index = {"packs": [{"id": "b/x"}, {"id": "a/x"}], "assets": [{"id": "b/x/2"}, {"id": "a/x/1"}]}
    ingest.write_index(tmp_path, index)
    back = ingest.read_index(tmp_path)
    assert [p["id"] for p in back["packs"]] == ["a/x", "b/x"] and [a["id"] for a in back["assets"]] == ["a/x/1", "b/x/2"]
    assert not list(Path(tmp_path).glob("*.part"))
