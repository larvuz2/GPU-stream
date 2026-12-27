# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Lay the photos of `shots.py` over one another in the real PhotoCraft and set all but the lowest to Lighten.

`cutlib` is `src/statue/cut.py` of the demo maker (V130), and its `photocraft.sh` starts PhotoCraft.
"""

import json
import sys
import time
from pathlib import Path
from cutlib import call

f = Path(sys.argv[1])
n = json.loads((f / "n.json").read_text())
run = lambda c, **p: call(f, "engine.execute", {"command": c, "params": p})
call(f, "app.open", {"path": str(f / "p0.png")})
for i in range(1, n):
    call(f, "app.open", {"path": str(f / f"p{i}.png")})
    run("layer.copyToDocument", document=0)
    run("document.activate", document=0)
ids = [l["id"] for l in run("layer.list", flat=True)["layers"]]
over = ids[:-1]
save = lambda k: call(f, "app.save", {"path": str(f / f"{k}.png")})
save("normal")
print("one step for all", run("layer.setProps", layers=over, blend="Lighten"))
save("all")
print({l.get("blend") for l in run("document.inspect")["layers"]})
call(f, "ui.set", {"fit": True})
time.sleep(3)
call(f, "ui.screenshot", {"path": str(f / "ui.png")})
run("layer.setProps", layers=over[: n // 2], visible=False)
save("half")
