#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# `sh v69.sh`: speak V69's lines at their maker's times and mix them, with its folds, onto the maker's draft picture.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
maker=origin/claude/sprint-03-shader-artist:moody/sprint/work/03-shader-artist
git -C "$here" show "$maker/v69/make.py" > "$work/make.py"
git -C "$here" show "$maker/v69/table.py" > "$work/table.py"
git -C "$here" show origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py > "$work/read_aloud.py"
git -C "$here" show "$maker/media/V69.mp4" > "$work/draft.mp4"
/opt/moody-tools/bin/python "$here/v69.py" "$work/make.py" "$work/table.py" "$work/read_aloud.py" "$work/draft.mp4" "$here/../media/V69.mp4"
python3 "$here/deliver.py" V69 03-shader-artist "sh moody/sprint/work/07-sound-designer/tools/v69.sh" \
    "Music and effects: synthesized in code by the Sound designer (tools/v69.py)"
# The maker's draft note on the old bed no longer holds.
python3 - "$here/../media/V69.json" <<'PY'
import json, sys
from pathlib import Path
record = Path(sys.argv[1])
card = json.loads(record.read_text(encoding="utf-8"))
card["credits"] = [c for c in card["credits"] if "V69-bed" not in c]
record.write_text(json.dumps(card, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
PY
rm -r "${work:?}"
