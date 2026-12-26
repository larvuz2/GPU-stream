#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# `sh v74.sh`: mix V74's sound onto its maker's draft picture.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
git -C "$here" show origin/claude/sprint-05-film-maker:moody/sprint/work/05-film-maker/media/V74.mp4 > "$work/draft.mp4"
/opt/moody-tools/bin/python "$here/v74.py" "$work/draft.mp4" "$here/../media/V74.mp4"
python3 "$here/deliver.py" V74 05-film-maker "sh moody/sprint/work/07-sound-designer/tools/v74.sh" \
    "Music and effects: synthesized in code by the Sound designer (media/V74-bed and tools/v74.py)"
rm -r "${work:?}"
