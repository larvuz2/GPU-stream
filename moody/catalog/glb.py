# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""glTF 2.0 models read, made self-contained, measured, and stood on the ground, with no 3D library.

The catalog serves every model as one binary glTF (GLB) that a browser loads
with three's `GLTFLoader` alone: no file beside it and no decoder. A pack ships
either GLB files whose textures sit beside them (`Textures/colormap.png`, as
Kenney's do) or `.gltf` JSON with a `.bin` and textures (as KayKit's do), so both
go through one path: `load` reads the JSON and every buffer and image it names
into a `Model`, and `pack` writes that back as a GLB with a single buffer that
holds the old buffers end to end and every image after them.

Every file a model names is resolved through `Resolver`, which reads `data:`
URIs and relative paths and refuses a scheme, an absolute path, or a path that
leaves the folder the pack was unpacked into, because a downloaded pack is
untrusted data. A model whose `extensionsRequired` names a compression that
needs a decoder (Draco, meshopt, KTX2/Basis) is refused with `Unsupported`:
the game frame runs no WebAssembly.

`measure` walks the default scene's node tree with each node's transform and
reads every `POSITION` accessor, so the box is the one the model shows rather
than the loose box of transformed accessor corners, and counts the triangles of
every mesh instance. `stand_on_ground` wraps the scene's roots in one new node
whose translation puts the box's bottom on y = 0 and its center on x = 0 and
z = 0; a modular kit piece is not moved, so its pivot keeps the kit's grid.
"""

from __future__ import annotations

import base64
import json
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import unquote

import numpy as np

GLB_MAGIC = 0x46546C67
CHUNK_JSON = 0x4E4F534A
CHUNK_BIN = 0x004E4942

# Extensions three's GLTFLoader can only honor with a decoder the game frame does not load
NEEDS_DECODER = frozenset({"KHR_draco_mesh_compression", "EXT_meshopt_compression", "KHR_texture_basisu"})

COMPONENTS = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDTHS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}

IMAGE_TYPES = ((b"\x89PNG\r\n\x1a\n", "image/png"), (b"\xff\xd8\xff", "image/jpeg"))


class Unsupported(ValueError):
    """A model the catalog cannot serve as it is: malformed, a decoder needed, or a file outside its pack."""


@dataclass
class Model:
    """A glTF document and the bytes of each of its buffers, in the document's buffer order.

    Images that were separate files are already read into `images`, keyed by
    image index, so `pack` needs no file system.
    """

    doc: dict[str, Any]
    buffers: list[bytes]
    images: dict[int, bytes]


@dataclass(frozen=True)
class Measure:
    """What the catalog states about a model: its box in its own units, y up, and its triangle count."""

    low: tuple[float, float, float]
    high: tuple[float, float, float]
    triangles: int

    @property
    def size(self) -> list[float]:
        """The box's extent along x, y, and z, rounded to a tenth of a millimeter in meters."""
        return [round(h - lo, 4) for lo, h in zip(self.low, self.high)]


class Resolver:
    """Reads the files a model names, refusing any that is not under `root`.

    `base` is the folder of the model file, which relative URIs are read
    against; `root` is the folder the pack was unpacked into. The path is
    resolved (symbolic links followed) and then checked with `is_relative_to`
    against the resolved root, so neither `..` nor a link leaves it.
    """

    def __init__(self, base: Path, root: Path) -> None:
        self.base = base
        self.root = root.resolve()

    def __call__(self, uri: str) -> bytes:
        """The bytes `uri` names: a base64 `data:` URI, or a relative path under the pack's root."""
        if uri.startswith("data:"):
            head, _, payload = uri.partition(",")
            if not head.endswith(";base64"):
                raise Unsupported("a data URI that is not base64")
            return base64.b64decode(payload, validate=True)
        if ":" in uri.split("/", 1)[0] or uri.startswith("/") or "\\" in uri:
            raise Unsupported(f"a file named by an absolute or remote URI: {uri!r}")
        path = (self.base / unquote(uri)).resolve()
        if not path.is_relative_to(self.root) or not path.is_file():
            raise Unsupported(f"a file outside the pack or missing: {uri!r}")
        return path.read_bytes()


def read_glb(data: bytes) -> tuple[dict[str, Any], bytes | None]:
    """Split a GLB into its JSON document and its binary chunk, if it has one.

    Raises:
        Unsupported: the bytes are not a well-formed glTF 2.0 binary.
    """
    if len(data) < 20:
        raise Unsupported("too short for a GLB")
    magic, version, length = struct.unpack_from("<III", data, 0)
    if magic != GLB_MAGIC or version != 2 or length > len(data):
        raise Unsupported("not a glTF 2.0 binary")
    offset, doc, binary = 12, None, None
    while offset + 8 <= length:
        size, kind = struct.unpack_from("<II", data, offset)
        chunk = data[offset + 8:offset + 8 + size]
        if len(chunk) != size:
            raise Unsupported("a chunk runs past the end of the file")
        if kind == CHUNK_JSON and doc is None:
            doc = json.loads(chunk.decode("utf-8"))
        elif kind == CHUNK_BIN and binary is None:
            binary = bytes(chunk)
        offset += 8 + size
    if not isinstance(doc, dict):
        raise Unsupported("no JSON chunk")
    return doc, binary


def write_glb(doc: dict[str, Any], binary: bytes) -> bytes:
    """A GLB of `doc` and `binary`, each chunk padded to four bytes as the format requires."""
    text = json.dumps(doc, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    text += b" " * (-len(text) % 4)
    body = struct.pack("<II", len(text), CHUNK_JSON) + text
    if binary:
        padded = binary + b"\0" * (-len(binary) % 4)
        body += struct.pack("<II", len(padded), CHUNK_BIN) + padded
    return struct.pack("<III", GLB_MAGIC, 2, 12 + len(body)) + body


def load(path: Path, root: Path) -> Model:
    """Read a `.glb` or `.gltf` file and every buffer and image it names, all from under `root`.

    Raises:
        Unsupported: the file is malformed, needs a decoder, or names a file it may not.
    """
    resolve = Resolver(path.parent, root)
    if path.suffix.lower() == ".glb":
        doc, binary = read_glb(path.read_bytes())
    else:
        doc, binary = json.loads(path.read_text(encoding="utf-8")), None
        if not isinstance(doc, dict):
            raise Unsupported("the glTF JSON is not an object")
    if str(doc.get("asset", {}).get("version", "")).split(".")[0] != "2":
        raise Unsupported("not glTF 2.0")
    required = set(doc.get("extensionsRequired") or ())
    if required & NEEDS_DECODER:
        raise Unsupported(f"needs a decoder: {', '.join(sorted(required & NEEDS_DECODER))}")
    buffers = []
    for index, buffer in enumerate(doc.get("buffers", [])):
        if "uri" in buffer:
            data = resolve(buffer["uri"])
        elif index == 0 and binary is not None:
            data = binary
        else:
            raise Unsupported("a buffer with no data")
        if len(data) < buffer.get("byteLength", 0):
            raise Unsupported("a buffer shorter than its byteLength")
        buffers.append(data[:buffer["byteLength"]])
    images = {i: resolve(image["uri"]) for i, image in enumerate(doc.get("images", [])) if "uri" in image}
    return Model(doc, buffers, images)


def image_type(data: bytes) -> str:
    """The MIME type of a PNG or JPEG, from its first bytes; anything else is refused."""
    for magic, mime in IMAGE_TYPES:
        if data.startswith(magic):
            return mime
    raise Unsupported("an image that is neither PNG nor JPEG")


def pack(model: Model) -> bytes:
    """The model as one self-contained GLB: every buffer and image in one binary chunk, no URI left.

    Each old buffer starts on a four-byte boundary of the new one, so the
    alignment of its accessors holds; buffer views are moved by their buffer's
    new offset, and each external image becomes a buffer view of its own.
    """
    doc = json.loads(json.dumps(model.doc))
    blob = bytearray()
    starts = []
    for data in model.buffers:
        blob += b"\0" * (-len(blob) % 4)
        starts.append(len(blob))
        blob += data
    for view in doc.get("bufferViews", []):
        view["byteOffset"] = view.get("byteOffset", 0) + starts[view["buffer"]]
        view["buffer"] = 0
    views = doc.setdefault("bufferViews", [])
    for index, data in sorted(model.images.items()):
        blob += b"\0" * (-len(blob) % 4)
        image = doc["images"][index]
        image.pop("uri", None)
        image["mimeType"] = image_type(data)
        image["bufferView"] = len(views)
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data)})
        blob += data
    if not views:
        doc.pop("bufferViews")
    if blob:
        doc["buffers"] = [{"byteLength": len(blob)}]
    else:
        doc.pop("buffers", None)
    return write_glb(doc, bytes(blob))


def node_matrix(node: dict[str, Any]) -> np.ndarray:
    """A node's local transform as a 4x4 matrix, from `matrix` (column-major) or translation, rotation, and scale."""
    if "matrix" in node:
        return np.array(node["matrix"], dtype=np.float64).reshape(4, 4).T
    x, y, z, w = node.get("rotation", (0.0, 0.0, 0.0, 1.0))
    rotation = np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])
    matrix = np.eye(4)
    matrix[:3, :3] = rotation * np.array(node.get("scale", (1.0, 1.0, 1.0)))
    matrix[:3, 3] = node.get("translation", (0.0, 0.0, 0.0))
    return matrix


def accessor(doc: dict[str, Any], buffer: bytes, index: int) -> np.ndarray:
    """An accessor's elements as a float array of shape (count, width), read through its buffer view's stride.

    A sparse accessor is refused: no pack in the catalog uses one, and reading
    its base values alone would measure the wrong shape.
    """
    spec = doc["accessors"][index]
    if "sparse" in spec or "bufferView" not in spec:
        raise Unsupported("a sparse or empty accessor")
    view = doc["bufferViews"][spec["bufferView"]]
    dtype = np.dtype(COMPONENTS[spec["componentType"]]).newbyteorder("<")
    width = WIDTHS[spec["type"]]
    count = spec["count"]
    stride = view.get("byteStride") or dtype.itemsize * width
    start = view.get("byteOffset", 0) + spec.get("byteOffset", 0)
    end = start + stride * (count - 1) + dtype.itemsize * width if count else start
    if end > len(buffer) or end - view.get("byteOffset", 0) > view["byteLength"]:
        raise Unsupported("an accessor runs past its buffer view")
    values = np.ndarray((count, width), dtype=dtype, buffer=buffer, offset=start, strides=(stride, dtype.itemsize))
    values = values.astype(np.float64)
    if spec.get("normalized"):
        values /= float(np.iinfo(dtype).max)
    return values


def scene_roots(doc: dict[str, Any]) -> list[int]:
    """The root nodes of the scene a viewer shows: the default scene, else the first, else every parentless node."""
    scenes = doc.get("scenes") or []
    if scenes:
        return list(scenes[doc.get("scene", 0)].get("nodes", []))
    children = {child for node in doc.get("nodes", []) for child in node.get("children", [])}
    return [i for i in range(len(doc.get("nodes", []))) if i not in children]


def measure(doc: dict[str, Any], buffer: bytes) -> Measure:
    """The box and triangle count of the scene `doc` shows, its single buffer's bytes being `buffer`.

    Raises:
        Unsupported: the scene has no geometry, or the node tree has a cycle.
    """
    low = np.full(3, np.inf)
    high = np.full(3, -np.inf)
    triangles = 0
    stack = [(root, np.eye(4), 0) for root in scene_roots(doc)]
    while stack:
        index, parent, depth = stack.pop()
        if depth > 256:
            raise Unsupported("a node tree deeper than any model's, a cycle")
        node = doc["nodes"][index]
        world = parent @ node_matrix(node)
        if "mesh" in node:
            for primitive in doc["meshes"][node["mesh"]]["primitives"]:
                points = accessor(doc, buffer, primitive["attributes"]["POSITION"])
                if len(points):
                    placed = points @ world[:3, :3].T + world[:3, 3]
                    low = np.minimum(low, placed.min(axis=0))
                    high = np.maximum(high, placed.max(axis=0))
                count = doc["accessors"][primitive["indices"]]["count"] if "indices" in primitive else len(points)
                mode = primitive.get("mode", 4)
                triangles += count // 3 if mode == 4 else max(count - 2, 0) if mode in (5, 6) else 0
        stack.extend((child, world, depth + 1) for child in node.get("children", []))
    if not np.isfinite(low).all():
        raise Unsupported("no geometry in the scene")
    return Measure(tuple(float(v) for v in low), tuple(float(v) for v in high), triangles)


def stand_on_ground(doc: dict[str, Any], box: Measure) -> dict[str, Any]:
    """A copy of `doc` whose scene stands on y = 0, centered on x and z.

    The scene's roots move under one new node carrying the translation, so
    nothing inside the model (skins, animations, node indices) changes.
    """
    shift = [-(box.low[0] + box.high[0]) / 2, -box.low[1], -(box.low[2] + box.high[2]) / 2]
    moved = json.loads(json.dumps(doc))
    if max(abs(v) for v in shift) < 1e-6:
        return moved
    roots = scene_roots(moved)
    nodes = moved.setdefault("nodes", [])
    nodes.append({"name": "catalog-placement", "translation": [round(v, 6) for v in shift], "children": roots})
    scenes = moved.setdefault("scenes", [{"nodes": []}])
    scenes[moved.get("scene", 0)]["nodes"] = [len(nodes) - 1]
    moved.setdefault("scene", 0)
    return moved


def finish(model: Model, ground: bool) -> tuple[bytes, Measure]:
    """The served GLB of a loaded model and its measure, stood on the ground when `ground` is set."""
    packed = pack(model)
    doc, binary = read_glb(packed)
    box = measure(doc, binary or b"")
    if ground:
        doc = stand_on_ground(doc, box)
        packed = write_glb(doc, binary or b"")
        box = measure(doc, binary or b"")
    return packed, box


def check_served(data: bytes) -> Measure:
    """Confirm a staged GLB is self-contained and decoder-free, and measure it.

    Raises:
        Unsupported: a URI is left, a decoder is needed, or there is no geometry.
    """
    doc, binary = read_glb(data)
    if set(doc.get("extensionsRequired") or ()) & NEEDS_DECODER:
        raise Unsupported("needs a decoder")
    if any("uri" in item for key in ("buffers", "images") for item in doc.get(key, [])):
        raise Unsupported("names a file outside itself")
    return measure(doc, binary or b"")
