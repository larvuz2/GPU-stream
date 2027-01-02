# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A curve table for Unreal Engine, as CSV, and the Python that imports it.

The table has a row a lane and a column a key, the key's second at its head.
Only the keys a straight line would miss are written (`thinned`), on one set
of times for all the lanes. The script runs in the editor (Tools, Execute
Python Script, with the Python Editor Script Plugin on) and makes the asset
at `/Game/Sound/NAME`; a Blueprint or a material parameter collection reads a
row by its name with Evaluate Curve Table Row, at the second the sound is at.
"""

from __future__ import annotations

from pathlib import Path

from moody_sound.bake import Baked, Written, said, short, thinned, word

ABOUT = "a curve table CSV and the Python that imports it into Unreal Engine"
ENDING = ".csv"
CODE = '''"""Imports %(file)s as the curve table /Game/Sound/%(asset)s. Run it in the Unreal Editor."""

import os

import unreal

source = os.path.join(os.path.dirname(os.path.abspath(__file__)), %(csv)r)
settings = unreal.CSVImportSettings()
settings.set_editor_property("import_type", unreal.CSVImportType.ECSV_CURVE_TABLE)
settings.set_editor_property("import_curve_interp_mode", unreal.RichCurveInterpMode.RCIM_LINEAR)
factory = unreal.CSVImportFactory()
factory.set_editor_property("automated_import_settings", settings)
task = unreal.AssetImportTask()
task.set_editor_property("filename", source)
task.set_editor_property("destination_path", "/Game/Sound")
task.set_editor_property("destination_name", %(asset)r)
task.set_editor_property("replace_existing", True)
task.set_editor_property("automated", True)
task.set_editor_property("save", True)
task.set_editor_property("factory", factory)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
made = task.get_editor_property("imported_object_paths")
if not made:
    raise RuntimeError("the table was not imported; the Output Log says why")
unreal.log("Curve table " + str(made[0]) + " with the rows " + %(rows)r)
'''


def write(baked: Baked, out: Path) -> Written:
    """Writes the table and the script."""
    keys = sorted(set().union(*(thinned(row) for row in baked.values.values())))
    lines = [",".join(["---", *(f"{frame / baked.fps:.6f}" for frame in keys)])]
    lines += [",".join([word(baked.place(name)), *(f"{value:g}" if isinstance(value, int) else repr(value) for value in short(row[keys]))]) for name, row in baked.values.items()]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    script = out.with_name(f"{out.stem}_import.py")
    rows = ", ".join(word(baked.place(name)) for name in baked.values)
    script.write_text(CODE % {"csv": out.name, "file": said(out.name), "asset": word(out.stem), "rows": rows}, encoding="utf-8")
    return [(out, f"{len(baked.values)} curves, {len(keys)} keys"), (script, "run it in the Unreal Editor: Tools, Execute Python Script")]
