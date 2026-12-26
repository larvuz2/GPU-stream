# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V41's CADCraft drawing as plain line lists for V72's page: `python extract.py flat.dxf plan.json`.

Needs `ezdxf`. `plan.json` is kept beside this script, so a render does not.
"""

import json
import sys

import ezdxf
from ezdxf.path import make_path


def shapes(entity: ezdxf.entities.DXFEntity) -> list:
    """The polylines of one entity, blocks and dimensions exploded, and its texts."""
    kind = entity.dxftype()
    if kind in ("INSERT", "DIMENSION"):
        return [s for child in entity.virtual_entities() for s in shapes(child)]
    if kind in ("TEXT", "MTEXT"):
        text = entity.plain_text() if kind == "MTEXT" else entity.dxf.text
        return [{"text": text.strip(), "at": [round(v) for v in entity.dxf.insert][:2]}]
    if kind in ("HATCH", "POINT"):
        return []
    if kind == "SOLID":
        pts = [entity.dxf.vtx0, entity.dxf.vtx1, entity.dxf.vtx3, entity.dxf.vtx2, entity.dxf.vtx0]
    else:
        pts = make_path(entity).flattening(8)
    return [{"line": [[round(p[0]), round(p[1])] for p in pts]}]


def main() -> None:
    """Writes one record per drawing entity with its layer."""
    drawing = ezdxf.readfile(sys.argv[1])
    out = [{"layer": e.dxf.layer, "shapes": shapes(e)} for e in drawing.modelspace()]
    with open(sys.argv[2], "w", encoding="utf-8") as file:
        json.dump([item for item in out if item["shapes"]], file, separators=(",", ":"))
        file.write("\n")


if __name__ == "__main__":
    main()
