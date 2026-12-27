#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Runs cut.py against PhotoCraft unpacked in <work folder>/root, on a screen of its own.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
work=$1
mkdir -p "$work/home" "$work/run"
chmod 700 "$work/run"
openssl rand -hex 32 >"$work/token"
Xvfb :99 -screen 0 3200x2000x24 -nolisten tcp >"$work/xvfb.log" 2>&1 &
x=$!
app=
trap 'kill $app $x 2>/dev/null || true' EXIT
sleep 2
HOME="$work/home" XDG_RUNTIME_DIR="$work/run" DISPLAY=:99 WGPU_BACKEND=vulkan WINIT_X11_SCALE_FACTOR=2 \
  PHOTOCRAFT_CONTROL_PORT=7878 PHOTOCRAFT_CONTROL_TOKEN="$(cat "$work/token")" \
  "$work/root/usr/bin/photocraft" --safe-gpu --new-instance \
  --automation-read-root "$work" --automation-write-root "$work" >"$work/app.log" 2>&1 &
app=$!
sleep 15
DISPLAY=:99 python3 "$here/cut.py" "$work"
