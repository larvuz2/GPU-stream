# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What `glb` holds: a pack's model made one self-contained GLB, measured through its node tree, and stood on the ground.

The models are built here: a triangle or a unit cube in a `.gltf` with its
`.bin` and a PNG beside it, as KayKit ships them, or in a GLB whose texture is
a file beside it, as Kenney's are.
"""

from __future__ import annotations

import io
import json
import math
import struct
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from PIL import Image

import glb

CUBE = [(x, y, z) for x in (-0.5, 0.5) for y in (-0.5, 0.5) for z in (-0.5, 0.5)]


def png() -> bytes:
    """A small real PNG."""
    out = io.BytesIO()
    Image.new("RGB", (4, 4), (200, 40, 40)).save(out, "PNG")
    return out.getvalue()


def document(points: list[tuple[float, float, float]], nodes: list[dict[str, Any]], image_uri: str | None) -> tuple[dict[str, Any], bytes]:
    """A glTF document drawing `points` as unindexed triangles under `nodes`, and its buffer's bytes."""
    data = b"".join(struct.pack("<3f", *p) for p in points)
    low = [min(p[i] for p in points) for i in range(3)]
    high = [max(p[i] for p in points) for i in range(3)]
    doc: dict[str, Any] = {
        "asset": {"version": "2.0"},
        "scene": 0,
        "scenes": [{"nodes": [i for i, n in enumerate(nodes) if not n.get("child")]}],
        "nodes": [{k: v for k, v in n.items() if k != "child"} for n in nodes],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "material": 0}]}],
        "accessors": [{"bufferView": 0, "componentType": 5126, "count": len(points), "type": "VEC3", "min": low, "max": high}],
        "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": len(data)}],
        "buffers": [{"byteLength": len(data)}],
        "materials": [{"pbrMetallicRoughness": {"baseColorTexture": {"index": 0}}}],
        "textures": [{"source": 0}],
        "images": [{"uri": image_uri}] if image_uri else [],
    }
    return doc, data


def cube_triangles() -> list[tuple[float, float, float]]:
    """A unit cube's corners as triangles: twelve, enough to measure, though not a closed surface."""
    return [CUBE[i] for i in (0, 1, 2, 1, 3, 2, 4, 5, 6, 5, 7, 6, 0, 1, 4, 1, 5, 4, 2, 3, 6, 3, 7, 6, 0, 2, 4, 2, 6, 4, 1, 3, 5, 3, 7, 5)]


def gltf_pack(tmp_path: Path, nodes: list[dict[str, Any]], points: list[tuple[float, float, float]] | None = None) -> Path:
    """A `.gltf` with its `.bin` and texture in a pack folder; the `.gltf` file."""
    doc, data = document(points or cube_triangles(), nodes, "textures/color.png")
    doc["buffers"][0]["uri"] = "model.bin"
    (tmp_path / "textures").mkdir(exist_ok=True)
    (tmp_path / "textures" / "color.png").write_bytes(png())
    (tmp_path / "model.bin").write_bytes(data)
    path = tmp_path / "model.gltf"
    path.write_text(json.dumps(doc))
    return path


def test_a_gltf_with_its_bin_and_texture_beside_it_becomes_one_glb_that_names_no_file(tmp_path):
    path = gltf_pack(tmp_path, [{"mesh": 0}])
    packed = glb.pack(glb.load(path, tmp_path))
    doc, binary = glb.read_glb(packed)
    assert not any("uri" in item for key in ("buffers", "images") for item in doc.get(key, [])), "nothing left outside"
    image = doc["images"][0]
    view = doc["bufferViews"][image["bufferView"]]
    assert binary[view["byteOffset"]:view["byteOffset"] + view["byteLength"]] == png(), "the texture's own bytes"
    assert image["mimeType"] == "image/png"
    assert glb.accessor(doc, binary, 0).tolist() == [list(p) for p in cube_triangles()], "the geometry unchanged"
    assert len(packed) % 4 == 0 and struct.unpack_from("<I", packed, 8)[0] == len(packed)


def test_a_glb_whose_texture_is_a_file_beside_it_gets_the_texture_embedded(tmp_path):
    doc, data = document(cube_triangles(), [{"mesh": 0}], "Textures/colormap.png")
    (tmp_path / "Textures").mkdir()
    (tmp_path / "Textures" / "colormap.png").write_bytes(png())
    (tmp_path / "piece.glb").write_bytes(glb.write_glb(doc, data))
    served = glb.pack(glb.load(tmp_path / "piece.glb", tmp_path))
    assert glb.check_served(served).triangles == 12, "self-contained, and the same twelve triangles"


@pytest.mark.parametrize("uri", ["../outside.png", "/etc/hostname", "https://example.com/a.png", "file:///etc/hostname", "..\\outside.png"])
def test_a_model_naming_a_file_outside_its_pack_or_on_another_host_is_refused(tmp_path, uri):
    pack = tmp_path / "pack"
    pack.mkdir()
    (tmp_path / "outside.png").write_bytes(png())
    doc, data = document(cube_triangles(), [{"mesh": 0}], uri)
    (pack / "piece.glb").write_bytes(glb.write_glb(doc, data))
    with pytest.raises(glb.Unsupported):
        glb.load(pack / "piece.glb", pack)


def test_a_model_reaching_outside_its_pack_through_a_link_is_refused(tmp_path):
    pack = tmp_path / "pack"
    pack.mkdir()
    (tmp_path / "secret.png").write_bytes(png())
    (pack / "color.png").symlink_to(tmp_path / "secret.png")
    doc, data = document(cube_triangles(), [{"mesh": 0}], "color.png")
    (pack / "piece.glb").write_bytes(glb.write_glb(doc, data))
    with pytest.raises(glb.Unsupported):
        glb.load(pack / "piece.glb", pack)


@pytest.mark.parametrize("extension", sorted(glb.NEEDS_DECODER))
def test_a_model_that_needs_a_decoder_is_refused(tmp_path, extension):
    doc, data = document(cube_triangles(), [{"mesh": 0}], None)
    doc["extensionsUsed"] = doc["extensionsRequired"] = [extension]
    (tmp_path / "piece.glb").write_bytes(glb.write_glb(doc, data))
    with pytest.raises(glb.Unsupported, match="decoder"):
        glb.load(tmp_path / "piece.glb", tmp_path)


def test_the_box_follows_every_node_transform_and_every_instance_counts_its_triangles():
    quarter = [0.0, math.sin(math.pi / 4), 0.0, math.cos(math.pi / 4)]
    nodes = [
        {"translation": [10.0, 0.0, 0.0], "scale": [2.0, 2.0, 2.0], "children": [1]},
        {"mesh": 0, "rotation": quarter, "scale": [1.0, 1.0, 3.0], "child": True},
        {"mesh": 0, "matrix": [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 5, 0, 1]},
    ]
    doc, data = document(cube_triangles(), nodes, None)
    box = glb.measure(doc, data)
    # The child's z scale of 3 turns onto x by the quarter turn about y, then the parent doubles it and moves it to 7..13
    assert box.low == pytest.approx((-0.5, -1.0, -1.0)) and box.high == pytest.approx((13.0, 5.5, 1.0))
    assert box.triangles == 24, "two instances of a twelve-triangle mesh"


def test_a_ground_placed_model_stands_on_y_zero_centered_on_x_and_z_at_its_own_size(tmp_path):
    shifted = [(x + 3.0, y + 2.0, z - 4.0) for x, y, z in cube_triangles()]
    served, box = glb.finish(glb.load(gltf_pack(tmp_path, [{"mesh": 0}], shifted), tmp_path), ground=True)
    doc, binary = glb.read_glb(served)
    again = glb.measure(doc, binary)
    assert again.low[1] == pytest.approx(0.0) and again.low == box.low
    assert np.add(again.low, again.high)[[0, 2]] == pytest.approx([0.0, 0.0]), "centered on x and z"
    assert box.size == [1.0, 1.0, 1.0]


def test_a_kit_piece_keeps_its_own_pivot(tmp_path):
    shifted = [(x + 0.5, y + 0.5, z + 0.5) for x, y, z in cube_triangles()]
    served, box = glb.finish(glb.load(gltf_pack(tmp_path, [{"mesh": 0}], shifted), tmp_path), ground=False)
    doc, _ = glb.read_glb(served)
    assert box.low == pytest.approx((0.0, 0.0, 0.0)) and box.high == pytest.approx((1.0, 1.0, 1.0)), "on the grid's corner"
    assert len(doc["nodes"]) == 1, "no node added"


def test_a_truncated_or_foreign_file_is_refused_rather_than_misread():
    doc, data = document(cube_triangles(), [{"mesh": 0}], None)
    whole = glb.write_glb(doc, data)
    with pytest.raises(glb.Unsupported):
        glb.read_glb(whole[:-8])
    with pytest.raises(glb.Unsupported):
        glb.read_glb(b"PK\x03\x04" + whole[4:])
    doc["accessors"][0]["count"] += 1
    with pytest.raises(glb.Unsupported):
        glb.measure(doc, data)
