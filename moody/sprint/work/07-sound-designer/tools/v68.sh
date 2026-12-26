#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# `sh v68.sh`: mix V68's sound onto its maker's picture.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
git -C "$here" show origin/claude/sprint-05-film-maker:moody/sprint/work/05-film-maker/media/V68.mp4 > "$work/draft.mp4"
/opt/moody-tools/bin/python "$here/v68.py" "$work/draft.mp4" "$here/../media/V68.mp4"
python3 "$here/deliver.py" V68 05-film-maker "sh moody/sprint/work/07-sound-designer/tools/v68.sh" \
    "Music: played from code on the MuseScore General soundfont (MIT); knocks, snap, bell, and splash: Sonic Pi samples (CC0); rain, water, and creaks: noise made in code (tools/v68.py)"
rm -r "${work:?}"
