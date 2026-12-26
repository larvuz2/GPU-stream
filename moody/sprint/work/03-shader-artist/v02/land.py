# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write `land.glsl`: where Earth has land, one bit for each cell of a 256 by 128 map, as `v02.glsl` reads it.

    /opt/moody-tools/bin/python land.py ne_110m_land.geojson

The file is Natural Earth's 1:110m land outlines, which are in the public domain
(github.com/nvkelso/natural-earth-vector, geojson/ne_110m_land.geojson).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

WIDE, TALL, FINE = 256, 128, 8


def main() -> None:
    """Fill the outlines on a fine map, then keep the cells that are at least half land."""
    picture = Image.new("L", (WIDE * FINE, TALL * FINE), 0)
    draw = ImageDraw.Draw(picture)
    for feature in json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))["features"]:
        shape = feature["geometry"]
        polygons = shape["coordinates"] if shape["type"] == "MultiPolygon" else [shape["coordinates"]]
        for rings in polygons:
            for number, ring in enumerate(rings):
                points = [((lon + 180) / 360 * WIDE * FINE, (90 - lat) / 180 * TALL * FINE) for lon, lat in ring]
                draw.polygon(points, fill=0 if number else 255)
    small = picture.resize((WIDE, TALL), Image.Resampling.BOX)
    bits = [int(value >= 128) for value in small.tobytes()]
    words = [f"{sum(bit << i for i, bit in enumerate(bits[at : at + 32]))}u" for at in range(0, WIDE * TALL, 32)]
    lines = [", ".join(words[at : at + 8]) for at in range(0, len(words), 8)]
    header = "// Land of Earth, from Natural Earth's public domain outlines, written by land.py.\n"
    Path(__file__).with_name("land.glsl").write_text(f"{header}const uint LAND[{len(words)}] = uint[{len(words)}](\n" + ",\n".join(lines) + ");\n")


if __name__ == "__main__":
    main()
