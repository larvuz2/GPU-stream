#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# `sh v60.sh`: mix V60's sound onto its maker's draft picture.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
repo=$(git -C "$here" rev-parse --show-toplevel)
work=$(mktemp -d)
git -C "$repo" show origin/claude/sprint-05-film-maker:moody/sprint/work/05-film-maker/media/V60.mp4 > "$work/draft.mp4"
/opt/moody-tools/bin/python "$here/v60.py" "$work/draft.mp4" "$here/../media/V60.mp4"
rm -r "$work"
