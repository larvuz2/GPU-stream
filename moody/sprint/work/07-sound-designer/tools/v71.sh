#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# `sh v71.sh`: mix V71's sound onto its maker's draft picture.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
git -C "$here" show origin/claude/sprint-05-film-maker:moody/sprint/work/05-film-maker/media/V71.mp4 > "$work/draft.mp4"
/opt/moody-tools/bin/python "$here/v71.py" "$work/draft.mp4" "$here/../media/V71.mp4"
python3 "$here/deliver.py" V71 05-film-maker "sh moody/sprint/work/07-sound-designer/tools/v71.sh" \
    "Music and effects: synthesized in code by the Sound designer (tools/v71.py)"
rm -r "${work:?}"
